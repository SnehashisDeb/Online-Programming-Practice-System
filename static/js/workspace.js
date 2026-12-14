(function () {
    const cfg = window.OPPS_WORKSPACE;
    if (!cfg) return;

    let currentLang = cfg.initialLanguage || "python";
    const buffers = {
        c: cfg.starters.c || "",
        cpp: cfg.starters.cpp || "",
        java: cfg.starters.java || "",
        python: cfg.starters.python || "",
    };
    if (cfg.initialCode && buffers[currentLang] !== undefined) {
        buffers[currentLang] = cfg.initialCode;
    }

    const monacoLangMap = {
        c: "c",
        cpp: "cpp",
        java: "java",
        python: "python",
    };

    const allowedVerdicts = new Set(["AC", "WA", "CE", "RE", "TLE", "MLE", "ERR"]);

    const langSelect = document.getElementById("languageSelect");
    const resetBtn = document.getElementById("resetCodeBtn");
    const runBtn = document.getElementById("runCodeBtn");
    const submitBtn = document.getElementById("submitCodeBtn");
    const customInputEl = document.getElementById("customInput");
    const consoleBox = document.getElementById("consoleOutput");
    const verdictBanner = document.getElementById("verdictBanner");
    const fallbackEditor = document.getElementById("fallbackEditor");
    const monacoContainer = document.getElementById("monacoContainer");

    function safeVerdictClass(verdict) {
        const clean = String(verdict || "ERR").toUpperCase();
        return allowedVerdicts.has(clean) ? `verdict-${clean}` : "verdict-ERR";
    }

    function getCode() {
        if (window.oppsEditor) {
            return window.oppsEditor.getValue();
        }
        return fallbackEditor ? fallbackEditor.value : "";
    }

    function setCode(code) {
        if (window.oppsEditor) {
            window.oppsEditor.setValue(code);
        }
        if (fallbackEditor) {
            fallbackEditor.value = code;
        }
    }

    function setBusy(isBusy, actionLabel) {
        [runBtn, submitBtn].forEach((btn) => {
            if (!btn) return;
            btn.disabled = isBusy;
        });
        if (isBusy) {
            verdictBanner.className = "alert alert-secondary py-2 px-3 mb-2 d-flex align-items-center gap-2";
            verdictBanner.replaceChildren();
            const spinner = document.createElement("span");
            spinner.className = "spinner-border spinner-border-sm";
            const text = document.createElement("span");
            text.textContent = `${actionLabel}...`;
            verdictBanner.appendChild(spinner);
            verdictBanner.appendChild(text);
            verdictBanner.classList.remove("d-none");
        }
    }

    function renderRunResult(data) {
        const res = data.result || {};
        const metrics = [];
        if (res.time_ms !== null && res.time_ms !== undefined) metrics.push(`${res.time_ms} ms`);
        if (res.memory_kb !== null && res.memory_kb !== undefined) metrics.push(`${res.memory_kb} KB`);

        verdictBanner.className = "alert alert-dark border py-2 px-3 mb-2 d-flex justify-content-between align-items-center flex-wrap gap-2";
        verdictBanner.replaceChildren();

        const left = document.createElement("div");
        const badge = document.createElement("span");
        badge.className = `badge ${safeVerdictClass(res.verdict)} me-2`;
        badge.textContent = String(res.status_description || res.verdict || "Unknown");

        const subtitle = document.createElement("span");
        subtitle.className = "small text-muted";
        subtitle.textContent = "Custom Input Run";

        left.appendChild(badge);
        left.appendChild(subtitle);

        const right = document.createElement("div");
        right.className = "small text-muted";
        right.textContent = metrics.join(" • ");

        verdictBanner.appendChild(left);
        verdictBanner.appendChild(right);
        verdictBanner.classList.remove("d-none");

        let outText = "";
        if (res.compile_output) {
            outText += "=== Compilation Output ===\n" + res.compile_output + "\n\n";
        }
        if (res.stderr) {
            outText += "=== Runtime Error (stderr) ===\n" + res.stderr + "\n\n";
        }
        if (res.stdout) {
            outText += "=== Program Output (stdout) ===\n" + res.stdout;
        }
        if (!outText.trim()) {
            outText = "(Program produced no output)";
        }
        consoleBox.textContent = outText;
    }

    function renderSubmitResult(data) {
        const sub = data.submission || {};
        const metrics = [];
        if (sub.execution_time_ms !== null && sub.execution_time_ms !== undefined) {
            metrics.push(`${sub.execution_time_ms} ms`);
        }
        if (sub.memory_kb !== null && sub.memory_kb !== undefined) {
            metrics.push(`${sub.memory_kb} KB`);
        }

        const isAccepted = sub.verdict === "AC";
        verdictBanner.className = `alert ${isAccepted ? "alert-success" : "alert-danger"} py-2 px-3 mb-2 d-flex justify-content-between align-items-center flex-wrap gap-2`;
        verdictBanner.replaceChildren();

        const left = document.createElement("div");
        const badge = document.createElement("span");
        badge.className = `badge ${safeVerdictClass(sub.verdict)} me-2`;
        badge.textContent = `${sub.verdict || "ERR"} — ${sub.verdict_label || "Result"}`;

        const countSpan = document.createElement("span");
        countSpan.className = "fw-semibold";
        countSpan.textContent = `${Number(sub.passed_cases || 0)} / ${Number(sub.total_cases || 0)} test cases passed`;

        left.appendChild(badge);
        left.appendChild(countSpan);

        const right = document.createElement("div");
        right.className = "small d-flex align-items-center gap-3";
        const metricsSpan = document.createElement("span");
        metricsSpan.textContent = metrics.join(" • ");

        const subLink = document.createElement("a");
        const subId = Number.parseInt(sub.id, 10);
        subLink.href = Number.isFinite(subId) ? `/submissions/${subId}` : "/submissions";
        subLink.className = "alert-link";
        subLink.textContent = Number.isFinite(subId) ? `Submission #${subId}` : "Submissions";

        right.appendChild(metricsSpan);
        right.appendChild(subLink);

        verdictBanner.appendChild(left);
        verdictBanner.appendChild(right);
        verdictBanner.classList.remove("d-none");

        if (isAccepted) {
            consoleBox.textContent = `Accepted! All ${Number(sub.total_cases || 0)} public & hidden test cases passed.`;
            if (window.showOppsToast) {
                window.showOppsToast("Accepted! Solution passed all test cases.", "success");
            }
        } else {
            consoleBox.textContent =
                sub.error_message ||
                `${sub.verdict_label || sub.verdict} (${Number(sub.passed_cases || 0)}/${Number(sub.total_cases || 0)} passed)`;
            if (window.showOppsToast) {
                window.showOppsToast(`Verdict: ${sub.verdict_label || sub.verdict}`, "warning");
            }
        }
    }

    function renderError(message) {
        verdictBanner.className = "alert alert-danger py-2 px-3 mb-2";
        verdictBanner.textContent = message;
        verdictBanner.classList.remove("d-none");
        consoleBox.textContent = message;
    }

    function initMonaco() {
        if (typeof require === "undefined") {
            if (fallbackEditor) {
                fallbackEditor.classList.remove("d-none");
                fallbackEditor.value = buffers[currentLang];
                monacoContainer.classList.add("d-none");
            }
            return;
        }
        require.config({
            paths: {
                vs: "https://cdnjs.cloudflare.com/ajax/libs/monaco-editor/0.45.0/min/vs",
            },
        });
        require(["vs/editor/editor.main"], function () {
            const theme = document.documentElement.getAttribute("data-bs-theme") === "dark" ? "vs-dark" : "vs";
            window.oppsEditor = monaco.editor.create(monacoContainer, {
                value: buffers[currentLang],
                language: monacoLangMap[currentLang] || "python",
                theme: theme,
                automaticLayout: true,
                fontSize: 14,
                minimap: { enabled: false },
                scrollBeyondLastLine: false,
                lineNumbers: "on",
                tabSize: 4,
            });
        }, function () {
            if (fallbackEditor) {
                fallbackEditor.classList.remove("d-none");
                fallbackEditor.value = buffers[currentLang];
                monacoContainer.classList.add("d-none");
            }
        });
    }

    initMonaco();

    if (langSelect) {
        langSelect.addEventListener("change", function () {
            buffers[currentLang] = getCode();
            currentLang = langSelect.value;
            const nextCode = buffers[currentLang] || cfg.starters[currentLang] || "";
            if (window.oppsEditor && window.monaco) {
                window.monaco.editor.setModelLanguage(
                    window.oppsEditor.getModel(),
                    monacoLangMap[currentLang] || "python"
                );
            }
            setCode(nextCode);
        });
    }

    if (resetBtn) {
        resetBtn.addEventListener("click", function () {
            const template = cfg.starters[currentLang] || "";
            buffers[currentLang] = template;
            setCode(template);
            if (window.showOppsToast) {
                window.showOppsToast("Reset editor to starter template.", "info");
            }
        });
    }

    async function postAction(url, payload, busyLabel, onSuccess) {
        if (!cfg.isAuthenticated) {
            window.location.href = cfg.loginUrl;
            return;
        }
        setBusy(true, busyLabel);
        try {
            const resp = await fetch(url, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "X-CSRFToken": cfg.csrfToken,
                },
                body: JSON.stringify(payload),
            });
            const data = await resp.json();
            if (!resp.ok || data.ok === false) {
                renderError(data.error || "Execution failed.");
                return;
            }
            onSuccess(data);
        } catch (err) {
            renderError("Network error while communicating with server: " + err.message);
        } finally {
            setBusy(false, "");
        }
    }

    if (runBtn) {
        runBtn.addEventListener("click", function () {
            postAction(
                cfg.runUrl,
                {
                    language: currentLang,
                    source_code: getCode(),
                    custom_input: customInputEl ? customInputEl.value : "",
                },
                "Compiling & running on Judge0",
                renderRunResult
            );
        });
    }

    if (submitBtn) {
        submitBtn.addEventListener("click", function () {
            postAction(
                cfg.submitUrl,
                {
                    language: currentLang,
                    source_code: getCode(),
                },
                "Evaluating against all test cases on Judge0",
                renderSubmitResult
            );
        });
    }
})();
