#!/usr/bin/env python3
"""50 distinct C Minor acceptance cases with persistent evidence."""

import csv
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMPILER = ROOT / "cminorcc"
CASES = ROOT / "tests" / "acceptance"
EVIDENCE = ROOT / "build" / "submission_evidence"
CASES.mkdir(parents=True, exist_ok=True)
EVIDENCE.mkdir(parents=True, exist_ok=True)

items = []

def positive(name, source):
    items.append((name, "positive", source, ""))

def negative(name, source, category):
    items.append((name, "negative", source, category))

# 4 normative SRS Appendix B examples
for file in sorted((ROOT / "examples").glob("b[1-4]_*.cm")):
    positive(file.stem, file.read_text(encoding="utf-8"))

# 20 additional positive cases exercising expression semantics
expressions = [
    ("addition", "7 + 8", 15),
    ("subtraction", "25 - 9", 16),
    ("multiplication", "6 * 7", 42),
    ("division", "23 / 5", 4),
    ("remainder", "23 % 5", 3),
    ("precedence", "2 + 3 * 4", 14),
    ("parentheses", "(2 + 3) * 4", 20),
    ("unary_minus", "-7 + 10", 3),
    ("unary_plus", "+7", 7),
    ("logical_not", "!0", 1),
    ("not_nonzero", "!8", 0),
    ("less_than", "3 < 5", 1),
    ("less_equal", "5 <= 5", 1),
    ("greater_than", "9 > 4", 1),
    ("greater_equal", "3 >= 4", 0),
    ("equal", "5 == 5", 1),
    ("not_equal", "5 != 5", 0),
    ("logical_and", "3 && 4", 1),
    ("logical_or", "0 || 5", 1),
    ("signed_division", "-23 / 5", -4),
]

for name, expression, expected in expressions:
    positive(
        name,
        "int main(void) {\n"
        f"    int result = {expression};\n"
        f"    if (result != ({expected})) return 1;\n"
        "    return 0;\n"
        "}\n"
    )

# 16 negative cases from SRS Appendix B.5
b5 = [
    ("include", "#include <stdio.h>", "UNSUPPORTED_PREPROCESSING_DIRECTIVE"),
    ("digraph", "%:define X 5", "UNSUPPORTED_PREPROCESSING_DIRECTIVE"),
    ("unterminated_comment", "int main(void){ /* unfinished", "LEXICAL_ERROR"),
    ("hex", "int main(void){int x=0x10;return 0;}", "UNSUPPORTED_FEATURE"),
    ("overflow", "int main(void){int x=2147483648;return 0;}", "UNSUPPORTED_FEATURE"),
    ("leading_zero", "int main(void){int x=012;return 0;}", "UNSUPPORTED_FEATURE"),
    ("duplicate", "int main(void){int x=5;int x=6;return 0;}", "NAME_ERROR"),
    ("array", "int main(void){int x[2];return 0;}", "UNSUPPORTED_FEATURE"),
    ("float", "int main(void){float x;return 0;}", "UNSUPPORTED_FEATURE"),
    ("pointer", "int main(void){int *p;return 0;}", "UNSUPPORTED_FEATURE"),
    ("undefined_func", "int f(void);int main(void){return f();}", "NAME_ERROR"),
    ("break_outside", "int main(void){break;return 0;}", "CONTROL_FLOW_ERROR"),
    ("missing_final_return", "int main(void){if(1)return 0;}", "RETURN_ERROR"),
    ("increment", "int main(void){int x=2;x++;return 0;}", "UNSUPPORTED_FEATURE"),
    ("empty_return", "int main(void){return;}", "RETURN_ERROR"),
    ("void_value_return", "void f(void){return 1;}int main(void){return 0;}", "RETURN_ERROR"),
]

for name, source, category in b5:
    negative(name, source, category)

# 10 more different malformed/unsupported source cases
extra = [
    ("invalid_character", "int main(void){@ return 0;}", "LEXICAL_ERROR"),
    ("binary_literal", "int main(void){int x=0b10;return 0;}", "UNSUPPORTED_FEATURE"),
    ("unsigned_suffix", "int main(void){int x=4u;return 0;}", "UNSUPPORTED_FEATURE"),
    ("float_literal", "int main(void){int x=1.0;return 0;}", "UNSUPPORTED_FEATURE"),
    ("missing_semicolon", "int main(void){int x=2 return 0;}", "SYNTAX_ERROR"),
    ("unknown_variable", "int main(void){return unknown;}", "NAME_ERROR"),
    ("continue_outside", "int main(void){continue;return 0;}", "CONTROL_FLOW_ERROR"),
    ("invalid_assignment", "int main(void){(1+2)=3;return 0;}", "TYPE_ERROR"),
    ("unclosed_block", "int main(void){return 0;", "SYNTAX_ERROR"),
    ("shift_operator", "int main(void){int x=1<<2;return 0;}", "UNSUPPORTED_FEATURE"),
]

for name, source, category in extra:
    negative(name, source, category)

assert len(items) == 50, f"Expected 50 cases; got {len(items)}"
assert len(set(name for name, _, _, _ in items)) == 50

def run(command):
    return subprocess.run(
        [str(x) for x in command],
        cwd=ROOT, capture_output=True, text=True, timeout=5
    )

results = []

with tempfile.TemporaryDirectory() as temp:
    temp_path = Path(temp)

    for index, (name, kind, source, category) in enumerate(items, 1):
        path = CASES / f"{index:02d}_{name}.cm"
        path.write_text(source, encoding="utf-8")

        result = "FAIL"
        observed = ""

        try:
            if kind == "positive":
                asm = temp_path / f"{index}.s"
                obj = temp_path / f"{index}.o"
                exe = temp_path / f"{index}"

                compile_result = run(
                    [COMPILER, path, "-o", asm]
                )

                if compile_result.returncode != 0:
                    observed = "compiler error: " + compile_result.stderr.strip()

                else:
                    object_result = run(
                        ["gcc", "-c", asm, "-o", obj]
                    )

                    if object_result.returncode != 0:
                        observed = "assembler error: " + object_result.stderr.strip()

                    else:
                        link_result = run(
                            ["gcc", "-no-pie", obj, "-o", exe]
                        )

                        if link_result.returncode != 0:
                            observed = "link error: " + link_result.stderr.strip()

                        else:
                            execution = run([exe])
                            observed = f"native exit={execution.returncode}"

                            if execution.returncode == 0:
                                result = "PASS"

            else:
                check = run([COMPILER, path, "--check"])
                diagnostic = check.stderr.strip()
                location_found = bool(
                    re.search(r":\d+:\d+: error:", diagnostic)
                )

                observed = (
                    f"compiler exit={check.returncode}; "
                    + diagnostic[:180].replace("\n", " ")
                )

                if (
                    check.returncode == 1
                    and category in diagnostic
                    and location_found
                ):
                    result = "PASS"

        except subprocess.TimeoutExpired:
            observed = "TIMEOUT: exceeded 5 seconds"

        results.append({
            "id": f"AC-{index:02d}",
            "name": name,
            "kind": kind,
            "source": str(path.relative_to(ROOT)),
            "expected": (
                "native exit=0"
                if kind == "positive"
                else f"exit=1, {category}, source location"
            ),
            "observed": observed,
            "status": result
        })

        print(f"{result}: AC-{index:02d} {name}", flush=True)

report = EVIDENCE / "acceptance_50_results.csv"

with report.open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=list(results[0]))
    writer.writeheader()
    writer.writerows(results)

passed = sum(r["status"] == "PASS" for r in results)
failed = len(results) - passed

summary = (
    f"Total: {len(results)}\n"
    f"Positive: {sum(r['kind'] == 'positive' for r in results)}\n"
    f"Negative: {sum(r['kind'] == 'negative' for r in results)}\n"
    f"PASS: {passed}\n"
    f"FAIL: {failed}\n"
    f"Evidence: {report.relative_to(ROOT)}\n"
)

(EVIDENCE / "acceptance_50_summary.txt").write_text(summary)
print("\n===== FINAL ACCEPTANCE SUMMARY =====")
print(summary)

sys.exit(0 if failed == 0 else 1)
