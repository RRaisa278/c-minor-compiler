import subprocess
import unittest
import tempfile
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
COMPILER = PROJECT_ROOT / "cminorcc"
BUILD = PROJECT_ROOT / "build"


class TestMalformedCLI(unittest.TestCase):

    TEST_CASES = [
        ("malformed_test.cm", "Expected ';'"),
        ("malformed_variable.cm", "Undeclared variable"),
        ("malformed_duplicate.cm", "Duplicate declaration"),
        ("malformed_character.cm", "Unexpected character"),
        ("malformed_return.cm", "must return an int expression"),
        ("malformed_arguments.cm", "expects 2 arguments"),
        ("malformed_function.cm", "was not declared before use"),
        ("malformed_break.cm", "break used outside a loop"),
        ("malformed_continue.cm", "continue used outside a loop"),
    ]

    def test_malformed_programs(self):

        for filename, expected_error in self.TEST_CASES:

            with self.subTest(filename=filename):

                source = BUILD / filename

                self.assertTrue(
                    source.exists(),
                    f"Test file missing: {filename}"
                )

                result = subprocess.run(
                    [
                        str(COMPILER),
                        str(source),
                        "--check"
                    ],
                    capture_output=True,
                    text=True,
                    cwd=PROJECT_ROOT,
                    timeout=5
                )

                output = result.stdout + result.stderr

                self.assertNotEqual(
                    result.returncode,
                    0,
                    f"Invalid program was accepted: {filename}"
                )

                self.assertIn(
                    expected_error,
                    output,
                    f"Expected error not found in {filename}: {output}"
                )


    def test_100_malformed_inputs(self):
        # 100 distinct source files, covering lexical, grammar and semantic
        # mutations instead of repeating only the same invalid character.
        def mutation(index):
            cases = [
                ("@", "LEXICAL_ERROR"),
                ("#include <stdio.h>", "UNSUPPORTED_PREPROCESSING_DIRECTIVE"),
                (f"int bad_{index} = 00;", "UNSUPPORTED_FEATURE"),
                (f"int bad_{index} = 0x10;", "UNSUPPORTED_FEATURE"),
                (f"int bad_{index}[2];", "UNSUPPORTED_FEATURE"),
                (f"int bad_{index} = 1.0;", "UNSUPPORTED_FEATURE"),
                (f"int bad_{index} = 2147483648;", "UNSUPPORTED_FEATURE"),
                (f"int bad_{index} = 1 << 2;", "UNSUPPORTED_FEATURE"),
                (f"int bad_{index} = 1; bad_{index}++;", "UNSUPPORTED_FEATURE"),
                (f"int bad_{index} = unknown_{index};", "NAME_ERROR"),
                ("continue;", "CONTROL_FLOW_ERROR"),
                ("return;", "RETURN_ERROR"),
                (f"int bad_{index} = 3", "SYNTAX_ERROR"),
                (f"int bad_{index} = 4u;", "UNSUPPORTED_FEATURE"),
                (f"int bad_{index} = 0b10;", "UNSUPPORTED_FEATURE"),
            ]
            return cases[index % len(cases)]

        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            for index in range(100):
                with self.subTest(case=index + 1):
                    invalid_line, expected_category = mutation(index)
                    source = "\n".join([
                        "int main(void) {",
                        f"    int value_{index} = {index};",
                        f"    {invalid_line}",
                        "    return 0;",
                        "}",
                        ""
                    ])
                    source_file = temp_path / f"malformed_{index + 1}.cm"
                    source_file.write_text(source, encoding="utf-8")
                    result = subprocess.run(
                        [str(COMPILER), str(source_file), "--check"],
                        capture_output=True, text=True,
                        cwd=PROJECT_ROOT, timeout=5
                    )
                    self.assertEqual(result.returncode, 1)
                    self.assertIn(expected_category, result.stderr)
                    self.assertIn(str(source_file) + ":", result.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
