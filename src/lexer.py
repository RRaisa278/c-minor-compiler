
from src.tokens import Token, TokenType


class LexerError(Exception):
    """Lexical error with a diagnostic category."""

    def diagnostic_category(self):
        message = str(self)

        if message.startswith("RESOURCE_LIMIT"):
            return "RESOURCE_LIMIT"

        if message.startswith("Unsupported preprocessing directive"):
            return "UNSUPPORTED_PREPROCESSING_DIRECTIVE"

        if message.startswith("Unsupported line splicing"):
            return "UNSUPPORTED_LINE_SPLICING"

        if message.startswith((
            "Unsupported integer literal",
            "Leading-zero integer literal",
            "Malformed integer literal",
            "Integer literal exceeds",
            "Unsupported operator",
            "Unsupported syntax",
        )):
            return "UNSUPPORTED_FEATURE"

        return "LEXICAL_ERROR"


class Lexer:

    C23_RESERVED = frozenset(
        "auto break case char const continue default do double else enum extern"
        " float for goto if inline int long register restrict return short signed"
        " sizeof static struct switch typedef union unsigned void volatile while"
        " _Alignas _Alignof _Atomic _BitInt _Bool _Complex _Decimal32"
        " _Decimal64 _Decimal128 _Generic _Imaginary _Noreturn"
        " _Static_assert _Thread_local alignas alignof bool constexpr false"
        " nullptr static_assert thread_local true typeof typeof_unqual"
    .split())

    KEYWORDS = {
        "int": TokenType.INT,
        "void": TokenType.VOID,
        "if": TokenType.IF,
        "else": TokenType.ELSE,
        "while": TokenType.WHILE,
        "for": TokenType.FOR,
        "return": TokenType.RETURN,
        "break": TokenType.BREAK,
        "continue": TokenType.CONTINUE,
    }

    SINGLE_CHAR_TOKENS = {
        "+": TokenType.PLUS,
        "-": TokenType.MINUS,
        "*": TokenType.MULTIPLY,
        "/": TokenType.DIVIDE,
        "%": TokenType.MODULO,
        "=": TokenType.ASSIGN,
        "<": TokenType.LESS_THAN,
        ">": TokenType.GREATER_THAN,
        "!": TokenType.NOT,
        "(": TokenType.LEFT_PAREN,
        ")": TokenType.RIGHT_PAREN,
        "{": TokenType.LEFT_BRACE,
        "}": TokenType.RIGHT_BRACE,
        ";": TokenType.SEMICOLON,
        ",": TokenType.COMMA,

        # Array Brackets
        "[": TokenType.LEFT_BRACKET,
        "]": TokenType.RIGHT_BRACKET,
    }

    def __init__(self, source, source_path=None):
        if len(source.encode("utf-8")) > 32 * 1024:
            raise LexerError("RESOURCE_LIMIT: Source exceeds 32 KiB")

        for line_number, line in enumerate(source.splitlines(), 1):
            if len(line) > 2048:
                raise LexerError(
                    f"RESOURCE_LIMIT: Line {line_number} exceeds 2048 characters"
                )

        self.source = source
        self.source_path = source_path
        self.current = 0
        self.line = 1
        self.column = 1
        self.directive_position = True

    def is_at_end(self):
        return self.current >= len(self.source)

    def peek(self):
        if self.is_at_end():
            return "\0"
        return self.source[self.current]

    def peek_next(self):
        if self.current + 1 >= len(self.source):
            return "\0"
        return self.source[self.current + 1]

    def advance(self):
        char = self.source[self.current]
        self.current += 1

        if char == "\n":
            self.line += 1
            self.column = 1
            self.directive_position = True
        else:
            self.column += 1
            if char not in " \t\r\v\f":
                self.directive_position = False

        return char

    def match(self, expected):
        if self.is_at_end():
            return False

        if self.peek() != expected:
            return False

        self.advance()
        return True

    def make_token(self, token_type, start, line, column):
        lexeme = self.source[start:self.current]

        return Token(
            token_type,
            lexeme,
            line,
            column,
            self.source_path
        )

    def skip_whitespace_and_comments(self):

        while not self.is_at_end():

            if self.peek() in " \r\t\n\v\f":
                self.advance()

            elif self.peek() == "/" and self.peek_next() == "/":
                while not self.is_at_end() and self.peek() != "\n":
                    self.advance()

            elif self.peek() == "/" and self.peek_next() == "*":
                directive_before_comment = self.directive_position
                comment_line = self.line
                comment_column = self.column
                self.advance()
                self.advance()

                while not self.is_at_end():
                    if self.peek() == "*" and self.peek_next() == "/":
                        self.advance()
                        self.advance()
                        if self.line == comment_line:
                            self.directive_position = directive_before_comment
                        else:
                            # A multiline comment is whitespace.
                            # After its last newline, a directive may
                            # still be the first item on that line.
                            self.directive_position = True
                        break
                    self.advance()
                else:
                    raise LexerError(
                        f"Unterminated comment at line {comment_line}, "
                        f"column {comment_column}"
                    )

            else:
                break

    def identifier(self, start, line, column):

        while (
            not self.is_at_end()
            and self.peek().isascii()
            and (
                self.peek().isalnum()
                or self.peek() == "_"
            )
        ):
            self.advance()

        text = self.source[start:self.current]

        if text in self.C23_RESERVED and text not in self.KEYWORDS:
            raise LexerError(
                f"Unsupported syntax (reserved C23 word '{text}') "
                f"at line {line}, column {column}"
            )

        token_type = self.KEYWORDS.get(
            text,
            TokenType.IDENTIFIER
        )

        return self.make_token(
            token_type, start, line, column
        )

    def number(self, start, line, column):

        # Reject hexadecimal and binary integer literals.
        if (
            self.source[start] == "0"
            and self.peek() in ("x", "X", "b", "B")
        ):
            self.advance()

            while (
                not self.is_at_end()
                and self.peek().isascii()
                and (
                    self.peek().isalnum()
                    or self.peek() == "_"
                )
            ):
                self.advance()

            raise LexerError(
                f"Unsupported integer literal "
                f"at line {line}, column {column}"
            )

        # Consume decimal digits.
        while (
            not self.is_at_end()
            and self.peek() in "0123456789"
        ):
            self.advance()

        text = self.source[start:self.current]

        if self.peek() == ".":
            raise LexerError(
                f"Unsupported integer literal (floating-point literal) "
                f"at line {line}, column {column}"
            )

        # Reject leading-zero decimal integers.
        if len(text) > 1 and text.startswith("0"):
            raise LexerError(
                f"Leading-zero integer literals are not supported "
                f"at line {line}, column {column}"
            )

        # Reject suffixes and malformed numeric identifiers.
        if (
            not self.is_at_end()
            and self.peek().isascii()
            and (
                self.peek().isalnum()
                or self.peek() == "_"
            )
        ):
            while (
                not self.is_at_end()
                and self.peek().isascii()
                and (
                    self.peek().isalnum()
                    or self.peek() == "_"
                )
            ):
                self.advance()

            raise LexerError(
                f"Malformed integer literal "
                f"at line {line}, column {column}"
            )

        # Enforce signed 32-bit positive integer range.
        if int(text) > 2147483647:
            raise LexerError(
                f"Integer literal exceeds maximum value 2147483647 "
                f"at line {line}, column {column}"
            )

        return self.make_token(
            TokenType.INTEGER, start, line, column
        )

    def next_token(self):

        self.skip_whitespace_and_comments()

        start = self.current
        start_line = self.line
        start_column = self.column

        if self.is_at_end():
            return Token(
                TokenType.EOF,
                "",
                self.line,
                self.column,
                self.source_path
            )

        # Directives only at the first non-whitespace/comment item of a line.
        if self.peek() == "#" or (
            self.peek() == "%" and self.peek_next() == ":"
        ):
            if self.directive_position:
                raise LexerError(
                    f"Unsupported preprocessing directive "
                    f"at line {start_line}, column {start_column}"
                )
            raise LexerError(
                f"Unexpected character '{self.peek()}' "
                f"at line {start_line}, column {start_column}"
            )

        # Unsupported backslash-newline splicing.
        if self.peek() == chr(92) and self.peek_next() in (
            chr(10), chr(13)
        ):
            raise LexerError(
                f"Unsupported line splicing "
                f"at line {start_line}, column {start_column}"
            )

        # Unsupported multi-character operators.
        if self.source[self.current:self.current + 2] in (
            "<<", ">>", "&=", "|=", "^=", "->"
        ):
            operator = self.source[self.current:self.current + 2]
            raise LexerError(
                f"Unsupported operator '{operator}' "
                f"at line {start_line}, column {start_column}"
            )

        # Unsupported punctuation.
        # Array brackets are now supported by the lexer.
        if self.peek() in "?:~^":
            raise LexerError(
                f"Unsupported syntax '{self.peek()}' "
                f"at line {start_line}, column {start_column}"
            )

        char = self.advance()

        # Reject unsupported increment, decrement,
        # and compound assignment operators.
        next_char = self.peek()

        if (
            (char in "+-" and next_char == char)
            or (char in "+-*/%" and next_char == "=")
        ):
            operator = char + self.advance()

            raise LexerError(
                f"Unsupported operator '{operator}' "
                f"at line {start_line}, column {start_column}"
            )

        if char.isascii() and (
            char.isalpha() or char == "_"
        ):
            return self.identifier(
                start, start_line, start_column
            )

        if char in "0123456789":
            return self.number(
                start, start_line, start_column
            )

        # Two-character operators
        if char == "=" and self.match("="):
            return self.make_token(
                TokenType.EQUAL, start, start_line, start_column
            )

        if char == "!" and self.match("="):
            return self.make_token(
                TokenType.NOT_EQUAL, start, start_line, start_column
            )

        if char == "<" and self.match("="):
            return self.make_token(
                TokenType.LESS_EQUAL, start, start_line, start_column
            )

        if char == ">" and self.match("="):
            return self.make_token(
                TokenType.GREATER_EQUAL, start, start_line, start_column
            )

        if char == "&" and self.match("&"):
            return self.make_token(
                TokenType.AND, start, start_line, start_column
            )

        if char == "|" and self.match("|"):
            return self.make_token(
                TokenType.OR, start, start_line, start_column
            )

        # Single-character tokens
        if char in self.SINGLE_CHAR_TOKENS:
            return self.make_token(
                self.SINGLE_CHAR_TOKENS[char],
                start,
                start_line,
                start_column
            )

        raise LexerError(
            f"Unexpected character '{char}' "
            f"at line {start_line}, column {start_column}"
        )

    def tokenize(self):

        tokens = []

        while True:
            token = self.next_token()
            tokens.append(token)

            if token.type == TokenType.EOF:
                break

            if len(tokens) > 4000:
                raise LexerError(
                    "RESOURCE_LIMIT: Source exceeds 4000 tokens"
                )

        return tokens

