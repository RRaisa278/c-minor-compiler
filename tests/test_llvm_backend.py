
import unittest
import tempfile
import re

from pathlib import Path

from src.lexer import Lexer
from src.parser import Parser
from src.semantic import SemanticAnalyzer
from src.ir import IRGenerator
from src.llvm_backend import (
    LLVMBackend,
    LLVMBackendError,
)


class TestLLVMBackend(unittest.TestCase):

    # ==========================================
    # HELPER METHODS
    # ==========================================

    def compile_source(self, source):

        tokens = Lexer(source).tokenize()

        ast = Parser(tokens).parse()

        SemanticAnalyzer().analyze(ast)

        return IRGenerator().generate(ast)

    def generate_llvm(self, source):

        ir_program = self.compile_source(source)

        backend = LLVMBackend()

        return backend.generate(ir_program)

    # ==========================================
    # TEST 1: BASIC LLVM GENERATION
    # ==========================================

    def test_basic_llvm_generation(self):

        source = """
        int main(void) {
            return 0;
        }
        """

        llvm = self.generate_llvm(source)

        self.assertIn("define i32 @main()", llvm)
        self.assertIn("ret i32", llvm)

    # ==========================================
    # TEST 2: MODULE HEADER
    # ==========================================

    def test_module_header(self):

        source = """
        int main(void) {
            return 0;
        }
        """

        llvm = self.generate_llvm(source)

        self.assertIn(
            'source_filename = "cminor"',
            llvm
        )

        self.assertIn(
            'target triple = "x86_64-pc-linux-gnu"',
            llvm
        )

    # ==========================================
    # TEST 3: ARITHMETIC OPERATIONS
    # ==========================================

    def test_arithmetic_operations(self):

        source = """
        int main(void) {
            int x = 10 + 20 * 3;
            return x;
        }
        """

        llvm = self.generate_llvm(source)

        self.assertIn("mul i32", llvm)
        self.assertIn("add i32", llvm)

    # ==========================================
    # TEST 4: VARIABLE ALLOCATION
    # ==========================================

    def test_variable_allocation(self):

        source = """
        int main(void) {
            int x = 10;
            return x;
        }
        """

        llvm = self.generate_llvm(source)

        self.assertIn(
            "%v0.addr = alloca i32",
            llvm
        )

        self.assertIn("store i32", llvm)
        self.assertIn("load i32", llvm)

    # ==========================================
    # TEST 5: COMPARISON OPERATIONS
    # ==========================================

    def test_comparison_operations(self):

        source = """
        int main(void) {
            int x = 10;

            if (x > 5)
                return 1;

            return 0;
        }
        """

        llvm = self.generate_llvm(source)

        self.assertIn("icmp sgt i32", llvm)
        self.assertIn("zext i1", llvm)

    # ==========================================
    # TEST 6: IF ELSE BRANCHING
    # ==========================================

    def test_if_else_branching(self):

        source = """
        int main(void) {
            int x = 10;

            if (x > 5)
                return 1;
            else
                return 0;
            return 0; /* required final top-level return */
        }
        """

        llvm = self.generate_llvm(source)

        self.assertIn("br i1", llvm)
        self.assertIn("label %L0", llvm)
        self.assertIn("ret i32", llvm)

    # ==========================================
    # TEST 7: FUNCTION PARAMETERS
    # ==========================================

    def test_function_parameters(self):

        source = """
        int add(int a, int b) {
            return a + b;
        }

        int main(void) {
            return add(10, 20);
        }
        """

        llvm = self.generate_llvm(source)

        self.assertIn(
            "define i32 @add(i32 %arg0, i32 %arg1)",
            llvm
        )

        self.assertIn("store i32 %arg0", llvm)
        self.assertIn("store i32 %arg1", llvm)

    # ==========================================
    # TEST 8: FUNCTION CALL
    # ==========================================

    def test_function_call(self):

        source = """
        int add(int a, int b);

        int main(void) {
            return add(10, 20);
        }

        int add(int a, int b) {
            return a + b;
        }
        """

        llvm = self.generate_llvm(source)

        self.assertIn("call i32 @add", llvm)

    # ==========================================
    # TEST 9: RECURSIVE FUNCTION
    # ==========================================

    def test_recursive_function(self):

        source = """
        int fact(int n);

        int fact(int n) {
            if (n <= 1)
                return 1;

            return n * fact(n - 1);
        }

        int main(void) {
            return fact(5);
        }
        """

        llvm = self.generate_llvm(source)

        self.assertIn("call i32 @fact", llvm)

    # ==========================================
    # TEST 10: VOID FUNCTION
    # ==========================================

    def test_void_function(self):

        source = """
        void noop(void) {
            return;
        }

        int main(void) {
            noop();
            return 0;
        }
        """

        llvm = self.generate_llvm(source)

        self.assertIn("define void @noop()", llvm)
        self.assertIn("call void @noop()", llvm)
        self.assertIn("ret void", llvm)

    # ==========================================
    # TEST 11: WHILE LOOP
    # ==========================================

    def test_while_loop(self):

        source = """
        int main(void) {
            int i = 0;

            while (i < 5) {
                i = i + 1;
            }

            return i;
        }
        """

        llvm = self.generate_llvm(source)

        self.assertIn("br label", llvm)
        self.assertIn("icmp slt i32", llvm)
        self.assertIn("br i1", llvm)

    # ==========================================
    # TEST 12: FOR LOOP
    # ==========================================

    def test_for_loop(self):

        source = """
        int main(void) {
            int sum = 0;

            for (
                int i = 0;
                i < 5;
                i = i + 1
            ) {
                sum = sum + i;
            }

            return sum;
        }
        """

        llvm = self.generate_llvm(source)

        self.assertIn("icmp slt i32", llvm)
        self.assertIn("br label", llvm)
        self.assertIn("br i1", llvm)

    # ==========================================
    # TEST 13: BREAK AND CONTINUE
    # ==========================================

    def test_break_and_continue(self):

        source = """
        int main(void) {
            int i = 0;

            for (
                int j = 0;
                j < 5;
                j = j + 1
            ) {

                if (j == 2)
                    continue;

                if (j == 4)
                    break;

                i = i + 1;
            }

            return i;
        }
        """

        llvm = self.generate_llvm(source)

        self.assertIn("br label", llvm)
        self.assertIn("br i1", llvm)

    # ==========================================
    # TEST 14: SHORT CIRCUIT AND
    # ==========================================

    def test_short_circuit_and(self):

        source = """
        int main(void) {
            int x = 0;

            if (0 && (x = 1))
                return 1;

            return 0;
        }
        """

        llvm = self.generate_llvm(source)

        self.assertIn("br i1", llvm)
        self.assertIn("label %", llvm)

    # ==========================================
    # TEST 15: SHORT CIRCUIT OR
    # ==========================================

    def test_short_circuit_or(self):

        source = """
        int main(void) {
            int x = 0;

            if (1 || (x = 2))
                return 1;

            return 0;
        }
        """

        llvm = self.generate_llvm(source)

        self.assertIn("br i1", llvm)
        self.assertIn("label %", llvm)

    # ==========================================
    # TEST 16: UNARY OPERATIONS
    # ==========================================

    def test_unary_operations(self):

        source = """
        int main(void) {
            int x = 10;
            int y = -x;
            return y;
        }
        """

        llvm = self.generate_llvm(source)

        self.assertIn("sub i32 0", llvm)

    # ==========================================
    # TEST 17: UNIQUE LLVM TEMPORARIES
    # ==========================================

    def test_unique_llvm_temporaries(self):

        source = """
        int main(void) {
            int x = 10;
            int y = 20;

            if (x < y)
                return x + y;

            return 0;
        }
        """

        llvm = self.generate_llvm(source)

        # Collect all LLVM SSA value definitions.

        definitions = re.findall(
            r"^\s*(%[-a-zA-Z$._0-9]+)\s*=",
            llvm,
            re.MULTILINE
        )

        # At least one comparison temporary must exist.

        self.assertIn(
            "%llvm_cond_0",
            definitions
        )

        # Every SSA value must be defined only once.

        self.assertEqual(
            len(definitions),
            len(set(definitions))
        )

    # ==========================================
    # TEST 18: INVALID INPUT
    # ==========================================

    def test_invalid_ir_input(self):

        backend = LLVMBackend()

        with self.assertRaises(TypeError):

            backend.generate(None)

    # ==========================================
    # TEST 19: WRITE LLVM FILE
    # ==========================================

    def test_write_llvm_file(self):

        source = """
        int main(void) {
            return 42;
        }
        """

        ir_program = self.compile_source(source)

        backend = LLVMBackend()

        with tempfile.TemporaryDirectory() as directory:

            output_path = (
                Path(directory) / "output.ll"
            )

            result = backend.write_to_file(
                ir_program,
                str(output_path)
            )

            self.assertTrue(output_path.exists())

            self.assertEqual(result, output_path)

            content = output_path.read_text(
                encoding="utf-8"
            )

            self.assertIn(
                "define i32 @main()",
                content
            )

    # ==========================================
    # TEST 20: CUSTOM TARGET TRIPLE
    # ==========================================

    def test_custom_target_triple(self):

        source = """
        int main(void) {
            return 0;
        }
        """

        ir_program = self.compile_source(source)

        backend = LLVMBackend(
            target_triple="x86_64-pc-linux-gnu"
        )

        llvm = backend.generate(
            ir_program,
            source_filename="test_program.c"
        )

        self.assertIn(
            'source_filename = "test_program.c"',
            llvm
        )

        self.assertIn(
            'target triple = "x86_64-pc-linux-gnu"',
            llvm
        )


# ==========================================
# RUN TESTS
# ==========================================

if __name__ == "__main__":

    unittest.main(verbosity=2)
