"""Regression coverage for SRS fixes (does not require native LLVM tools)."""
import unittest
from src.lexer import Lexer, LexerError
from src.parser import Parser, ParserError
from src.semantic import SemanticAnalyzer, SemanticError


class TestSRSCompliance(unittest.TestCase):
    def validate(self, source):
        ast = Parser(Lexer(source, source_path="sample.cm").tokenize()).parse()
        SemanticAnalyzer().analyze(ast)
        return ast

    def test_c23_reserved_words(self):
        for name in ("float", "char", "struct", "typedef", "_Bool", "const"):
            with self.subTest(name=name), self.assertRaises(LexerError):
                Lexer(f"int main(void) {{ int {name}=1; return 0; }}").tokenize()

    def test_hash_outside_directive_position_is_lexical(self):
        with self.assertRaises(LexerError) as ctx:
            Lexer("int x; #pragma foo").tokenize()
        self.assertEqual(ctx.exception.diagnostic_category(), "LEXICAL_ERROR")

    def test_preprocessor_after_comment_at_line_start(self):
        with self.assertRaises(LexerError) as ctx:
            Lexer(" /* comment */ #define FOO 1").tokenize()
        self.assertEqual(ctx.exception.diagnostic_category(), "UNSUPPORTED_PREPROCESSING_DIRECTIVE")

    def test_preprocessor_after_multiline_comment_at_file_start(self):
        source = """/* first line
second line
*/ #define FOO 1"""

        with self.assertRaises(LexerError) as ctx:
            Lexer(source).tokenize()

        self.assertEqual(
            ctx.exception.diagnostic_category(),
            "UNSUPPORTED_PREPROCESSING_DIRECTIVE"
        )

    def test_preprocessor_after_multiline_comment_following_code(self):
        source = """int x;
/* comment
*/ #define FOO 1"""

        with self.assertRaises(LexerError) as ctx:
            Lexer(source).tokenize()

        self.assertEqual(
            ctx.exception.diagnostic_category(),
            "UNSUPPORTED_PREPROCESSING_DIRECTIVE"
        )

    def test_local_pointer_reports_unsupported_feature(self):
        source = "int main(void) { int *p; return 0; }"
        with self.assertRaises(ParserError) as ctx:
            Parser(Lexer(source).tokenize()).parse()
        self.assertEqual(ctx.exception.code, "UNSUPPORTED_FEATURE")

    def test_pointer_parameter_reports_unsupported_feature(self):
        source = "int f(int *p);"
        with self.assertRaises(ParserError) as ctx:
            Parser(Lexer(source).tokenize()).parse()
        self.assertEqual(ctx.exception.code, "UNSUPPORTED_FEATURE")

    def test_pointer_return_reports_unsupported_feature(self):
        source = "int *f(void);"
        with self.assertRaises(ParserError) as ctx:
            Parser(Lexer(source).tokenize()).parse()
        self.assertEqual(ctx.exception.code, "UNSUPPORTED_FEATURE")

    def test_non_ascii_identifier_rejected(self):
        with self.assertRaises(LexerError):
            Lexer("int café;").tokenize()

    def test_explicit_final_return_required(self):
        with self.assertRaises(SemanticError) as ctx:
            self.validate("int main(void) { if (1) return 0; else return 1; }")
        self.assertEqual(ctx.exception.code, "RETURN_ERROR")

    def test_valid_function_final_return(self):
        self.validate("int main(void) { if (1) return 0; return 1; }")

    def test_source_span_preserved(self):
        ast = self.validate("int main(void) {return 0;}")
        self.assertEqual(ast.declarations[0].span.source_path, "sample.cm")

    def test_line_splicing_category(self):
        with self.assertRaises(LexerError) as ctx:
            Lexer("int x;\\\nint y;").tokenize()
        self.assertEqual(ctx.exception.diagnostic_category(), "UNSUPPORTED_LINE_SPLICING")


if __name__ == "__main__":
    unittest.main()
