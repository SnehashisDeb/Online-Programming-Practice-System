import base64
import time
from typing import Any
from urllib.parse import urlparse

import requests
from flask import current_app


LANGUAGE_CONFIG: dict[str, dict[str, Any]] = {
    "c": {"id": 50, "label": "C (GCC 9.2.0)", "monaco": "c"},
    "cpp": {"id": 54, "label": "C++ (GCC 9.2.0)", "monaco": "cpp"},
    "java": {"id": 62, "label": "Java (OpenJDK 13.0.1)", "monaco": "java"},
    "python": {"id": 71, "label": "Python (3.8.1)", "monaco": "python"},
}

# Verified against Judge0 CE GET /statuses:
# 1: In Queue, 2: Processing, 3: Accepted, 4: Wrong Answer,
# 5: Time Limit Exceeded, 6: Compilation Error,
# 7: Runtime Error (SIGSEGV), 8: Runtime Error (SIGXFSZ),
# 9: Runtime Error (SIGFPE), 10: Runtime Error (SIGABRT),
# 11: Runtime Error (NZEC), 12: Runtime Error (Other),
# 13: Internal Error, 14: Exec Format Error
RUNTIME_ERROR_STATUS_IDS = (7, 8, 9, 10, 11, 12, 13, 14)


class Judge0Error(Exception):
    """Raised when Judge0 execution service cannot complete a request."""


def _b64_encode(text: str) -> str:
    return base64.b64encode((text or "").encode("utf-8")).decode("ascii")


def _b64_decode(data: str | None) -> str:
    if not data:
        return ""
    try:
        return base64.b64decode(data).decode("utf-8", errors="replace")
    except Exception:
        return str(data)


def normalize_output(text: str | None) -> str:
    """Normalize stdout/expected output by trimming trailing line whitespace and empty trailing lines."""
    if text is None:
        return ""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.rstrip() for line in normalized.split("\n")]
    while lines and lines[-1] == "":
        lines.pop()
    return "\n".join(lines)


def _build_headers() -> dict[str, str]:
    headers = {"Content-Type": "application/json"}
    api_key = current_app.config.get("JUDGE0_API_KEY", "")
    api_url = current_app.config.get("JUDGE0_API_URL", "")
    rapidapi_host = current_app.config.get("JUDGE0_RAPIDAPI_HOST", "")

    if api_key:
        parsed = urlparse(api_url)
        if "rapidapi" in api_url.lower() or "rapidapi" in rapidapi_host.lower():
            headers["X-RapidAPI-Key"] = api_key
            headers["X-RapidAPI-Host"] = rapidapi_host or parsed.netloc
        else:
            headers["X-Auth-Token"] = api_key
    return headers


def _is_memory_limit_exceeded(
    status_id: int,
    status_desc: str,
    memory_kb: int | None,
    effective_memory_limit: int,
    message: str,
    stderr: str,
) -> bool:
    """Detect Memory Limit Exceeded from Judge0 CE telemetry.

    Judge0 CE does not define a separate status ID for MLE in /statuses;
    Isolate kills processes hitting memory_limit with a runtime error status
    (commonly ID 11 NZEC / exit status 137 or ID 7 SIGSEGV / ID 10 SIGABRT)
    while reporting memory >= memory_limit. Some custom Judge0 builds also
    include 'Memory Limit Exceeded' in status.description.
    """
    desc_lower = (status_desc or "").lower()
    msg_lower = (message or "").lower()
    stderr_lower = (stderr or "").lower()

    if "memory limit" in desc_lower or "memory limit" in msg_lower:
        return True

    if status_id in RUNTIME_ERROR_STATUS_IDS and memory_kb is not None:
        if memory_kb >= effective_memory_limit:
            return True
        if (
            memory_kb >= int(effective_memory_limit * 0.95)
            and ("137" in msg_lower or "killed" in stderr_lower or "out of memory" in stderr_lower)
        ):
            return True

    return False


def _map_status_to_verdict(
    status_id: int,
    status_desc: str = "",
    memory_kb: int | None = None,
    effective_memory_limit: int = 128000,
    message: str = "",
    stderr: str = "",
) -> str:
    if _is_memory_limit_exceeded(
        status_id=status_id,
        status_desc=status_desc,
        memory_kb=memory_kb,
        effective_memory_limit=effective_memory_limit,
        message=message,
        stderr=stderr,
    ):
        return "MLE"
    if status_id == 3:
        return "AC"
    if status_id == 4:
        return "WA"
    if status_id == 5:
        return "TLE"
    if status_id == 6:
        return "CE"
    if status_id in RUNTIME_ERROR_STATUS_IDS:
        return "RE"
    return "ERR"


def execute_single(
    language: str,
    source_code: str,
    stdin_data: str = "",
    time_limit: float = 2.0,
    memory_limit: int = 128000,
) -> dict[str, Any]:
    """Execute source code once on Judge0 and return decoded execution metadata."""
    lang_info = LANGUAGE_CONFIG.get(language)
    if not lang_info:
        raise ValueError(f"Unsupported programming language: {language}")

    base_url = current_app.config["JUDGE0_API_URL"].rstrip("/")
    timeout = current_app.config.get("JUDGE0_TIMEOUT", 15)
    headers = _build_headers()

    effective_time_limit = min(max(float(time_limit), 1.0), 10.0)
    effective_memory_limit = min(max(int(memory_limit), 32000), 512000)

    payload = {
        "language_id": lang_info["id"],
        "source_code": _b64_encode(source_code),
        "stdin": _b64_encode(stdin_data),
        "cpu_time_limit": effective_time_limit,
        "memory_limit": effective_memory_limit,
    }

    try:
        resp = requests.post(
            f"{base_url}/submissions?base64_encoded=true&wait=true",
            json=payload,
            headers=headers,
            timeout=timeout,
        )
    except requests.Timeout as exc:
        raise Judge0Error(
            "Judge0 execution service timed out. Please try again in a moment."
        ) from exc
    except requests.RequestException as exc:
        raise Judge0Error(
            f"Unable to reach Judge0 execution service ({base_url}): {exc}"
        ) from exc

    if resp.status_code == 429:
        raise Judge0Error(
            "Judge0 rate limit reached. Wait a few seconds or configure your RapidAPI JUDGE0_API_KEY."
        )
    if resp.status_code >= 400:
        raise Judge0Error(
            f"Judge0 returned HTTP {resp.status_code}: {resp.text[:250]}"
        )

    result = resp.json()

    # Poll if Judge0 returned queued/processing asynchronously
    status_id = (result.get("status") or {}).get("id")
    token = result.get("token")
    attempts = 0
    while status_id in (1, 2) and token and attempts < 10:
        time.sleep(0.8)
        attempts += 1
        try:
            poll_resp = requests.get(
                f"{base_url}/submissions/{token}?base64_encoded=true",
                headers=headers,
                timeout=timeout,
            )
            if poll_resp.status_code == 200:
                result = poll_resp.json()
                status_id = (result.get("status") or {}).get("id")
        except requests.RequestException:
            break

    status_obj = result.get("status") or {}
    status_id = status_obj.get("id", 0)
    status_desc = status_obj.get("description", "Unknown")

    stdout = _b64_decode(result.get("stdout"))
    stderr = _b64_decode(result.get("stderr"))
    compile_output = _b64_decode(result.get("compile_output"))
    message = _b64_decode(result.get("message"))

    raw_time = result.get("time")
    time_ms = round(float(raw_time) * 1000, 2) if raw_time is not None else None
    raw_mem = result.get("memory")
    memory_kb = int(raw_mem) if raw_mem is not None else None

    return {
        "status_id": status_id,
        "status_description": status_desc,
        "stdout": stdout,
        "stderr": stderr,
        "compile_output": compile_output,
        "message": message,
        "time_ms": time_ms,
        "memory_kb": memory_kb,
        "effective_memory_limit": effective_memory_limit,
    }


def run_custom_code(
    language: str,
    source_code: str,
    stdin_data: str = "",
    time_limit: float = 2.0,
    memory_limit: int = 128000,
) -> dict[str, Any]:
    """Run code against user-provided custom input via Judge0."""
    res = execute_single(language, source_code, stdin_data, time_limit, memory_limit)
    verdict = _map_status_to_verdict(
        status_id=res["status_id"],
        status_desc=res["status_description"],
        memory_kb=res["memory_kb"],
        effective_memory_limit=res["effective_memory_limit"],
        message=res["message"],
        stderr=res["stderr"],
    )
    display_desc = "Memory Limit Exceeded" if verdict == "MLE" else res["status_description"]
    return {
        "verdict": verdict,
        "status_description": display_desc,
        "stdout": res["stdout"],
        "stderr": res["stderr"],
        "compile_output": res["compile_output"] or res["message"],
        "time_ms": res["time_ms"],
        "memory_kb": res["memory_kb"],
    }


def evaluate_submission(
    language: str,
    source_code: str,
    test_cases: list,
    time_limit: float = 2.0,
    memory_limit: int = 128000,
) -> dict[str, Any]:
    """Evaluate submitted code against all public and hidden test cases via Judge0."""
    total_cases = len(test_cases)
    if total_cases == 0:
        return {
            "verdict": "ERR",
            "passed_cases": 0,
            "total_cases": 0,
            "execution_time_ms": None,
            "memory_kb": None,
            "error_message": "No test cases configured for this problem.",
        }

    passed_cases = 0
    max_time_ms: float | None = None
    max_memory_kb: int | None = None

    for idx, tc in enumerate(test_cases, start=1):
        res = execute_single(
            language=language,
            source_code=source_code,
            stdin_data=tc.input_data,
            time_limit=time_limit,
            memory_limit=memory_limit,
        )

        if res["time_ms"] is not None:
            max_time_ms = res["time_ms"] if max_time_ms is None else max(max_time_ms, res["time_ms"])
        if res["memory_kb"] is not None:
            max_memory_kb = res["memory_kb"] if max_memory_kb is None else max(max_memory_kb, res["memory_kb"])

        status_id = res["status_id"]
        verdict = _map_status_to_verdict(
            status_id=status_id,
            status_desc=res["status_description"],
            memory_kb=res["memory_kb"],
            effective_memory_limit=res["effective_memory_limit"],
            message=res["message"],
            stderr=res["stderr"],
        )

        if verdict == "CE":
            return {
                "verdict": "CE",
                "passed_cases": 0,
                "total_cases": total_cases,
                "execution_time_ms": max_time_ms,
                "memory_kb": max_memory_kb,
                "error_message": (res["compile_output"] or res["message"] or "Compilation Error").strip(),
            }

        if verdict == "TLE":
            label = f"Hidden Test Case #{idx}" if tc.is_hidden else f"Sample Test Case #{idx}"
            return {
                "verdict": "TLE",
                "passed_cases": passed_cases,
                "total_cases": total_cases,
                "execution_time_ms": max_time_ms,
                "memory_kb": max_memory_kb,
                "error_message": f"Time Limit Exceeded on {label}.",
            }

        if verdict == "MLE":
            label = f"Hidden Test Case #{idx}" if tc.is_hidden else f"Sample Test Case #{idx}"
            return {
                "verdict": "MLE",
                "passed_cases": passed_cases,
                "total_cases": total_cases,
                "execution_time_ms": max_time_ms,
                "memory_kb": max_memory_kb,
                "error_message": (
                    f"Memory Limit Exceeded on {label} "
                    f"({res['memory_kb']} KB / {res['effective_memory_limit']} KB limit)."
                ),
            }

        if verdict != "AC":
            label = f"Hidden Test Case #{idx}" if tc.is_hidden else f"Sample Test Case #{idx}"
            detail = (res["stderr"] or res["message"] or res["status_description"]).strip()
            return {
                "verdict": verdict,
                "passed_cases": passed_cases,
                "total_cases": total_cases,
                "execution_time_ms": max_time_ms,
                "memory_kb": max_memory_kb,
                "error_message": f"{res['status_description']} on {label}:\n{detail}",
            }

        actual = normalize_output(res["stdout"])
        expected = normalize_output(tc.expected_output)
        if actual != expected:
            if tc.is_hidden:
                msg = f"Wrong Answer on Hidden Test Case #{idx}. (Hidden test details are protected.)"
            else:
                msg = (
                    f"Wrong Answer on Sample Test Case #{idx}.\n"
                    f"Expected Output:\n{expected}\n\nYour Output:\n{actual or '(empty)'}"
                )
            return {
                "verdict": "WA",
                "passed_cases": passed_cases,
                "total_cases": total_cases,
                "execution_time_ms": max_time_ms,
                "memory_kb": max_memory_kb,
                "error_message": msg,
            }

        passed_cases += 1

    return {
        "verdict": "AC",
        "passed_cases": passed_cases,
        "total_cases": total_cases,
        "execution_time_ms": max_time_ms,
        "memory_kb": max_memory_kb,
        "error_message": None,
    }
