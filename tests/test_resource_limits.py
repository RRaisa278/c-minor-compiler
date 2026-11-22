import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMPILER = ROOT / "cminorcc"


class ResourceLimitTests(unittest.TestCase):

    def check(self, source, expected):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test.cm"
            path.write_text(source, encoding="utf-8")
            result = subprocess.run(
                [str(COMPILER), str(path), "--check"],
                capture_output=True, text=True, timeout=15
            )
            self.assertEqual(
                result.returncode == 0, expected,
                result.stderr or result.stdout
            )

    def test_source_size(self):
        self.check("int main(void) { return 0; }\n", True)
        source = (" " * 2000 + "\n") * 17 + \
                 "int main(void) { return 0; }\n"
        self.check(source, False)

    def test_line_length(self):
        self.check(" " * 2049 + "\nint main(void) { return 0; }", False)

    def test_token_limit(self):
        prefix = "int main(void) {\n"
        suffix = "return 0;\n}\n"

        # Exactly 4,000 tokens: must be accepted.
        self.check(prefix + ";\n" * 3990 + suffix, True)

        # 4,001 tokens: exceeds the documented limit.
        self.check(prefix + ";\n" * 3991 + suffix, False)

    def test_function_limit(self):
        valid = "".join(
            f"int f{i}(void) {{ return 0; }}\n"
            for i in range(31)
        )
        invalid = "".join(
            f"int f{i}(void) {{ return 0; }}\n"
            for i in range(32)
        )
        main = "int main(void) { return 0; }\n"
        self.check(valid + main, True)
        self.check(invalid + main, False)

    def test_parameter_limit(self):
        self.check(
            "int f(int a,int b,int c,int d,int e,int f)"
            "{return a;} int main(void){return 0;}", True
        )
        self.check(
            "int f(int a,int b,int c,int d,int e,int f,int g)"
            "{return a;} int main(void){return 0;}", False
        )

    def test_local_limit(self):
        self.check(
            "int main(void) {" +
            "".join(f"int v{i};" for i in range(64)) +
            "return 0;}", True
        )
        self.check(
            "int main(void) {" +
            "".join(f"int v{i};" for i in range(65)) +
            "return 0;}", False
        )

    def test_block_nesting(self):
        def source(n):
            return ("int main(void) {" + "{" * (n-1) +
                    ";" + "}" * (n-1) + "return 0;}")
        self.check(source(16), True)
        self.check(source(17), False)

    def test_expression_nesting(self):
        def source(n):
            return ("int main(void) { return " +
                    "(" * n + "0" + ")" * n + "; }")
        self.check(source(16), True)
        self.check(source(17), False)


if __name__ == "__main__":
    unittest.main()
