
from src.tokens import TokenType

from src.ast_nodes import (
    Program,
    FunctionPrototype,
    FunctionDeclaration,
    Parameter,
    VariableDeclaration,
    ArrayDeclaration,
    ArrayAccessExpression,
    BlockStatement,
    ExpressionStatement,
    IfStatement,
    WhileStatement,
    ForStatement,
    ReturnStatement,
    BreakStatement,
    ContinueStatement,
    AssignmentExpression,
    BinaryExpression,
    UnaryExpression,
    CallExpression,
    IntegerLiteral,
    Identifier,
    ParenthesizedExpression,
    SourceSpan,
)


class ParserError(Exception):
    """Raised when a parsing or unsupported-feature error occurs."""

    def __init__(self, message, code="SYNTAX_ERROR"):
        super().__init__(message)
        self.code = code


class Parser:

    def __init__(self, tokens):
        self.tokens = tokens
        self.current = 0

        if not tokens or tokens[-1].type != TokenType.EOF:
            raise ValueError("Token list must end with EOF.")

    def peek(self):
        return self.tokens[min(self.current, len(self.tokens) - 1)]

    def previous(self):
        return self.tokens[self.current - 1]

    def is_at_end(self):
        return self.peek().type == TokenType.EOF

    def advance(self):
        if not self.is_at_end():
            self.current += 1
        return self.previous()

    def check(self, token_type):
        return self.peek().type == token_type

    def match(self, *types):
        for token_type in types:
            if self.check(token_type):
                self.advance()
                return True
        return False

    def consume(self, token_type, message):
        if self.check(token_type):
            return self.advance()

        raise self.error(self.peek(), message)

    def unsupported_feature(self, token, message):
        return ParserError(
            f"{message} at line {token.line}, "
            f"column {token.column}. Found {token.lexeme!r}.",
            code="UNSUPPORTED_FEATURE"
        )

    def error(self, token, message):
        if token.type == TokenType.EOF:
            found = "end of file"
        else:
            found = repr(token.lexeme)

        return ParserError(
            f"{message} at line {token.line}, "
            f"column {token.column}. Found {found}."
        )

    def make_span(self, start, end):
        return SourceSpan(
            source_path=start.source_path,
            start_line=start.line,
            start_column=start.column,
            end_line=end.line,
            end_column=end.column + len(end.lexeme)
        )

    def parse(self):
        block_depth = 0
        expression_depth = 0

        for token in self.tokens:
            if token.type == TokenType.LEFT_BRACE:
                block_depth += 1

                if block_depth > 16:
                    raise ParserError(
                        f"Block nesting exceeds 16 at line "
                        f"{token.line}, column {token.column}."
                    )

            elif token.type == TokenType.RIGHT_BRACE:
                block_depth = max(0, block_depth - 1)

            if block_depth > 0:
                if token.type == TokenType.LEFT_PAREN:
                    expression_depth += 1

                    if expression_depth > 16:
                        raise ParserError(
                            f"Expression nesting exceeds 16 at line "
                            f"{token.line}, column {token.column}."
                        )

                elif token.type == TokenType.RIGHT_PAREN:
                    expression_depth = max(0, expression_depth - 1)

        return self.parse_program()

    def parse_program(self):
        declarations = []
        start = self.peek()

        while not self.is_at_end():
            declarations.append(self.parse_external())

        span = (
            self.make_span(start, self.previous())
            if declarations else None
        )

        return Program(declarations, span)

    def parse_external(self):
        start = self.peek()

        if self.match(TokenType.INT):
            return_type = "int"

        elif self.match(TokenType.VOID):
            return_type = "void"

        else:
            raise self.error(
                self.peek(),
                "Expected function return type"
            )

        if self.check(TokenType.MULTIPLY):
            raise self.unsupported_feature(
                self.peek(),
                "Pointer return types are unsupported"
            )

        name_token = self.consume(
            TokenType.IDENTIFIER,
            "Expected function name"
        )

        self.consume(
            TokenType.LEFT_PAREN,
            "Expected '(' after function name"
        )

        parameters = self.parse_parameters()

        self.consume(
            TokenType.RIGHT_PAREN,
            "Expected ')' after parameters"
        )

        if self.match(TokenType.SEMICOLON):
            return FunctionPrototype(
                return_type,
                name_token.lexeme,
                parameters,
                self.make_span(start, self.previous())
            )

        if self.check(TokenType.LEFT_BRACE):
            for parameter in parameters:
                if parameter.name is None:
                    raise self.error(
                        name_token,
                        "Function definition parameters must have names"
                    )

            body = self.parse_block()

            return FunctionDeclaration(
                return_type,
                name_token.lexeme,
                parameters,
                body,
                self.make_span(start, self.previous())
            )

        raise self.error(
            self.peek(),
            "Expected ';' or function body"
        )

    def parse_parameters(self):
        if self.match(TokenType.VOID):
            return []

        if not self.check(TokenType.INT):
            raise self.error(
                self.peek(),
                "Expected 'void' or an 'int' parameter"
            )

        parameters = [self.parse_parameter()]

        while self.match(TokenType.COMMA):
            parameters.append(self.parse_parameter())

        return parameters

    def parse_parameter(self):
        start = self.consume(
            TokenType.INT,
            "Expected parameter type 'int'"
        )

        if self.check(TokenType.MULTIPLY):
            raise self.unsupported_feature(
                self.peek(),
                "Pointer parameters are unsupported"
            )

        name = None

        if self.match(TokenType.IDENTIFIER):
            name = self.previous().lexeme
            end = self.previous()
        else:
            end = start

        return Parameter(
            param_type="int",
            name=name,
            span=self.make_span(start, end)
        )

    def parse_local_declaration(self):
        start = self.consume(
            TokenType.INT,
            "Expected variable type 'int'"
        )

        if self.check(TokenType.MULTIPLY):
            raise self.unsupported_feature(
                self.peek(),
                "Pointer declarations are unsupported"
            )

        name = self.consume(
            TokenType.IDENTIFIER,
            "Expected variable name"
        )

        # NEW: Local array declaration
        if self.match(TokenType.LEFT_BRACKET):
            size_token = self.consume(
                TokenType.INTEGER,
                "Expected integer array size"
            )

            self.consume(
                TokenType.RIGHT_BRACKET,
                "Expected ']' after array size"
            )

            self.consume(
                TokenType.SEMICOLON,
                "Expected ';' after array declaration"
            )

            return ArrayDeclaration(
                "int",
                name.lexeme,
                int(size_token.lexeme),
                self.make_span(start, self.previous())
            )

        initializer = None

        if self.match(TokenType.ASSIGN):
            initializer = self.parse_assignment()

        self.consume(
            TokenType.SEMICOLON,
            "Expected ';' after variable declaration"
        )

        return VariableDeclaration(
            "int",
            name.lexeme,
            initializer,
            self.make_span(start, self.previous())
        )

    def parse_block(self):
        start = self.consume(
            TokenType.LEFT_BRACE,
            "Expected '{'"
        )

        statements = []

        while (
            not self.check(TokenType.RIGHT_BRACE)
            and not self.is_at_end()
        ):
            if self.check(TokenType.INT):
                statements.append(
                    self.parse_local_declaration()
                )
            else:
                statements.append(
                    self.parse_statement()
                )

        self.consume(
            TokenType.RIGHT_BRACE,
            "Expected '}' after block"
        )

        return BlockStatement(
            statements,
            self.make_span(start, self.previous())
        )

    def parse_statement(self):
        if self.check(TokenType.LEFT_BRACE):
            return self.parse_block()

        if self.check(TokenType.IF):
            return self.parse_if()

        if self.check(TokenType.WHILE):
            return self.parse_while()

        if self.check(TokenType.FOR):
            return self.parse_for()

        if self.match(TokenType.BREAK):
            start = self.previous()

            self.consume(
                TokenType.SEMICOLON,
                "Expected ';' after break"
            )

            return BreakStatement(
                self.make_span(start, self.previous())
            )

        if self.match(TokenType.CONTINUE):
            start = self.previous()

            self.consume(
                TokenType.SEMICOLON,
                "Expected ';' after continue"
            )

            return ContinueStatement(
                self.make_span(start, self.previous())
            )

        if self.match(TokenType.RETURN):
            start = self.previous()
            value = None

            if not self.check(TokenType.SEMICOLON):
                value = self.parse_assignment()

            self.consume(
                TokenType.SEMICOLON,
                "Expected ';' after return statement"
            )

            return ReturnStatement(
                value,
                self.make_span(start, self.previous())
            )

        return self.parse_expression_statement()

    def parse_expression_statement(self):
        start = self.peek()
        expression = None

        if not self.check(TokenType.SEMICOLON):
            expression = self.parse_assignment()

        self.consume(
            TokenType.SEMICOLON,
            "Expected ';' after expression"
        )

        return ExpressionStatement(
            expression,
            self.make_span(start, self.previous())
        )

    def parse_if(self):
        start = self.consume(
            TokenType.IF,
            "Expected 'if'"
        )

        self.consume(
            TokenType.LEFT_PAREN,
            "Expected '(' after if"
        )

        condition = self.parse_assignment()

        self.consume(
            TokenType.RIGHT_PAREN,
            "Expected ')' after if condition"
        )

        then_branch = self.parse_statement()
        else_branch = None

        if self.match(TokenType.ELSE):
            else_branch = self.parse_statement()

        return IfStatement(
            condition,
            then_branch,
            else_branch,
            self.make_span(start, self.previous())
        )

    def parse_while(self):
        start = self.consume(
            TokenType.WHILE,
            "Expected 'while'"
        )

        self.consume(
            TokenType.LEFT_PAREN,
            "Expected '(' after while"
        )

        condition = self.parse_assignment()

        self.consume(
            TokenType.RIGHT_PAREN,
            "Expected ')' after while condition"
        )

        body = self.parse_statement()

        return WhileStatement(
            condition,
            body,
            self.make_span(start, self.previous())
        )

    def parse_for(self):
        start = self.consume(
            TokenType.FOR,
            "Expected 'for'"
        )

        self.consume(
            TokenType.LEFT_PAREN,
            "Expected '(' after for"
        )

        if self.check(TokenType.INT):
            initializer = self.parse_local_declaration()

        elif self.match(TokenType.SEMICOLON):
            initializer = None

        else:
            init_start = self.peek()
            init_expression = self.parse_assignment()

            self.consume(
                TokenType.SEMICOLON,
                "Expected ';' after for initializer"
            )

            initializer = ExpressionStatement(
                init_expression,
                self.make_span(init_start, self.previous())
            )

        condition = None

        if not self.check(TokenType.SEMICOLON):
            condition = self.parse_assignment()

        self.consume(
            TokenType.SEMICOLON,
            "Expected ';' after for condition"
        )

        increment = None

        if not self.check(TokenType.RIGHT_PAREN):
            increment = self.parse_assignment()

        self.consume(
            TokenType.RIGHT_PAREN,
            "Expected ')' after for clauses"
        )

        body = self.parse_statement()

        return ForStatement(
            initializer,
            condition,
            increment,
            body,
            self.make_span(start, self.previous())
        )

    def parse_assignment(self):
        start = self.peek()
        expression = self.parse_logical_or()

        if self.match(TokenType.ASSIGN):
            value = self.parse_assignment()

            return AssignmentExpression(
                expression,
                value,
                self.make_span(start, self.previous())
            )

        return expression

    def parse_binary(self, operand_parser, operators):
        start = self.peek()
        expression = operand_parser()

        while self.peek().type in operators:
            operator = self.advance()
            right = operand_parser()

            expression = BinaryExpression(
                expression,
                operator.lexeme,
                right,
                self.make_span(start, self.previous())
            )

        return expression

    def parse_logical_or(self):
        return self.parse_binary(
            self.parse_logical_and,
            {TokenType.OR}
        )

    def parse_logical_and(self):
        return self.parse_binary(
            self.parse_equality,
            {TokenType.AND}
        )

    def parse_equality(self):
        return self.parse_binary(
            self.parse_relational,
            {
                TokenType.EQUAL,
                TokenType.NOT_EQUAL
            }
        )

    def parse_relational(self):
        return self.parse_binary(
            self.parse_additive,
            {
                TokenType.LESS_THAN,
                TokenType.LESS_EQUAL,
                TokenType.GREATER_THAN,
                TokenType.GREATER_EQUAL
            }
        )

    def parse_additive(self):
        return self.parse_binary(
            self.parse_multiplicative,
            {
                TokenType.PLUS,
                TokenType.MINUS
            }
        )

    def parse_multiplicative(self):
        return self.parse_binary(
            self.parse_unary,
            {
                TokenType.MULTIPLY,
                TokenType.DIVIDE,
                TokenType.MODULO
            }
        )

    def parse_unary(self):
        if self.match(
            TokenType.PLUS,
            TokenType.MINUS,
            TokenType.NOT
        ):
            operator = self.previous()
            operand = self.parse_unary()

            return UnaryExpression(
                operator.lexeme,
                operand,
                self.make_span(operator, self.previous())
            )

        return self.parse_primary()

    def parse_primary(self):
        if self.match(TokenType.INTEGER):
            token = self.previous()

            return IntegerLiteral(
                int(token.lexeme),
                self.make_span(token, token)
            )

        if self.match(TokenType.IDENTIFIER):
            token = self.previous()

            identifier = Identifier(
                token.lexeme,
                self.make_span(token, token)
            )

            if self.match(TokenType.LEFT_PAREN):
                arguments = []

                if not self.check(TokenType.RIGHT_PAREN):
                    arguments.append(
                        self.parse_assignment()
                    )

                    while self.match(TokenType.COMMA):
                        arguments.append(
                            self.parse_assignment()
                        )

                end = self.consume(
                    TokenType.RIGHT_PAREN,
                    "Expected ')' after function arguments"
                )

                return CallExpression(
                    identifier,
                    arguments,
                    self.make_span(token, end)
                )

            # NEW: Array indexing
            if self.match(TokenType.LEFT_BRACKET):
                index = self.parse_assignment()

                end = self.consume(
                    TokenType.RIGHT_BRACKET,
                    "Expected ']' after array index"
                )

                return ArrayAccessExpression(
                    identifier,
                    index,
                    self.make_span(token, end)
                )

            return identifier

        if self.match(TokenType.LEFT_PAREN):
            start = self.previous()
            expression = self.parse_assignment()

            end = self.consume(
                TokenType.RIGHT_PAREN,
                "Expected ')' after expression"
            )

            return ParenthesizedExpression(
                expression,
                self.make_span(start, end)
            )

        raise self.error(
            self.peek(),
            "Expected expression"
        )
