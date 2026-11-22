import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

from src.main import atomic_file_output, atomic_text_output


class TestAtomicOutput(unittest.TestCase):

    def test_assembly_successful_replacement(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            destination = folder / "program.s"
            source = folder / "generated.s"

            destination.write_text("OLD ASSEMBLY")
            source.write_text("NEW ASSEMBLY")

            atomic_file_output(destination, source)

            self.assertEqual(
                destination.read_text(),
                "NEW ASSEMBLY"
            )
            self.assertEqual(
                list(folder.glob(".cminorcc-*.tmp")),
                []
            )

    def test_replace_failure_preserves_old_assembly(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            destination = folder / "program.s"
            source = folder / "generated.s"

            destination.write_text("OLD ASSEMBLY")
            source.write_text("NEW ASSEMBLY")

            with patch(
                "src.main.os.replace",
                side_effect=OSError("Simulated replacement failure")
            ):
                with self.assertRaises(OSError):
                    atomic_file_output(destination, source)

            self.assertEqual(
                destination.read_text(),
                "OLD ASSEMBLY"
            )
            self.assertEqual(
                list(folder.glob(".cminorcc-*.tmp")),
                []
            )

    def test_copy_failure_preserves_old_assembly(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            destination = folder / "program.s"
            source = folder / "generated.s"

            destination.write_text("OLD ASSEMBLY")
            source.write_text("NEW ASSEMBLY")

            with patch(
                "src.main.shutil.copyfile",
                side_effect=OSError("Simulated copy failure")
            ):
                with self.assertRaises(OSError):
                    atomic_file_output(destination, source)

            self.assertEqual(
                destination.read_text(),
                "OLD ASSEMBLY"
            )
            self.assertEqual(
                list(folder.glob(".cminorcc-*.tmp")),
                []
            )

    def test_atomic_text_output(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            destination = folder / "program.ll"

            destination.write_text("OLD LLVM IR")

            atomic_text_output(destination, "NEW LLVM IR")

            self.assertEqual(
                destination.read_text(),
                "NEW LLVM IR"
            )
            self.assertEqual(
                list(folder.glob(".cminorcc-*.tmp")),
                []
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
