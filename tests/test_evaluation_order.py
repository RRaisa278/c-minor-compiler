import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMPILER = ROOT / "cminorcc"


class EvaluationOrderTests(unittest.TestCase):

    def check_native(self, source):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            src = folder / "order.cm"
            asm = folder / "order.s"
            obj = folder / "order.o"
            exe = folder / "order"

            src.write_text(source, encoding="utf-8")

            commands = [
                [str(COMPILER), str(src), "-o", str(asm)],
                ["gcc", "-c", str(asm), "-o", str(obj)],
                ["gcc", "-no-pie", str(obj), "-o", str(exe)],
                [str(exe)],
            ]

            for command in commands:
                result = subprocess.run(
                    command,
                    capture_output=True,
                    text=True,
                    timeout=15,
                    cwd=ROOT,
                )
                self.assertEqual(
                    result.returncode,
                    0,
                    result.stderr or result.stdout,
                )

    def test_binary_left_to_right(self):
        self.check_native("""
            int main(void) {
                int x = 1;
                int result = x + (x = 5);
                if (result != 6) return 1;
                return 0;
            }
        """)

    def test_function_arguments_left_to_right(self):
        self.check_native("""
            int pair(int a, int b) {
                return a * 10 + b;
            }

            int main(void) {
                int x = 1;
                int result = pair(x, (x = 7));
                if (result != 17) return 1;
                return 0;
            }
        """)


if __name__ == "__main__":
    unittest.main()
