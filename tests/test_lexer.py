
import unittest

from src.lexer import Lexer, LexerError
from src.tokens import TokenType


class TestLexer(unittest.TestCase):

    def test_keywords_and_identifiers(self):
        source = "int age return"
        tokens = Lexer(source).tokenize()

        self.assertEqual(tokens[0].type, TokenType.INT)
        self.assertEqual(tokens[1].type, TokenType.IDENTIFIER)
        self.assertEqual(tokens[2].type, TokenType.RETURN)
        self.assertEqual(tokens[3].type, TokenType.EOF)

    def test_integer_numbers(self):
        source = "123 456"
        tokens = Lexer(source).tokenize()

        self.assertEqual(tokens[0].type, TokenType.INTEGER)
        self.assertEqual(tokens[0].lexeme, "123")

        self.assertEqual(tokens[1].type, TokenType.INTEGER)
        self.assertEqual(tokens[1].lexeme, "456")

    def test_arithmetic_operators(self):
        source = "+ - * / %"
        tokens = Lexer(source).tokenize()

        expected = [
            TokenType.PLUS,
            TokenType.MINUS,
            TokenType.MULTIPLY,
            TokenType.DIVIDE,
            TokenType.MODULO,
            TokenType.EOF
        ]

        self.assertEqual(
            [token.type for token in tokens],
            expected
        )

    def test_comparison_and_logical_operators(self):
        source = ">= <= == != && ||"
        tokens = Lexer(source).tokenize()

        expected = [
            TokenType.GREATER_EQUAL,
            TokenType.LESS_EQUAL,
            TokenType.EQUAL,
            TokenType.NOT_EQUAL,
            TokenType.AND,
            TokenType.OR,
            TokenType.EOF
        ]

        self.assertEqual(
            [token.type for token in tokens],
            expected
        )

    def test_single_line_comment(self):
        source = "int x = 10; // comment"
        tokens = Lexer(source).tokenize()

        self.assertEqual(len(tokens), 6)
        self.assertEqual(tokens[0].type, TokenType.INT)
        self.assertEqual(tokens[-1].type, TokenType.EOF)

    def test_multi_line_comment(self):
        source = "int x; /* comment */ return x;"
        tokens = Lexer(source).tokenize()

        self.assertEqual(tokens[0].type, TokenType.INT)
        self.assertEqual(tokens[3].type, TokenType.RETURN)

    def test_line_number_tracking(self):
        source = "int x;\nreturn x;"
        tokens = Lexer(source).tokenize()

        return_token = tokens[3]

        self.assertEqual(return_token.type, TokenType.RETURN)
        self.assertEqual(return_token.line, 2)

    def test_invalid_character(self):
        with self.assertRaises(LexerError):
            Lexer("@").tokenize()

    def test_unterminated_comment(self):
        with self.assertRaises(LexerError):
            Lexer("/* unfinished comment").tokenize()


    def test_hash_preprocessor_directive_rejected(self):
        with self.assertRaises(LexerError):
            Lexer("#include <stdio.h>").tokenize()

    def test_digraph_preprocessor_directive_rejected(self):
        with self.assertRaises(LexerError):
            Lexer("%:include <stdio.h>").tokenize()


    def test_windows_crlf_line_endings(self):
        source = "int x = 10;\r\nreturn x;\r\n"
        tokens = Lexer(source).tokenize()

        return_token = next(
            token for token in tokens
            if token.type == TokenType.RETURN
        )

        self.assertEqual(return_token.line, 2)
        self.assertEqual(tokens[-1].type, TokenType.EOF)


    def test_integer_range_validation(self):
        valid = [
            "0",
            "1",
            "123",
            "2147483647"
        ]

        for value in valid:
            with self.subTest(value=value):
                tokens = Lexer(value).tokenize()
                self.assertEqual(tokens[0].type, TokenType.INTEGER)
                self.assertEqual(tokens[0].lexeme, value)

    def test_invalid_integer_literals(self):
        invalid = [
            "012",
            "0x12",
            "0XFF",
            "0b10",
            "4u",
            "123abc",
            "2147483648"
        ]

        for value in invalid:
            with self.subTest(value=value):
                with self.assertRaises(LexerError):
                    Lexer(value).tokenize()


    def test_vertical_tab_whitespace(self):
        tokens = Lexer("int\v x;").tokenize()

        self.assertEqual(tokens[0].type, TokenType.INT)
        self.assertEqual(tokens[1].type, TokenType.IDENTIFIER)
        self.assertEqual(tokens[2].type, TokenType.SEMICOLON)

    def test_form_feed_whitespace(self):
        tokens = Lexer("int\f x;").tokenize()

        self.assertEqual(tokens[0].type, TokenType.INT)
        self.assertEqual(tokens[1].type, TokenType.IDENTIFIER)
        self.assertEqual(tokens[2].type, TokenType.SEMICOLON)


    def test_ascii_identifiers(self):
        valid = ["hello", "_hello", "value123", "HELLO", "_123"]

        for value in valid:
            with self.subTest(value=value):
                tokens = Lexer(value).tokenize()
                self.assertEqual(tokens[0].type, TokenType.IDENTIFIER)

    def test_non_ascii_identifiers_rejected(self):
        invalid = ["café", "αβ", "变量"]

        for value in invalid:
            with self.subTest(value=value):
                with self.assertRaises(LexerError):
                    Lexer(value).tokenize()


    def test_source_path_tracking(self):
        source_path = "example.cm"

        tokens = Lexer(
            "int x;",
            source_path=source_path
        ).tokenize()

        for token in tokens:
            self.assertEqual(token.source_path, source_path)


    def test_non_ascii_digits_rejected(self):
        valid = ["0", "1", "123", "2147483647"]
        invalid = ["١", "２", "१२"]

        for value in valid:
            with self.subTest(value=value):
                tokens = Lexer(value).tokenize()
                self.assertEqual(tokens[0].lexeme, value)

        for value in invalid:
            with self.subTest(value=value):
                with self.assertRaises(LexerError):
                    Lexer(value).tokenize()


if __name__ == "__main__":
    unittest.main()
