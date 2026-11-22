
import unittest

from src.lexer import Lexer
from src.parser import Parser
from src.semantic import SemanticAnalyzer
from src.ir import IRGenerator, IRGenerationError


class TestIRGenerator(unittest.TestCase):

    # ==========================================
    # HELPER METHODS
    # ==========================================

    def compile_source(self, source):

        tokens = Lexer(source).tokenize()

        ast = Parser(tokens).parse()

        SemanticAnalyzer().analyze(ast)

        return IRGenerator().generate(ast)

    def generate_without_semantics(self, source):

        tokens = Lexer(source).tokenize()

        ast = Parser(tokens).parse()

        return IRGenerator().generate(ast)

    def get_function(self, ir, name):

        for function in ir.functions:

            if function.name == name:
                return function

        raise AssertionError(
            f"Function '{name}' not found"
        )

    # ==========================================
    # TEST 1: BASIC IR GENERATION
    # ==========================================

    def test_basic_ir_generation(self):

        source = """
        int main(void) {
            int x = 10;
            return x;
        }
        """

        ir = self.compile_source(source)

        self.assertEqual(len(ir.functions), 1)

        self.assertEqual(
            ir.functions[0].name,
            "main"
        )

    # ==========================================
    # TEST 2: ARITHMETIC PRECEDENCE
    # ==========================================

    def test_arithmetic_precedence(self):

        source = """
        int main(void) {
            int x = 10 + 20 * 3;
            return x;
        }
        """

        ir = self.compile_source(source)

        function = self.get_function(ir, "main")

        operators = [
            instruction.args[0]
            for instruction in function.instructions
            if instruction.op == "binary"
        ]

        self.assertEqual(
            operators,
            ["*", "+"]
        )

    # ==========================================
    # TEST 3: COMPARISON OPERATIONS
    # ==========================================

    def test_comparison_operations(self):

        source = """
        int main(void) {
            int x = 10;

            if (x >= 5)
                return 1;

            return 0;
        }
        """

        ir = self.compile_source(source)

        function = self.get_function(ir, "main")

        comparisons = [
            instruction
            for instruction in function.instructions
            if instruction.op == "compare"
        ]

        self.assertTrue(len(comparisons) > 0)

        self.assertEqual(
            comparisons[0].args[0],
            ">="
        )

    # ==========================================
    # TEST 4: IF ELSE GENERATION
    # ==========================================

    def test_if_else_generation(self):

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

        ir = self.compile_source(source)

        function = self.get_function(ir, "main")

        operations = [
            instruction.op
            for instruction in function.instructions
        ]

        self.assertIn("branch", operations)

        self.assertIn("label", operations)

        self.assertEqual(
            operations[-1],
            "return"
        )

    # ==========================================
    # TEST 5: WHILE LOOP
    # ==========================================

    def test_while_loop_generation(self):

        source = """
        int main(void) {
            int i = 0;

            while (i < 5) {
                i = i + 1;
            }

            return i;
        }
        """

        ir = self.compile_source(source)

        function = self.get_function(ir, "main")

        operations = [
            instruction.op
            for instruction in function.instructions
        ]

        self.assertIn("branch", operations)

        self.assertIn("jump", operations)

        self.assertIn("label", operations)

    # ==========================================
    # TEST 6: FOR LOOP
    # ==========================================

    def test_for_loop_generation(self):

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

        ir = self.compile_source(source)

        function = self.get_function(ir, "main")

        operations = [
            instruction.op
            for instruction in function.instructions
        ]

        self.assertIn("branch", operations)

        self.assertIn("jump", operations)

        self.assertIn("label", operations)

    # ==========================================
    # TEST 7: BREAK AND CONTINUE
    # ==========================================

    def test_break_and_continue(self):

        source = """
        int main(void) {
            int sum = 0;

            for (
                int i = 0;
                i < 5;
                i = i + 1
            ) {

                if (i == 2)
                    continue;

                if (i == 4)
                    break;

                sum = sum + i;
            }

            return sum;
        }
        """

        ir = self.compile_source(source)

        function = self.get_function(ir, "main")

        jumps = [
            instruction
            for instruction in function.instructions
            if instruction.op == "jump"
        ]

        self.assertGreaterEqual(
            len(jumps),
            3
        )

    # ==========================================
    # TEST 8: VARIABLE SHADOWING
    # ==========================================

    def test_variable_shadowing(self):

        source = """
        int main(void) {
            int x = 10;

            {
                int x = 20;
                x = x + 1;
            }

            return x;
        }
        """

        ir = self.compile_source(source)

        function = self.get_function(ir, "main")

        x_variables = [
            variable
            for variable in function.locals
            if variable.source_name == "x"
        ]

        self.assertEqual(
            len(x_variables),
            2
        )

        self.assertNotEqual(
            x_variables[0].identity,
            x_variables[1].identity
        )

    # ==========================================
    # TEST 9: SHORT CIRCUIT AND
    # ==========================================

    def test_short_circuit_and(self):

        source = """
        int main(void) {
            int x = 0;

            if (0 && (x = 1))
                return 1;

            return x;
        }
        """

        ir = self.compile_source(source)

        function = self.get_function(ir, "main")

        branches = [
            instruction
            for instruction in function.instructions
            if instruction.op == "branch"
        ]

        self.assertGreaterEqual(
            len(branches),
            2
        )

    # ==========================================
    # TEST 10: SHORT CIRCUIT OR
    # ==========================================

    def test_short_circuit_or(self):

        source = """
        int main(void) {
            int x = 0;

            if (1 || (x = 2))
                return 1;

            return x;
        }
        """

        ir = self.compile_source(source)

        function = self.get_function(ir, "main")

        branches = [
            instruction
            for instruction in function.instructions
            if instruction.op == "branch"
        ]

        self.assertGreaterEqual(
            len(branches),
            2
        )

    # ==========================================
    # TEST 11: FUNCTION CALL
    # ==========================================

    def test_function_call(self):

        source = """
        int add(int a, int b);

        int add(int a, int b) {
            return a + b;
        }

        int main(void) {
            return add(10, 20);
        }
        """

        ir = self.compile_source(source)

        function = self.get_function(ir, "main")

        calls = [
            instruction
            for instruction in function.instructions
            if instruction.op == "call"
        ]

        self.assertEqual(len(calls), 1)

        self.assertEqual(
            calls[0].args[0],
            "add"
        )

    # ==========================================
    # TEST 12: RECURSIVE FUNCTION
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

        ir = self.compile_source(source)

        fact_function = self.get_function(
            ir,
            "fact"
        )

        recursive_calls = [
            instruction
            for instruction in fact_function.instructions
            if (
                instruction.op == "call"
                and instruction.args[0] == "fact"
            )
        ]

        self.assertEqual(
            len(recursive_calls),
            1
        )

    # ==========================================
    # TEST 13: VOID FUNCTION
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

        ir = self.compile_source(source)

        noop = self.get_function(
            ir,
            "noop"
        )

        self.assertEqual(
            noop.instructions[-1].op,
            "return_void"
        )

    # ==========================================
    # TEST 14: UNIQUE TEMPORARY VARIABLES
    # ==========================================

    def test_unique_temporaries(self):

        source = """
        int main(void) {
            int a = 10;
            int b = 20;
            int c = a + b;

            return c;
        }
        """

        ir = self.compile_source(source)

        function = self.get_function(ir, "main")

        temporaries = [
            instruction.result
            for instruction in function.instructions
            if instruction.result is not None
        ]

        self.assertEqual(
            len(temporaries),
            len(set(temporaries))
        )

    # ==========================================
    # TEST 15: UNIQUE LABELS
    # ==========================================

    def test_unique_labels(self):

        source = """
        int main(void) {
            int x = 10;

            if (x > 5)
                x = 20;
            else
                x = 30;

            return x;
        }
        """

        ir = self.compile_source(source)

        function = self.get_function(ir, "main")

        labels = [
            instruction.args[0]
            for instruction in function.instructions
            if instruction.op == "label"
        ]

        self.assertEqual(
            len(labels),
            len(set(labels))
        )

    # ==========================================
    # TEST 16: ASSIGNMENT ORDER
    # ==========================================

    def test_assignment_order(self):

        source = """
        int main(void) {
            int x = 0;

            x = 10 + 20;

            return x;
        }
        """

        ir = self.compile_source(source)

        function = self.get_function(ir, "main")

        operations = [
            instruction.op
            for instruction in function.instructions
        ]

        binary_index = operations.index("binary")

        store_indices = [
            index
            for index, operation in enumerate(operations)
            if operation == "store"
        ]

        self.assertGreater(
            store_indices[-1],
            binary_index
        )

    # ==========================================
    # TEST 17: INVALID BREAK
    # ==========================================

    def test_break_outside_loop(self):

        source = """
        int main(void) {
            break;
            return 0;
        }
        """

        with self.assertRaises(IRGenerationError):

            self.generate_without_semantics(source)

    # ==========================================
    # TEST 18: INVALID CONTINUE
    # ==========================================

    def test_continue_outside_loop(self):

        source = """
        int main(void) {
            continue;
            return 0;
        }
        """

        with self.assertRaises(IRGenerationError):

            self.generate_without_semantics(source)

    # ==========================================
    # TEST 19: MISSING INTEGER RETURN
    # ==========================================

    def test_missing_integer_return(self):

        source = """
        int main(void) {
            int x = 10;
        }
        """

        with self.assertRaises(IRGenerationError):

            self.generate_without_semantics(source)

    # ==========================================
    # TEST 20: VOID EXPRESSION ERROR
    # ==========================================

    def test_void_expression_error(self):

        source = """
        void noop(void) {
            return;
        }

        int main(void) {
            return noop() + 1;
        }
        """

        with self.assertRaises(IRGenerationError):

            self.generate_without_semantics(source)


# ==================================================
# RUN TESTS
# ==================================================

if __name__ == "__main__":

    unittest.main(verbosity=2)
