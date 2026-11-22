
from dataclasses import dataclass
from typing import Optional


# ==============================
# Source Location
# ==============================

@dataclass
class SourceSpan:
    source_path: Optional[str]
    start_line: int
    start_column: int
    end_line: int
    end_column: int


# ==============================
# Base AST Node
# ==============================

class ASTNode:
    pass


# ==============================
# Program Structure
# ==============================

@dataclass
class Program(ASTNode):
    declarations: list
    span: Optional[SourceSpan] = None


@dataclass
class FunctionPrototype(ASTNode):
    return_type: str
    name: str
    parameters: list
    span: Optional[SourceSpan] = None


@dataclass
class FunctionDeclaration(ASTNode):
    return_type: str
    name: str
    parameters: list
    body: ASTNode
    span: Optional[SourceSpan] = None


@dataclass
class Parameter(ASTNode):
    param_type: str
    name: Optional[str] = None
    span: Optional[SourceSpan] = None


@dataclass
class VariableDeclaration(ASTNode):
    var_type: str
    name: str
    initializer: Optional[ASTNode] = None
    span: Optional[SourceSpan] = None


# ==============================
# Array Declaration - NEW
# ==============================

@dataclass
class ArrayDeclaration(ASTNode):
    var_type: str
    name: str
    size: int
    span: Optional[SourceSpan] = None


# ==============================
# Statements
# ==============================

@dataclass
class BlockStatement(ASTNode):
    statements: list
    span: Optional[SourceSpan] = None


@dataclass
class ExpressionStatement(ASTNode):
    expression: Optional[ASTNode] = None
    span: Optional[SourceSpan] = None


@dataclass
class IfStatement(ASTNode):
    condition: ASTNode
    then_branch: ASTNode
    else_branch: Optional[ASTNode] = None
    span: Optional[SourceSpan] = None


@dataclass
class WhileStatement(ASTNode):
    condition: ASTNode
    body: ASTNode
    span: Optional[SourceSpan] = None


@dataclass
class ForStatement(ASTNode):
    initializer: Optional[ASTNode]
    condition: Optional[ASTNode]
    increment: Optional[ASTNode]
    body: ASTNode
    span: Optional[SourceSpan] = None


@dataclass
class ReturnStatement(ASTNode):
    value: Optional[ASTNode] = None
    span: Optional[SourceSpan] = None


@dataclass
class BreakStatement(ASTNode):
    span: Optional[SourceSpan] = None


@dataclass
class ContinueStatement(ASTNode):
    span: Optional[SourceSpan] = None


# ==============================
# Expressions
# ==============================

@dataclass
class AssignmentExpression(ASTNode):
    target: ASTNode
    value: ASTNode
    span: Optional[SourceSpan] = None


@dataclass
class BinaryExpression(ASTNode):
    left: ASTNode
    operator: str
    right: ASTNode
    span: Optional[SourceSpan] = None


@dataclass
class UnaryExpression(ASTNode):
    operator: str
    operand: ASTNode
    span: Optional[SourceSpan] = None


@dataclass
class CallExpression(ASTNode):
    callee: ASTNode
    arguments: list
    span: Optional[SourceSpan] = None


@dataclass
class IntegerLiteral(ASTNode):
    value: int
    span: Optional[SourceSpan] = None


@dataclass
class Identifier(ASTNode):
    name: str
    span: Optional[SourceSpan] = None


@dataclass
class ParenthesizedExpression(ASTNode):
    expression: ASTNode
    span: Optional[SourceSpan] = None


# ==============================
# Array Access - NEW
# ==============================

@dataclass
class ArrayAccessExpression(ASTNode):
    array: ASTNode
    index: ASTNode
    span: Optional[SourceSpan] = None
