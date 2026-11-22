

from enum import Enum, auto
from dataclasses import dataclass


class TokenType(Enum):

    # Identifiers and Literals
    IDENTIFIER = auto()
    INTEGER = auto()

    # Keywords
    INT = auto()
    VOID = auto()
    IF = auto()
    ELSE = auto()
    WHILE = auto()
    FOR = auto()
    RETURN = auto()
    BREAK = auto()
    CONTINUE = auto()

    # Arithmetic Operators
    PLUS = auto()
    MINUS = auto()
    MULTIPLY = auto()
    DIVIDE = auto()
    MODULO = auto()

    # Comparison Operators
    ASSIGN = auto()
    EQUAL = auto()
    NOT_EQUAL = auto()
    LESS_THAN = auto()
    GREATER_THAN = auto()
    LESS_EQUAL = auto()
    GREATER_EQUAL = auto()

    # Logical Operators
    AND = auto()
    OR = auto()
    NOT = auto()

    # Punctuation
    LEFT_PAREN = auto()
    RIGHT_PAREN = auto()
    LEFT_BRACE = auto()
    RIGHT_BRACE = auto()
    SEMICOLON = auto()
    COMMA = auto()

    # Array Brackets
    LEFT_BRACKET = auto()
    RIGHT_BRACKET = auto()

    # End of File
    EOF = auto()


@dataclass
class Token:
    type: TokenType
    lexeme: str
    line: int
    column: int
    source_path: str | None = None
