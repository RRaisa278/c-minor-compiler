

from src.ast_nodes import (
    Program,
    FunctionPrototype,
    FunctionDeclaration,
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
)

from src.symbol_table import SymbolTable, SymbolTableError


class SemanticError(Exception):

    def __init__(self, code, message, span=None):
        self.code = code
        self.message = message
        self.span = span
        super().__init__(self.__str__())

    def __str__(self):
        if self.span:
            return (
                f"{self.code}: {self.message} "
                f"at line {self.span.start_line}, "
                f"column {self.span.start_column}"
            )
        return f"{self.code}: {self.message}"


class SemanticAnalyzer:

    def __init__(self):
        self.symbol_table = SymbolTable()
        self.current_function = None
        self.loop_depth = 0
        self.called_functions = set()

    def analyze(self, program):
        if not isinstance(program, Program):
            raise TypeError("Expected Program AST node")

        definitions = {
            declaration.name
            for declaration in program.declarations
            if isinstance(declaration, FunctionDeclaration)
        }

        if len(definitions) > 32:
            raise SemanticError(
                "RESOURCE_LIMIT",
                "More than 32 user-defined functions",
                None
            )

        def inspect_blocks(node):
            if isinstance(node, BlockStatement):
                local_count = sum(
                    isinstance(
                        statement,
                        (VariableDeclaration, ArrayDeclaration)
                    )
                    for statement in node.statements
                )

                if local_count > 64:
                    raise SemanticError(
                        "RESOURCE_LIMIT",
                        "More than 64 local declarations in one block",
                        node.span
                    )

            if isinstance(node, (list, tuple)):
                for item in node:
                    inspect_blocks(item)

            elif hasattr(node, "__dataclass_fields__"):
                for field_name in node.__dataclass_fields__:
                    if field_name == "span":
                        continue
                    inspect_blocks(getattr(node, field_name))

        inspect_blocks(program)

        for declaration in program.declarations:
            if isinstance(declaration, FunctionPrototype):
                self.register_function(
                    declaration,
                    is_definition=False
                )

            elif isinstance(declaration, FunctionDeclaration):
                self.register_function(
                    declaration,
                    is_definition=True
                )
                self.analyze_function(declaration)

            else:
                raise SemanticError(
                    "NAME_ERROR",
                    "Unsupported external declaration",
                    getattr(declaration, "span", None)
                )

        self.validate_main()
        self.validate_called_functions(program)

        return self.symbol_table

    def register_function(self, declaration, is_definition):
        parameters = declaration.parameters

        if len(parameters) > 6:
            raise SemanticError(
                "CALL_ERROR",
                "A function cannot have more than 6 parameters",
                declaration.span
            )

        if declaration.name == "main":
            if (
                declaration.return_type != "int"
                or len(parameters) != 0
            ):
                raise SemanticError(
                    "RETURN_ERROR",
                    "main must have exactly the signature int main(void)",
                    declaration.span
                )

        try:
            return self.symbol_table.declare_function(
                name=declaration.name,
                return_type=declaration.return_type,
                parameters=parameters,
                span=declaration.span,
                is_definition=is_definition
            )

        except SymbolTableError as error:
            raise SemanticError(
                "NAME_ERROR",
                str(error),
                declaration.span
            ) from error

    def analyze_function(self, declaration):
        function = self.symbol_table.lookup_function(
            declaration.name
        )

        previous_function = self.current_function
        self.current_function = function
        self.loop_depth = 0

        self.symbol_table.push_scope(
            "function",
            declaration.name
        )

        try:
            for parameter in declaration.parameters:
                if parameter.name is None:
                    raise SemanticError(
                        "NAME_ERROR",
                        "Function definition parameter must have a name",
                        parameter.span
                    )

                self.define_variable(
                    name=parameter.name,
                    kind="parameter",
                    data_type=parameter.param_type,
                    span=parameter.span
                )

            self.analyze_block(
                declaration.body,
                create_scope=False
            )

            if declaration.return_type == "int":
                if not self.statement_always_returns(
                    declaration.body
                ):
                    raise SemanticError(
                        "RETURN_ERROR",
                        "An int function must return a value on all paths",
                        declaration.body.span
                    )

        finally:
            self.symbol_table.pop_scope()
            self.current_function = previous_function
            self.loop_depth = 0

    def statement_always_returns(self, statement):
        if isinstance(statement, ReturnStatement):
            return statement.value is not None

        if isinstance(statement, BlockStatement):
            for child in statement.statements:
                if self.statement_always_returns(child):
                    return True
            return False

        if isinstance(statement, IfStatement):
            if statement.else_branch is None:
                return False

            then_returns = self.statement_always_returns(
                statement.then_branch
            )

            else_returns = self.statement_always_returns(
                statement.else_branch
            )

            return then_returns and else_returns

        return False

    def define_variable(
        self,
        name,
        kind="local",
        data_type="int",
        span=None,
        array_size=None
    ):
        try:
            return self.symbol_table.define_variable(
                name=name,
                kind=kind,
                data_type=data_type,
                span=span,
                array_size=array_size
            )

        except SymbolTableError as error:
            raise SemanticError(
                "NAME_ERROR",
                str(error),
                span
            ) from error

    def analyze_variable_declaration(self, declaration):
        self.define_variable(
            name=declaration.name,
            kind="local",
            data_type=declaration.var_type,
            span=declaration.span
        )

        if declaration.initializer is not None:
            self.analyze_expression(
                declaration.initializer
            )

            self.require_int(
                declaration.initializer,
                "Variable initializer"
            )

    # Array Declaration Support

    def analyze_array_declaration(self, declaration):
        if (
            not isinstance(declaration.size, int)
            or declaration.size <= 0
        ):
            raise SemanticError(
                "ARRAY_ERROR",
                f"Array '{declaration.name}' must have a positive size",
                declaration.span
            )

        symbol = self.define_variable(
            name=declaration.name,
            kind="array",
            data_type=declaration.var_type,
            span=declaration.span,
            array_size=declaration.size
        )

        declaration.resolved_symbol = symbol

    # Compile-time Array Index Checking

    @staticmethod
    def constant_array_index(expression):
        if isinstance(expression, IntegerLiteral):
            return expression.value

        if isinstance(expression, ParenthesizedExpression):
            return SemanticAnalyzer.constant_array_index(
                expression.expression
            )

        if (
            isinstance(expression, UnaryExpression)
            and expression.operator in ("+", "-")
        ):
            value = SemanticAnalyzer.constant_array_index(
                expression.operand
            )

            if value is not None:
                if expression.operator == "+":
                    return value
                return -value

        return None

    def analyze_block(self, block, create_scope=True):
        if create_scope:
            span = block.span

            scope_name = (
                f"block@{span.start_line}:{span.start_column}"
                if span else "block"
            )

            self.symbol_table.push_scope(
                "block",
                scope_name
            )

        try:
            for statement in block.statements:
                if isinstance(statement, VariableDeclaration):
                    self.analyze_variable_declaration(statement)

                elif isinstance(statement, ArrayDeclaration):
                    self.analyze_array_declaration(statement)

                else:
                    self.analyze_statement(statement)

        finally:
            if create_scope:
                self.symbol_table.pop_scope()

    def analyze_statement(self, statement):
        if isinstance(statement, ArrayDeclaration):
            self.analyze_array_declaration(statement)
            return

        if isinstance(statement, BlockStatement):
            self.analyze_block(statement)
            return

        if isinstance(statement, ExpressionStatement):
            if statement.expression is not None:
                self.analyze_expression(
                    statement.expression
                )
            return

        if isinstance(statement, IfStatement):
            self.analyze_expression(
                statement.condition
            )

            self.require_int(
                statement.condition,
                "If condition"
            )

            self.analyze_statement(
                statement.then_branch
            )

            if statement.else_branch is not None:
                self.analyze_statement(
                    statement.else_branch
                )
            return

        if isinstance(statement, WhileStatement):
            self.analyze_expression(
                statement.condition
            )

            self.require_int(
                statement.condition,
                "While condition"
            )

            self.loop_depth += 1

            try:
                self.analyze_statement(
                    statement.body
                )
            finally:
                self.loop_depth -= 1
            return

        if isinstance(statement, ForStatement):
            self.analyze_for(statement)
            return

        if isinstance(statement, ReturnStatement):
            self.analyze_return(statement)
            return

        if isinstance(statement, BreakStatement):
            if self.loop_depth == 0:
                raise SemanticError(
                    "CONTROL_FLOW_ERROR",
                    "break used outside a loop",
                    statement.span
                )
            return

        if isinstance(statement, ContinueStatement):
            if self.loop_depth == 0:
                raise SemanticError(
                    "CONTROL_FLOW_ERROR",
                    "continue used outside a loop",
                    statement.span
                )
            return

        raise SemanticError(
            "TYPE_ERROR",
            f"Unsupported statement: {type(statement).__name__}",
            getattr(statement, "span", None)
        )

    def analyze_for(self, statement):
        span = statement.span

        scope_name = (
            f"for@{span.start_line}:{span.start_column}"
            if span else "for"
        )

        self.symbol_table.push_scope(
            "for",
            scope_name
        )

        try:
            if isinstance(
                statement.initializer,
                VariableDeclaration
            ):
                self.analyze_variable_declaration(
                    statement.initializer
                )

            elif statement.initializer is not None:
                self.analyze_statement(
                    statement.initializer
                )

            if statement.condition is not None:
                self.analyze_expression(
                    statement.condition
                )

                self.require_int(
                    statement.condition,
                    "For condition"
                )

            if statement.increment is not None:
                self.analyze_expression(
                    statement.increment
                )

            self.loop_depth += 1

            try:
                self.analyze_statement(
                    statement.body
                )
            finally:
                self.loop_depth -= 1

        finally:
            self.symbol_table.pop_scope()

    def analyze_return(self, statement):
        if self.current_function is None:
            raise SemanticError(
                "RETURN_ERROR",
                "Return statement outside a function",
                statement.span
            )

        return_type = self.current_function.data_type

        if return_type == "int":
            if statement.value is None:
                raise SemanticError(
                    "RETURN_ERROR",
                    "int function must return an int expression",
                    statement.span
                )

            self.analyze_expression(
                statement.value
            )

            self.require_int(
                statement.value,
                "Return expression"
            )

        elif return_type == "void":
            if statement.value is not None:
                self.analyze_expression(
                    statement.value
                )

                raise SemanticError(
                    "RETURN_ERROR",
                    "void function cannot return a value",
                    statement.span
                )

    def analyze_expression(self, expression):

        # Integer Literal

        if isinstance(expression, IntegerLiteral):
            expression.inferred_type = "int"
            expression.is_lvalue = False
            return "int"

        # Identifier

        if isinstance(expression, Identifier):
            symbol = self.symbol_table.lookup_variable(
                expression.name
            )

            if symbol is None:
                function = self.symbol_table.lookup_function(
                    expression.name
                )

                if function is not None:
                    raise SemanticError(
                        "TYPE_ERROR",
                        f"Function '{expression.name}' cannot "
                        "be used as a variable",
                        expression.span
                    )

                raise SemanticError(
                    "NAME_ERROR",
                    f"Undeclared variable '{expression.name}'",
                    expression.span
                )

            self.symbol_table.add_reference(
                symbol,
                expression.span
            )

            expression.resolved_symbol = symbol

            # An entire array is not a scalar integer.

            if symbol.kind == "array":
                expression.inferred_type = "int[]"
                expression.is_lvalue = False
                return "int[]"

            expression.inferred_type = symbol.data_type
            expression.is_lvalue = True

            return symbol.data_type

        # Array Access Expression

        if isinstance(expression, ArrayAccessExpression):
            if not isinstance(expression.array, Identifier):
                raise SemanticError(
                    "TYPE_ERROR",
                    "Array indexing requires an array identifier",
                    expression.span
                )

            name = expression.array.name

            symbol = self.symbol_table.lookup_variable(name)

            if symbol is None:
                raise SemanticError(
                    "NAME_ERROR",
                    f"Undeclared array '{name}'",
                    expression.span
                )

            if symbol.kind != "array":
                raise SemanticError(
                    "TYPE_ERROR",
                    f"'{name}' is not an array",
                    expression.span
                )

            # Analyze the index expression.

            self.analyze_expression(expression.index)

            self.require_int(
                expression.index,
                "Array index"
            )

            # Static bounds checking for constant indexes.

            constant_index = self.constant_array_index(
                expression.index
            )

            if constant_index is not None:
                if not (
                    0 <= constant_index < symbol.array_size
                ):
                    raise SemanticError(
                        "ARRAY_ERROR",
                        f"Array index {constant_index} is out of "
                        f"bounds for '{name}' "
                        f"(size {symbol.array_size})",
                        expression.span
                    )

            self.symbol_table.add_reference(
                symbol,
                expression.span
            )

            expression.array.resolved_symbol = symbol
            expression.array.inferred_type = "int[]"
            expression.array.is_lvalue = False

            expression.resolved_symbol = symbol
            expression.inferred_type = symbol.data_type
            expression.is_lvalue = True

            return symbol.data_type

        # Parenthesized Expression

        if isinstance(expression, ParenthesizedExpression):
            result_type = self.analyze_expression(
                expression.expression
            )

            expression.inferred_type = result_type
            expression.is_lvalue = (
                expression.expression.is_lvalue
            )

            if hasattr(
                expression.expression,
                "resolved_symbol"
            ):
                expression.resolved_symbol = (
                    expression.expression.resolved_symbol
                )

            return result_type

        # Unary Expression

        if isinstance(expression, UnaryExpression):
            self.analyze_expression(
                expression.operand
            )

            self.require_int(
                expression.operand,
                "Unary operator"
            )

            expression.inferred_type = "int"
            expression.is_lvalue = False

            return "int"

        # Binary Expression

        if isinstance(expression, BinaryExpression):
            self.analyze_expression(
                expression.left
            )

            self.require_int(
                expression.left,
                "Left operand"
            )

            self.analyze_expression(
                expression.right
            )

            self.require_int(
                expression.right,
                "Right operand"
            )

            expression.inferred_type = "int"
            expression.is_lvalue = False

            return "int"

        # Assignment Expression

        if isinstance(expression, AssignmentExpression):
            self.analyze_expression(
                expression.value
            )

            self.require_int(
                expression.value,
                "Assignment value"
            )

            self.analyze_expression(
                expression.target
            )

            if not expression.target.is_lvalue:
                raise SemanticError(
                    "TYPE_ERROR",
                    "Assignment target is not a modifiable lvalue",
                    expression.target.span
                )

            self.require_int(
                expression.target,
                "Assignment target"
            )

            expression.inferred_type = "int"
            expression.is_lvalue = False

            return "int"

        # Function Call

        if isinstance(expression, CallExpression):
            if not isinstance(
                expression.callee,
                Identifier
            ):
                raise SemanticError(
                    "CALL_ERROR",
                    "Only direct named function calls are supported",
                    expression.span
                )

            function_name = expression.callee.name

            variable = self.symbol_table.lookup_variable(
                function_name
            )

            if variable is not None:
                raise SemanticError(
                    "CALL_ERROR",
                    f"'{function_name}' is a variable, not a function",
                    expression.span
                )

            function = self.symbol_table.lookup_function(
                function_name
            )

            if function is None:
                raise SemanticError(
                    "NAME_ERROR",
                    f"Function '{function_name}' was "
                    "not declared before use",
                    expression.span
                )

            argument_count = len(expression.arguments)

            if argument_count != len(function.parameters):
                raise SemanticError(
                    "CALL_ERROR",
                    f"Function '{function_name}' expects "
                    f"{len(function.parameters)} arguments, "
                    f"but received {argument_count}",
                    expression.span
                )

            if argument_count > 6:
                raise SemanticError(
                    "CALL_ERROR",
                    "Maximum 6 function arguments are supported",
                    expression.span
                )

            for argument in expression.arguments:
                self.analyze_expression(argument)

                self.require_int(
                    argument,
                    "Function argument"
                )

            self.symbol_table.add_reference(
                function,
                expression.span
            )

            self.called_functions.add(function_name)

            expression.callee.resolved_symbol = function
            expression.callee.inferred_type = function.data_type
            expression.callee.is_lvalue = False

            expression.resolved_symbol = function
            expression.inferred_type = function.data_type
            expression.is_lvalue = False

            return function.data_type

        raise SemanticError(
            "TYPE_ERROR",
            f"Unsupported expression: {type(expression).__name__}",
            getattr(expression, "span", None)
        )

    def require_int(self, expression, context):
        result_type = getattr(
            expression,
            "inferred_type",
            None
        )

        if result_type != "int":
            raise SemanticError(
                "TYPE_ERROR",
                f"{context} requires int, "
                f"but received {result_type}",
                getattr(expression, "span", None)
            )

    def validate_main(self):
        main = self.symbol_table.lookup_function("main")

        if main is None:
            raise SemanticError(
                "RETURN_ERROR",
                "Program must define int main(void)"
            )

        if (
            main.data_type != "int"
            or len(main.parameters) != 0
            or not main.defined
        ):
            raise SemanticError(
                "RETURN_ERROR",
                "Program must define exactly int main(void)",
                main.declaration_span
            )

    def validate_called_functions(self, program):
        names = {
            d.name
            for d in program.declarations
            if isinstance(
                d,
                (FunctionPrototype, FunctionDeclaration)
            )
        }

        for name in sorted(names):
            function = self.symbol_table.lookup_function(name)

            if function is None or not function.defined:
                raise SemanticError(
                    "NAME_ERROR",
                    f"Function '{name}' was declared "
                    "but never defined",
                    (
                        function.declaration_span
                        if function else None
                    )
                )
