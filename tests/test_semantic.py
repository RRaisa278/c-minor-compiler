
import unittest

from src.lexer import Lexer
from src.parser import Parser
from src.semantic import SemanticAnalyzer, SemanticError


class TestSemanticAnalyzer(unittest.TestCase):

    def analyze_source(self, source):
        tokens = Lexer(source).tokenize()
        ast = Parser(tokens).parse()

        analyzer = SemanticAnalyzer()
        return analyzer.analyze(ast)

    # 1. Valid Program
    def test_valid_program(self):

        source = """
        int main(void) {
            int x = 10;
            return x;
        }
        """

        table = self.analyze_source(source)

        self.assertIsNotNone(
            table.lookup_function("main")
        )

    # 2. Undeclared Variable
    def test_undeclared_variable(self):

        source = """
        int main(void) {
            return x;
        }
        """

        with self.assertRaises(SemanticError) as context:
            self.analyze_source(source)

        self.assertEqual(
            context.exception.code,
            "NAME_ERROR"
        )

    # 3. Duplicate Variable
    def test_duplicate_variable(self):

        source = """
        int main(void) {
            int x = 10;
            int x = 20;
            return x;
        }
        """

        with self.assertRaises(SemanticError):
            self.analyze_source(source)

    # 4. Variable Shadowing
    def test_variable_shadowing(self):

        source = """
        int main(void) {
            int x = 10;

            {
                int x = 20;
            }

            return x;
        }
        """

        table = self.analyze_source(source)

        x_symbols = [
            symbol
            for symbol in table.all_symbols
            if symbol.name == "x"
        ]

        self.assertEqual(len(x_symbols), 2)

        self.assertNotEqual(
            x_symbols[0].scope_id,
            x_symbols[1].scope_id
        )

    # 5. Function Argument Mismatch
    def test_function_argument_mismatch(self):

        source = """
        int add(int a, int b);

        int main(void) {
            return add(10);
        }
        """

        with self.assertRaises(SemanticError) as context:
            self.analyze_source(source)

        self.assertEqual(
            context.exception.code,
            "CALL_ERROR"
        )

    # 6. Undeclared Function
    def test_undeclared_function(self):

        source = """
        int main(void) {
            return unknown(10);
        }
        """

        with self.assertRaises(SemanticError):

            self.analyze_source(source)

    # 7. Function Declared But Not Defined
    def test_function_not_defined(self):

        source = """
        int add(int a, int b);

        int main(void) {
            return add(10, 20);
        }
        """

        with self.assertRaises(SemanticError):

            self.analyze_source(source)

    # 8. Invalid Return in Void Function
    def test_invalid_void_return(self):

        source = """
        void display(void) {
            return 10;
        }

        int main(void) {
            return 0;
        }
        """

        with self.assertRaises(SemanticError) as context:

            self.analyze_source(source)

        self.assertEqual(
            context.exception.code,
            "RETURN_ERROR"
        )

    # 9. Missing Return in Int Function
    def test_missing_return(self):

        source = """
        int main(void) {
            int x = 10;
        }
        """

        with self.assertRaises(SemanticError):

            self.analyze_source(source)

    # 10. Break Outside Loop
    def test_break_outside_loop(self):

        source = """
        int main(void) {
            break;
            return 0;
        }
        """

        with self.assertRaises(SemanticError) as context:

            self.analyze_source(source)

        self.assertEqual(
            context.exception.code,
            "CONTROL_FLOW_ERROR"
        )

    # 11. Continue Outside Loop
    def test_continue_outside_loop(self):

        source = """
        int main(void) {
            continue;
            return 0;
        }
        """

        with self.assertRaises(SemanticError):

            self.analyze_source(source)

    # 12. Invalid Assignment Target
    def test_invalid_assignment_target(self):

        source = """
        int main(void) {
            int x = 10;
            (x + 1) = 20;
            return x;
        }
        """

        with self.assertRaises(SemanticError) as context:

            self.analyze_source(source)

        self.assertEqual(
            context.exception.code,
            "TYPE_ERROR"
        )

    # 13. Valid Function Call
    def test_valid_function_call(self):

        source = """
        int add(int a, int b);

        int add(int a, int b) {
            return a + b;
        }

        int main(void) {
            return add(10, 20);
        }
        """

        table = self.analyze_source(source)

        function = table.lookup_function("add")

        self.assertIsNotNone(function)
        self.assertTrue(function.defined)

    # 14. Valid Loop Control
    def test_valid_loop_control(self):

        source = """
        int main(void) {
            int x = 0;

            while (x < 5) {
                x = x + 1;

                if (x == 2) {
                    continue;
                } else {
                    break;
                }
            }

            return x;
        }
        """

        table = self.analyze_source(source)

        self.assertIsNotNone(
            table.lookup_function("main")
        )


if __name__ == "__main__":
    unittest.main()
