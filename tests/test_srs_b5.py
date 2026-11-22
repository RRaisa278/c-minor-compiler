import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMPILER = ROOT / "cminorcc"


class TestSRSAppendixB5(unittest.TestCase):

    def compile_and_run(self, source, folder, name):
        src = folder / f"{name}.cm"
        asm = folder / f"{name}.s"
        exe = folder / name

        src.write_text(source, encoding="utf-8")

        subprocess.run(
            [str(COMPILER), str(src), "-o", str(asm)],
            capture_output=True, text=True,
            cwd=ROOT, timeout=5, check=True
        )

        subprocess.run(
            ["gcc", "-no-pie", str(asm), "-o", str(exe)],
            capture_output=True, text=True,
            timeout=5, check=True
        )

        result = subprocess.run(
            [str(exe)], capture_output=True,
            timeout=5
        )
        self.assertEqual(result.returncode, 0)

    def test_valid_directive_looking_comment(self):
        with tempfile.TemporaryDirectory() as d:
            self.compile_and_run(
                """int main(void) {
                    // #include <stdio.h>
                    return 0;
                }""",
                Path(d), "comment"
            )

    def test_valid_separated_tokens(self):
        with tempfile.TemporaryDirectory() as d:
            self.compile_and_run(
                """int main(void) {
                    int/**/name = 1;
                    return name - 1;
                }""",
                Path(d), "tokens"
            )


    def test_lf_line_splicing_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "lf_splice.cm"
            path.write_bytes(
                b"int main(void) { \\\n return 0; }\n"
            )

            result = subprocess.run(
                [str(COMPILER), str(path), "--check"],
                capture_output=True,
                text=True,
                cwd=ROOT,
                timeout=5
            )

            self.assertNotEqual(result.returncode, 0)
            self.assertIn(
                "UNSUPPORTED_LINE_SPLICING",
                result.stderr
            )

    def test_crlf_line_splicing_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "crlf_splice.cm"
            path.write_bytes(
                b"int main(void) { \\\r\n return 0; }\r\n"
            )

            result = subprocess.run(
                [str(COMPILER), str(path), "--check"],
                capture_output=True,
                text=True,
                cwd=ROOT,
                timeout=5
            )

            self.assertNotEqual(result.returncode, 0)
            self.assertIn(
                "UNSUPPORTED_LINE_SPLICING",
                result.stderr
            )

    def test_invalid_inputs(self):
        cases = [
            ("include_directive",
             "#include <stdio.h>",
             "UNSUPPORTED_PREPROCESSING_DIRECTIVE"),

            ("digraph_directive",
             "%:define X 5",
             "UNSUPPORTED_PREPROCESSING_DIRECTIVE"),

            ("unterminated_comment",
             "int main(void) { int x /* unterminated",
             "LEXICAL_ERROR"),

            ("hex_literal",
             "int main(void) { int x = 0x10; return 0; }",
             "UNSUPPORTED_FEATURE"),

            ("integer_overflow",
             "int main(void) { int x = 2147483648; return 0; }",
             "UNSUPPORTED_FEATURE"),

            ("leading_zero",
             "int main(void) { int x = 012; return 0; }",
             "UNSUPPORTED_FEATURE"),

            ("duplicate_variable",
             "int main(void) { int x = 1; int x = 2; return 0; }",
             "NAME_ERROR"),

            ("array_declaration",
             "int main(void) { int x[2]; return 0; }",
             "UNSUPPORTED_FEATURE"),

            ("float_declaration",
             "int main(void) { float x; return 0; }",
             "UNSUPPORTED_FEATURE"),

            ("pointer_declaration",
             "int main(void) { int *p; return 0; }",
             "UNSUPPORTED_FEATURE"),

            ("undefined_function",
             "int f(void); int main(void) { return f(); }",
             "NAME_ERROR"),

            ("break_outside_loop",
             "int main(void) { break; return 0; }",
             "CONTROL_FLOW_ERROR"),

            ("missing_top_level_return",
             "int main(void) { if (1) return 0; }",
             "RETURN_ERROR"),

            ("increment_operator",
             "int main(void) { int x = 5; x++; return 0; }",
             "UNSUPPORTED_FEATURE"),

            ("empty_int_return",
             "int main(void) { return; }",
             "RETURN_ERROR"),

            ("void_return_value",
             "void f(void) { return 1; } "
             "int main(void) { return 0; }",
             "RETURN_ERROR"),
        ]

        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)

            for name, source, expected in cases:
                with self.subTest(case=name):
                    path = folder / f"{name}.cm"
                    path.write_text(source, encoding="utf-8")

                    result = subprocess.run(
                        [str(COMPILER), str(path), "--check"],
                        capture_output=True,
                        text=True,
                        cwd=ROOT,
                        timeout=5
                    )

                    self.assertNotEqual(
                        result.returncode, 0,
                        f"Invalid input accepted: {name}"
                    )

                    self.assertIn(
                        expected, result.stderr,
                        f"Wrong diagnostic for {name}: {result.stderr}"
                    )


if __name__ == "__main__":
    unittest.main(verbosity=2)
