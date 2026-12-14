from datetime import datetime, timezone
from flask import current_app

from models import db, Problem, Submission, TestCase, User, UserProgress


def _make_starters(comment_hint: str) -> dict[str, str]:
    """Return clean starter templates for C, C++, Java, and Python."""
    return {
        "c": (
            "#include <stdio.h>\n\n"
            "int main(void) {\n"
            f"    // {comment_hint}\n"
            "    return 0;\n"
            "}\n"
        ),
        "cpp": (
            "#include <iostream>\n"
            "using namespace std;\n\n"
            "int main() {\n"
            "    ios::sync_with_stdio(false);\n"
            "    cin.tie(nullptr);\n"
            f"    // {comment_hint}\n"
            "    return 0;\n"
            "}\n"
        ),
        "java": (
            "import java.util.*;\n\n"
            "public class Main {\n"
            "    public static void main(String[] args) {\n"
            "        Scanner sc = new Scanner(System.in);\n"
            f"        // {comment_hint}\n"
            "    }\n"
            "}\n"
        ),
        "python": (
            "import sys\n\n"
            "def solve():\n"
            f"    # {comment_hint}\n"
            "    pass\n\n"
            "if __name__ == '__main__':\n"
            "    solve()\n"
        ),
    }


PROBLEMS_DATA = [
    {
        "title": "Two Sum",
        "slug": "two-sum",
        "difficulty": "Easy",
        "topic": "Arrays",
        "description": (
            "Given an array of integers nums and an integer target, find the 0-based indices of "
            "the two numbers such that they add up to target.\n\n"
            "You may assume that each input has at most one valid pair, and you may not use the "
            "same element twice. Print the two indices in ascending order separated by a single space. "
            "If no valid pair exists, print -1."
        ),
        "input_format": "Line 1: Integer n (array length)\nLine 2: n space-separated integers\nLine 3: Integer target",
        "output_format": "Two space-separated 0-based indices i and j (i < j), or -1 if no pair exists.",
        "constraints": "2 <= n <= 10^4\n-10^9 <= nums[i], target <= 10^9",
        "starters": {
            "c": "#include <stdio.h>\n\nint main(void) {\n    int n, target;\n    if (scanf(\"%d\", &n) != 1) return 0;\n    int a[10005];\n    for (int i = 0; i < n; i++) scanf(\"%d\", &a[i]);\n    scanf(\"%d\", &target);\n    // Print two 0-based indices or -1\n    return 0;\n}\n",
            "cpp": "#include <iostream>\n#include <vector>\n#include <unordered_map>\nusing namespace std;\n\nint main() {\n    int n;\n    if (!(cin >> n)) return 0;\n    vector<int> nums(n);\n    for (int i = 0; i < n; i++) cin >> nums[i];\n    int target;\n    cin >> target;\n    // Write your solution here\n    return 0;\n}\n",
            "java": "import java.util.*;\n\npublic class Main {\n    public static void main(String[] args) {\n        Scanner sc = new Scanner(System.in);\n        if (!sc.hasNextInt()) return;\n        int n = sc.nextInt();\n        int[] nums = new int[n];\n        for (int i = 0; i < n; i++) nums[i] = sc.nextInt();\n        int target = sc.nextInt();\n        // Write your solution here\n    }\n}\n",
            "python": "def solve():\n    n = int(input().strip())\n    nums = list(map(int, input().split()))\n    target = int(input().strip())\n    # Write your solution here\n\nif __name__ == '__main__':\n    solve()\n",
        },
        "cases": [
            ("4\n2 7 11 15\n9", "0 1", False, "nums[0] + nums[1] = 2 + 7 = 9."),
            ("3\n3 2 4\n6", "1 2", False, "nums[1] + nums[2] = 2 + 4 = 6."),
            ("2\n3 3\n6", "0 1", True, None),
            ("5\n-1 -2 -3 -4 -5\n-8", "2 4", True, None),
            ("4\n1 5 9 12\n10", "0 2", True, None),
        ],
    },
    {
        "title": "Maximum Subarray Sum",
        "slug": "maximum-subarray-sum",
        "difficulty": "Medium",
        "topic": "Arrays",
        "description": (
            "Given an integer array nums of length n, find the contiguous non-empty subarray "
            "(containing at least one number) which has the largest sum and print its sum."
        ),
        "input_format": "Line 1: Integer n\nLine 2: n space-separated integers",
        "output_format": "A single integer representing the maximum contiguous subarray sum.",
        "constraints": "1 <= n <= 10^5\n-10^4 <= nums[i] <= 10^4",
        "starters": _make_starters("Read n and array, compute max subarray sum (Kadane's algorithm)"),
        "cases": [
            ("9\n-2 1 -3 4 -1 2 1 -5 4", "6", False, "The subarray [4, -1, 2, 1] has the largest sum 6."),
            ("1\n1", "1", False, "Single element subarray [1] has sum 1."),
            ("5\n5 4 -1 7 8", "23", True, None),
            ("4\n-5 -2 -9 -1", "-1", True, None),
            ("6\n3 -2 5 -1 2 -4", "7", True, None),
        ],
    },
    {
        "title": "Rotate Array Right by K",
        "slug": "rotate-array-right-by-k",
        "difficulty": "Medium",
        "topic": "Arrays",
        "description": (
            "Given an array of n integers and a non-negative integer k, rotate the array to the right "
            "by k steps and print the resulting elements separated by single spaces."
        ),
        "input_format": "Line 1: Two space-separated integers n and k\nLine 2: n space-separated integers",
        "output_format": "n space-separated integers after rotating right by k steps.",
        "constraints": "1 <= n <= 10^5\n0 <= k <= 10^9",
        "starters": _make_starters("Read n, k and array; rotate right by k % n steps"),
        "cases": [
            ("7 3\n1 2 3 4 5 6 7", "5 6 7 1 2 3 4", False, "Rotating 3 steps moves [5, 6, 7] to the front."),
            ("4 2\n-1 -100 3 99", "3 99 -1 -100", False, "Rotating 2 steps swaps halves."),
            ("5 10\n1 2 3 4 5", "1 2 3 4 5", True, None),
            ("5 7\n10 20 30 40 50", "40 50 10 20 30", True, None),
            ("1 5\n42", "42", True, None),
        ],
    },
    {
        "title": "Valid Palindrome Check",
        "slug": "valid-palindrome-check",
        "difficulty": "Easy",
        "topic": "Strings",
        "description": (
            "Given a line of text s, determine whether it is a palindrome after converting all uppercase "
            "letters into lowercase letters and removing all non-alphanumeric characters.\n\n"
            "Print YES if it is a palindrome, or NO otherwise."
        ),
        "input_format": "A single line string s",
        "output_format": "YES or NO",
        "constraints": "1 <= length(s) <= 10^4",
        "starters": _make_starters("Read full line, keep alphanumeric chars lowercase, check palindrome"),
        "cases": [
            ("A man, a plan, a canal: Panama", "YES", False, "Normalized string 'amanaplanacanalpanama' is a palindrome."),
            ("race a car", "NO", False, "Normalized string 'raceacar' is not a palindrome."),
            ("Madam", "YES", True, None),
            ("12321", "YES", True, None),
            ("hello", "NO", True, None),
        ],
    },
    {
        "title": "Reverse Words in a String",
        "slug": "reverse-words-in-a-string",
        "difficulty": "Medium",
        "topic": "Strings",
        "description": (
            "Given an input string s containing words separated by one or more spaces, reverse the order "
            "of the words. Return the words concatenated by a single space with no leading or trailing spaces."
        ),
        "input_format": "A single line string s",
        "output_format": "Words in reverse order separated by a single space.",
        "constraints": "1 <= length(s) <= 10^4",
        "starters": _make_starters("Split line into words, reverse order, join by single space"),
        "cases": [
            ("the sky is blue", "blue is sky the", False, "Words reversed cleanly."),
            ("  hello   world  ", "world hello", False, "Extra spaces are removed."),
            ("a good   example", "example good a", True, None),
            ("OPPS", "OPPS", True, None),
            ("coding in python and cpp", "cpp and python in coding", True, None),
        ],
    },
    {
        "title": "Longest Substring Without Repeating Characters",
        "slug": "longest-substring-without-repeating-characters",
        "difficulty": "Hard",
        "topic": "Strings",
        "description": (
            "Given a string s, find the length of the longest substring without repeating characters."
        ),
        "input_format": "A single string s without spaces",
        "output_format": "An integer denoting the maximum substring length with all unique characters.",
        "constraints": "1 <= length(s) <= 5 * 10^4",
        "starters": _make_starters("Use sliding window with last-seen character positions"),
        "cases": [
            ("abcabcbb", "3", False, "The answer is 'abc', with length 3."),
            ("bbbbb", "1", False, "The answer is 'b', with length 1."),
            ("pwwkew", "3", True, None),
            ("dvdf", "3", True, None),
            ("abcdefg", "7", True, None),
        ],
    },
    {
        "title": "Sum of First N Natural Numbers",
        "slug": "sum-of-first-n-natural-numbers",
        "difficulty": "Easy",
        "topic": "Loops",
        "description": (
            "Given a positive integer n, compute and print the sum of the first n natural numbers: "
            "1 + 2 + 3 + ... + n."
        ),
        "input_format": "A single integer n",
        "output_format": "A single integer representing the sum 1 + 2 + ... + n.",
        "constraints": "1 <= n <= 10^5",
        "starters": {
            "c": "#include <stdio.h>\n\nint main(void) {\n    long long n;\n    if (scanf(\"%lld\", &n) != 1) return 0;\n    // Compute sum 1..n\n    return 0;\n}\n",
            "cpp": "#include <iostream>\nusing namespace std;\n\nint main() {\n    long long n;\n    if (!(cin >> n)) return 0;\n    // Compute sum 1..n\n    return 0;\n}\n",
            "java": "import java.util.*;\n\npublic class Main {\n    public static void main(String[] args) {\n        Scanner sc = new Scanner(System.in);\n        long n = sc.nextLong();\n        // Compute sum 1..n\n    }\n}\n",
            "python": "def solve():\n    n = int(input().strip())\n    # Compute sum 1..n\n\nif __name__ == '__main__':\n    solve()\n",
        },
        "cases": [
            ("5", "15", False, "1 + 2 + 3 + 4 + 5 = 15."),
            ("10", "55", False, "Sum of 1 through 10 is 55."),
            ("1", "1", True, None),
            ("100", "5050", True, None),
            ("10000", "50005000", True, None),
        ],
    },
    {
        "title": "Sum of Digits Until Single Digit",
        "slug": "sum-of-digits-until-single-digit",
        "difficulty": "Easy",
        "topic": "Loops",
        "description": (
            "Given a non-negative integer n, repeatedly add all its digits until the result has only one digit, "
            "and print the resulting single digit."
        ),
        "input_format": "A single non-negative integer n",
        "output_format": "A single digit integer (0 to 9).",
        "constraints": "0 <= n <= 10^9",
        "starters": _make_starters("Loop while n >= 10, summing digits of n"),
        "cases": [
            ("38", "2", False, "3 + 8 = 11, then 1 + 1 = 2."),
            ("0", "0", False, "0 already has a single digit."),
            ("99", "9", True, None),
            ("12345", "6", True, None),
            ("987654", "3", True, None),
        ],
    },
    {
        "title": "Sort Colors (0, 1, 2)",
        "slug": "sort-colors-0-1-2",
        "difficulty": "Medium",
        "topic": "Sorting",
        "description": (
            "Given an array nums with n objects colored red (0), white (1), or blue (2), sort them in ascending "
            "order so that objects of the same color are adjacent (0s, then 1s, then 2s)."
        ),
        "input_format": "Line 1: Integer n\nLine 2: n space-separated integers from {0, 1, 2}",
        "output_format": "n sorted integers separated by single spaces.",
        "constraints": "1 <= n <= 10^5\nnums[i] is 0, 1, or 2",
        "starters": _make_starters("Sort 0s, 1s, 2s using Dutch National Flag or counting sort"),
        "cases": [
            ("6\n2 0 2 1 1 0", "0 0 1 1 2 2", False, "Sorted order groups 0s, 1s, and 2s."),
            ("3\n2 0 1", "0 1 2", False, "Sorted order is 0 1 2."),
            ("5\n1 1 1 1 1", "1 1 1 1 1", True, None),
            ("4\n2 2 0 0", "0 0 2 2", True, None),
            ("7\n1 0 2 1 0 2 1", "0 0 1 1 1 2 2", True, None),
        ],
    },
    {
        "title": "Kth Largest Element in Array",
        "slug": "kth-largest-element-in-array",
        "difficulty": "Medium",
        "topic": "Sorting",
        "description": (
            "Given an integer array nums of size n and an integer k, find and print the kth largest element "
            "in the array (in sorted descending order, counting duplicates)."
        ),
        "input_format": "Line 1: Two space-separated integers n and k\nLine 2: n space-separated integers",
        "output_format": "A single integer: the kth largest element.",
        "constraints": "1 <= k <= n <= 10^5\n-10^4 <= nums[i] <= 10^4",
        "starters": _make_starters("Sort array or use min-heap to find kth largest element"),
        "cases": [
            ("6 2\n3 2 1 5 6 4", "5", False, "Sorted descending: [6, 5, 4, 3, 2, 1]. 2nd largest is 5."),
            ("9 4\n3 2 3 1 2 4 5 5 6", "4", False, "Sorted descending: [6, 5, 5, 4, 3, 3, 2, 2, 1]. 4th is 4."),
            ("1 1\n99", "99", True, None),
            ("5 5\n10 20 30 40 50", "10", True, None),
            ("6 1\n-5 -1 -3 -9 -2 -4", "-1", True, None),
        ],
    },
    {
        "title": "Binary Search in Sorted Array",
        "slug": "binary-search-in-sorted-array",
        "difficulty": "Easy",
        "topic": "Searching",
        "description": (
            "Given a sorted ascending array of n distinct integers and a target value, use binary search "
            "to return the 0-based index of target if found, otherwise print -1."
        ),
        "input_format": "Line 1: Integer n\nLine 2: n sorted space-separated integers\nLine 3: Integer target",
        "output_format": "0-based index of target, or -1 if not present.",
        "constraints": "1 <= n <= 10^5\n-10^9 <= nums[i], target <= 10^9",
        "starters": _make_starters("Implement O(log n) binary search"),
        "cases": [
            ("6\n-1 0 3 5 9 12\n9", "4", False, "9 exists in nums at index 4."),
            ("6\n-1 0 3 5 9 12\n2", "-1", False, "2 does not exist in nums."),
            ("1\n5\n5", "0", True, None),
            ("5\n1 3 5 7 9\n1", "0", True, None),
            ("5\n1 3 5 7 9\n9", "4", True, None),
        ],
    },
    {
        "title": "Search in Rotated Sorted Array",
        "slug": "search-in-rotated-sorted-array",
        "difficulty": "Hard",
        "topic": "Searching",
        "description": (
            "An ascending sorted array of n distinct integers was rotated at an unknown pivot index. "
            "Given the rotated array and a target integer, find the 0-based index of target in O(log n) time, "
            "or print -1 if it is not in the array."
        ),
        "input_format": "Line 1: Integer n\nLine 2: n space-separated distinct integers\nLine 3: Integer target",
        "output_format": "0-based index of target, or -1.",
        "constraints": "1 <= n <= 10^5\nAll elements are unique.",
        "starters": _make_starters("Modified binary search checking which half is sorted"),
        "cases": [
            ("7\n4 5 6 7 0 1 2\n0", "4", False, "0 is located at index 4."),
            ("7\n4 5 6 7 0 1 2\n3", "-1", False, "3 is not in the array."),
            ("1\n1\n0", "-1", True, None),
            ("5\n5 1 2 3 4\n5", "0", True, None),
            ("6\n30 40 50 10 20 25\n20", "4", True, None),
        ],
    },
    {
        "title": "Prime Number Check",
        "slug": "prime-number-check",
        "difficulty": "Easy",
        "topic": "Mathematics",
        "description": (
            "Given a positive integer n, determine whether n is a prime number. "
            "Print PRIME if n is prime, or NOT PRIME otherwise."
        ),
        "input_format": "A single positive integer n",
        "output_format": "PRIME or NOT PRIME",
        "constraints": "1 <= n <= 10^9",
        "starters": _make_starters("Check divisibility up to sqrt(n)"),
        "cases": [
            ("7", "PRIME", False, "7 has only two divisors: 1 and 7."),
            ("12", "NOT PRIME", False, "12 is divisible by 2, 3, 4, and 6."),
            ("1", "NOT PRIME", True, None),
            ("2", "PRIME", True, None),
            ("999983", "PRIME", True, None),
        ],
    },
    {
        "title": "Greatest Common Divisor (GCD)",
        "slug": "greatest-common-divisor-gcd",
        "difficulty": "Easy",
        "topic": "Mathematics",
        "description": (
            "Given two positive integers a and b, find and print their Greatest Common Divisor (GCD) "
            "using the Euclidean algorithm."
        ),
        "input_format": "Two space-separated positive integers a and b",
        "output_format": "A single integer representing gcd(a, b).",
        "constraints": "1 <= a, b <= 10^9",
        "starters": _make_starters("Compute gcd(a, b) via Euclidean algorithm"),
        "cases": [
            ("48 18", "6", False, "6 is the largest integer dividing both 48 and 18."),
            ("17 13", "1", False, "17 and 13 are coprime."),
            ("100 25", "25", True, None),
            ("81 27", "27", True, None),
            ("1071 462", "21", True, None),
        ],
    },
    {
        "title": "Climbing Stairs",
        "slug": "climbing-stairs",
        "difficulty": "Easy",
        "topic": "Dynamic Programming",
        "description": (
            "You are climbing a staircase that takes n steps to reach the top. Each time you can either "
            "climb 1 or 2 steps. In how many distinct ways can you climb to the top?"
        ),
        "input_format": "A single integer n",
        "output_format": "An integer denoting the number of distinct ways.",
        "constraints": "1 <= n <= 45",
        "starters": _make_starters("Dynamic programming: dp[i] = dp[i-1] + dp[i-2]"),
        "cases": [
            ("2", "2", False, "Two ways: (1+1) or (2)."),
            ("3", "3", False, "Three ways: (1+1+1), (1+2), or (2+1)."),
            ("1", "1", True, None),
            ("5", "8", True, None),
            ("10", "89", True, None),
        ],
    },
    {
        "title": "0/1 Knapsack Problem",
        "slug": "0-1-knapsack-problem",
        "difficulty": "Hard",
        "topic": "Dynamic Programming",
        "description": (
            "You are given n items, each with a weight and a value, and a knapsack with maximum capacity W. "
            "Each item can be picked at most once (0/1). Find the maximum total value you can carry "
            "without exceeding capacity W."
        ),
        "input_format": "Line 1: Two integers n and W\nNext n lines: Two integers weight and value per item",
        "output_format": "A single integer representing the maximum achievable value.",
        "constraints": "1 <= n <= 100\n1 <= W <= 10^4\n1 <= weight, value <= 10^4",
        "starters": _make_starters("Use 1D/2D DP over knapsack capacity W"),
        "cases": [
            ("3 50\n10 60\n20 100\n30 120", "220", False, "Pick items with weights 20 and 30 for value 100 + 120 = 220."),
            ("4 7\n1 1\n3 4\n4 5\n5 7", "9", False, "Pick items of weight 3 (val 4) and 4 (val 5) for total 9."),
            ("2 3\n4 10\n5 20", "0", True, None),
            ("3 4\n4 20\n2 10\n2 15", "25", True, None),
            ("4 10\n2 10\n3 15\n5 40\n7 50", "65", True, None),
        ],
    },
]


def seed_database() -> None:
    """Populate 16 problems and optionally create admin/student accounts from env vars."""
    admin_email = (current_app.config.get("ADMIN_EMAIL") or "").lower()
    admin_username = current_app.config.get("ADMIN_USERNAME") or "admin"
    admin_password = current_app.config.get("ADMIN_PASSWORD") or ""

    if admin_email and admin_password:
        admin = User.query.filter_by(email=admin_email).first()
        if not admin:
            admin = User(username=admin_username, email=admin_email, role="admin")
            admin.set_password(admin_password)
            db.session.add(admin)

    student_email = (current_app.config.get("DEMO_STUDENT_EMAIL") or "").lower()
    student_username = current_app.config.get("DEMO_STUDENT_USERNAME") or ""
    student_password = current_app.config.get("DEMO_STUDENT_PASSWORD") or ""

    demo_student = None
    if student_email and student_username and student_password:
        demo_student = User.query.filter_by(email=student_email).first()
        if not demo_student:
            demo_student = User(username=student_username, email=student_email, role="student")
            demo_student.set_password(student_password)
            db.session.add(demo_student)

    db.session.flush()

    for pdata in PROBLEMS_DATA:
        existing = Problem.query.filter_by(slug=pdata["slug"]).first()
        if existing:
            continue

        starters = pdata["starters"]
        problem = Problem(
            title=pdata["title"],
            slug=pdata["slug"],
            difficulty=pdata["difficulty"],
            topic=pdata["topic"],
            description=pdata["description"],
            input_format=pdata["input_format"],
            output_format=pdata["output_format"],
            constraints=pdata["constraints"],
            starter_c=starters["c"],
            starter_cpp=starters["cpp"],
            starter_java=starters["java"],
            starter_python=starters["python"],
            time_limit_sec=2.0,
            memory_limit_kb=128000,
        )
        db.session.add(problem)
        db.session.flush()

        for idx, (inp, out, is_hidden, explanation) in enumerate(pdata["cases"]):
            tc = TestCase(
                problem_id=problem.id,
                input_data=inp,
                expected_output=out,
                is_hidden=is_hidden,
                explanation=explanation,
                order_index=idx,
            )
            db.session.add(tc)

    db.session.flush()

    # Seed realistic initial submissions for demo student only when submissions table is empty
    if Submission.query.count() == 0 and demo_student:
        two_sum = Problem.query.filter_by(slug="two-sum").first()
        sum_n = Problem.query.filter_by(slug="sum-of-first-n-natural-numbers").first()
        now = datetime.now(timezone.utc)

        if two_sum:
            code_two_sum = (
                "def solve():\n"
                "    n = int(input().strip())\n"
                "    nums = list(map(int, input().split()))\n"
                "    target = int(input().strip())\n"
                "    seen = {}\n"
                "    for i, x in enumerate(nums):\n"
                "        if target - x in seen:\n"
                "            print(seen[target - x], i)\n"
                "            return\n"
                "        seen[x] = i\n"
                "    print(-1)\n\n"
                "if __name__ == '__main__':\n"
                "    solve()\n"
            )
            db.session.add(
                Submission(
                    user_id=demo_student.id,
                    problem_id=two_sum.id,
                    language="python",
                    source_code=code_two_sum,
                    verdict="AC",
                    passed_cases=5,
                    total_cases=5,
                    execution_time_ms=28.0,
                    memory_kb=9200,
                    created_at=now,
                )
            )
            db.session.add(
                UserProgress(
                    user_id=demo_student.id,
                    problem_id=two_sum.id,
                    status="Solved",
                    attempts=1,
                    best_time_ms=28.0,
                    solved_at=now,
                )
            )

        if sum_n:
            code_sum_n = (
                "def solve():\n"
                "    n = int(input().strip())\n"
                "    print(n * (n + 1) // 2)\n\n"
                "if __name__ == '__main__':\n"
                "    solve()\n"
            )
            db.session.add(
                Submission(
                    user_id=demo_student.id,
                    problem_id=sum_n.id,
                    language="python",
                    source_code=code_sum_n,
                    verdict="AC",
                    passed_cases=5,
                    total_cases=5,
                    execution_time_ms=22.0,
                    memory_kb=8800,
                    created_at=now,
                )
            )
            db.session.add(
                UserProgress(
                    user_id=demo_student.id,
                    problem_id=sum_n.id,
                    status="Solved",
                    attempts=1,
                    best_time_ms=22.0,
                    solved_at=now,
                )
            )

    db.session.commit()
