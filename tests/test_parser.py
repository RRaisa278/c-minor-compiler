
import unittest

from src.lexer import Lexer
from src.parser import Parser, ParserError

from src.ast_nodes import (
    FunctionDeclaration,
    FunctionPrototype,
    VariableDeclaration,
    BinaryExpression,
    IntegerLiteral,
    IfStatement,
    WhileStatement,
    ForStatement,
    ReturnStatement,
    AssignmentExpression,
    CallExpression,
    ContinueStatement,
    ParenthesizedExpression,
    ExpressionStatement,
)


class TestParser(unittest.TestCase):

    def parse_source(self, source):
        tokens = Lexer(source).tokenize()
        return Parser(tokens).parse()

    def test_function_definition(self):
        source = "int main(void) { return 0; }"

        ast = self.parse_source(source)

        self.assertIsInstance(ast.declarations[0], FunctionDeclaration)
        self.assertEqual(ast.declarations[0].name, "main")

    def test_function_prototype(self):
        source = "int add(int, int);"

        ast = self.parse_source(source)

        self.assertIsInstance(ast.declarations[0], FunctionPrototype)
        self.assertEqual(len(ast.declarations[0].parameters), 2)

    def test_variable_declaration(self):
        source = "int main(void) { int x = 10; return x; }"

        ast = self.parse_source(source)

        variable = ast.declarations[0].body.statements[0]

        self.assertIsInstance(variable, VariableDeclaration)
        self.assertEqual(variable.name, "x")

    def test_operator_precedence(self):
        source = "int main(void) { int x = 10 + 20 * 3; return x; }"

        ast = self.parse_source(source)

        expression = ast.declarations[0].body.statements[0].initializer

        self.assertIsInstance(expression, BinaryExpression)
        self.assertEqual(expression.operator, "+")

        self.assertIsInstance(expression.right, BinaryExpression)
        self.assertEqual(expression.right.operator, "*")

    def test_left_associativity(self):
        source = "int main(void) { int x = 10 - 3 - 2; return x; }"

        ast = self.parse_source(source)

        expression = ast.declarations[0].body.statements[0].initializer

        self.assertIsInstance(expression.left, BinaryExpression)
        self.assertEqual(expression.operator, "-")

    def test_assignment_right_associativity(self):
        source = "int main(void) { a = b = 3; return 0; }"

        ast = self.parse_source(source)

        expression = ast.declarations[0].body.statements[0].expression

        self.assertIsInstance(expression, AssignmentExpression)
        self.assertIsInstance(expression.value, AssignmentExpression)

    def test_if_else_statement(self):
        source = """
        int main(void) {
            if (1) return 10;
            else return 0;
        }
        """

        ast = self.parse_source(source)

        statement = ast.declarations[0].body.statements[0]

        self.assertIsInstance(statement, IfStatement)
        self.assertIsNotNone(statement.else_branch)

    def test_while_loop(self):
        source = """
        int main(void) {
            int x = 0;
            while (x < 5) {
                x = x + 1;
            }
            return x;
        }
        """

        ast = self.parse_source(source)

        statement = ast.declarations[0].body.statements[1]

        self.assertIsInstance(statement, WhileStatement)

    def test_for_loop(self):
        source = """
        int main(void) {
            for (int i = 0; i < 5; i = i + 1) {
                continue;
            }
            return 0;
        }
        """

        ast = self.parse_source(source)

        statement = ast.declarations[0].body.statements[0]

        self.assertIsInstance(statement, ForStatement)
        self.assertIsInstance(statement.initializer, VariableDeclaration)
        self.assertIsInstance(statement.body.statements[0], ContinueStatement)

    def test_function_call(self):
        source = "int main(void) { return add(2, 3); }"

        ast = self.parse_source(source)

        expression = ast.declarations[0].body.statements[0].value

        self.assertIsInstance(expression, CallExpression)
        self.assertEqual(len(expression.arguments), 2)

    def test_parenthesized_expression(self):
        source = "int main(void) { int x = (10 + 20) * 3; return x; }"

        ast = self.parse_source(source)

        expression = ast.declarations[0].body.statements[0].initializer

        self.assertEqual(expression.operator, "*")
        self.assertIsInstance(expression.left, ParenthesizedExpression)

    def test_empty_expression_statement(self):
        source = "int main(void) { ; return 0; }"

        ast = self.parse_source(source)

        statement = ast.declarations[0].body.statements[0]

        self.assertIsInstance(statement, ExpressionStatement)
        self.assertIsNone(statement.expression)

    def test_missing_semicolon(self):
        source = "int main(void) { return 0 }"

        with self.assertRaises(ParserError):
            self.parse_source(source)


    def test_ast_source_path_tracking(self):
        source_path = "example.cm"

        source = """
        int main(void) {
            int x = 10;
            return x;
        }
        """

        tokens = Lexer(
            source,
            source_path=source_path
        ).tokenize()

        ast = Parser(tokens).parse()

        function = ast.declarations[0]
        variable = function.body.statements[0]
        return_statement = function.body.statements[1]

        self.assertEqual(function.span.source_path, source_path)
        self.assertEqual(variable.span.source_path, source_path)
        self.assertEqual(return_statement.span.source_path, source_path)


if __name__ == "__main__":
    unittest.main()
