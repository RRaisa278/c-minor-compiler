import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMPILER = ROOT / "cminorcc"


class UndefinedPrototypeTests(unittest.TestCase):

    def test_unused_prototype_requires_definition(self):
        source = (
            "int f(void);\n"
            "int main(void) { return 0; }\n"
        )

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test.cm"
            path.write_text(source)

            result = subprocess.run(
                [str(COMPILER), str(path), "--check"],
                capture_output=True,
                text=True,
                timeout=5
            )

            self.assertEqual(result.returncode, 1)
            self.assertIn("NAME_ERROR", result.stderr)


if __name__ == "__main__":
    unittest.main()
