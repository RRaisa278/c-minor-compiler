
from dataclasses import dataclass, field
from typing import Optional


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


# ==================================================
# IR GENERATION ERROR
# ==================================================

class IRGenerationError(Exception):
    pass


# ==================================================
# IR VARIABLE
# ==================================================

@dataclass
class IRVariable:

    identity: str
    source_name: str
    data_type: str
    kind: str
    scope_path: str
    array_size: Optional[int] = None


# ==================================================
# IR INSTRUCTION
# ==================================================

@dataclass
class IRInstruction:

    op: str

    result: Optional[str] = None

    args: tuple = ()

    span: Optional[object] = None

    def format(self):

        if self.op == "label":
            return f"{self.args[0]}:"

        if self.op == "jump":
            return f"goto {self.args[0]}"

        if self.op == "branch":

            value, true_label, false_label = self.args

            return (
                f"if {value} != 0 goto {true_label} "
                f"else goto {false_label}"
            )

        if self.op == "phi":
            incoming = ", ".join(
                f"[{value}, {label}]"
                for value, label in self.args
            )
            return f"{self.result} = phi {incoming}"

        if self.op == "const":

            return f"{self.result} = const {self.args[0]}"

        if self.op == "load":

            return f"{self.result} = load {self.args[0]}"

        if self.op == "store":

            return f"store {self.args[0]}, {self.args[1]}"

        if self.op == "array_load":
            return f"{self.result} = array_load {self.args[0]}[{self.args[1]}]"

        if self.op == "array_store":
            return f"array_store {self.args[0]}[{self.args[1]}], {self.args[2]}"

        if self.op == "unary":

            operator, operand = self.args

            return (
                f"{self.result} = unary "
                f"{operator} {operand}"
            )

        if self.op == "binary":

            operator, left, right = self.args

            return (
                f"{self.result} = binary "
                f"{operator}, {left}, {right}"
            )

        if self.op == "compare":

            operator, left, right = self.args

            return (
                f"{self.result} = compare "
                f"{operator}, {left}, {right}"
            )

        if self.op == "call":

            function_name, arguments = self.args

            args_text = ", ".join(arguments)

            if self.result is None:

                return (
                    f"call @{function_name}({args_text})"
                )

            return (
                f"{self.result} = call "
                f"@{function_name}({args_text})"
            )

        if self.op == "return":

            return f"return {self.args[0]}"

        if self.op == "return_void":

            return "return void"

        return f"{self.op} {self.result} {self.args}"


# ==================================================
# IR FUNCTION
# ==================================================

@dataclass
class IRFunction:

    name: str

    return_type: str

    parameters: list = field(default_factory=list)

    locals: list = field(default_factory=list)

    instructions: list = field(default_factory=list)


# ==================================================
# IR PROGRAM
# ==================================================

@dataclass
class IRProgram:

    functions: list = field(default_factory=list)

    def dump(self):

        lines = [
            "====================================",
            "       C MINOR STUDENT IR",
            "       THREE ADDRESS CODE",
            "===================================="
        ]

        for function in self.functions:

            parameters = ", ".join(
                f"{p.identity}:{p.source_name}"
                for p in function.parameters
            )

            lines.append("")

            lines.append(
                f"function @{function.name}"
                f"({parameters}) -> {function.return_type}"
            )

            if function.locals:

                lines.append("  ; Local variables:")

                for variable in function.locals:

                    lines.append(
                        f"  ; {variable.identity} = "
                        f"{variable.source_name} "
                        f"({variable.data_type}) "
                        f"[{variable.scope_path}]"
                    )

            lines.append("  ; Instructions:")

            for instruction in function.instructions:

                lines.append(
                    "    " + instruction.format()
                )

            lines.append(
                f"end function @{function.name}"
            )

        lines.append("")
        lines.append("====================================")

        return "\n".join(lines)


# ==================================================
# IR GENERATOR
# ==================================================

class IRGenerator:

    COMPARISON_OPERATORS = {
        "<", "<=", ">", ">=", "==", "!="
    }

    TERMINATING_OPERATIONS = {
        "jump",
        "branch",
        "return",
        "return_void"
    }

    def __init__(self):

        self.reset()

    # ==================================================
    # RESET
    # ==================================================

    def reset(self):

        self.program = IRProgram()

        self.current_function = None

        self.scope_stack = []

        self.loop_stack = []

        self.next_temp_id = 0

        self.next_variable_id = 0

        self.next_label_id = 0

        self.next_scope_id = 0

        self.function_return_types = {}

        # Tracks whether the current basic block has terminated.

        self.block_terminated = False

    # ==================================================
    # MAIN GENERATION
    # ==================================================

    def generate(self, program):

        if not isinstance(program, Program):

            raise TypeError(
                "Expected Program AST node"
            )

        self.reset()

        # Collect all function signatures first.

        for declaration in program.declarations:

            if isinstance(
                declaration,
                (FunctionPrototype, FunctionDeclaration)
            ):

                self.function_return_types[
                    declaration.name
                ] = declaration.return_type

        # Generate IR for function definitions.

        for declaration in program.declarations:

            if isinstance(
                declaration,
                FunctionDeclaration
            ):

                self.generate_function(declaration)

        # Verify that all branch destinations exist.

        self.validate_labels()

        return self.program

    # ==================================================
    # IDENTIFIER GENERATION
    # ==================================================

    def new_temp(self):

        name = f"t{self.next_temp_id}"

        self.next_temp_id += 1

        return name

    def new_variable(self):

        name = f"v{self.next_variable_id}"

        self.next_variable_id += 1

        return name

    def new_label(self):

        name = f"L{self.next_label_id}"

        self.next_label_id += 1

        return name

    # ==================================================
    # VALUE VALIDATION
    # ==================================================

    def require_value(self, value, context):

        if value is None:

            raise IRGenerationError(
                f"Void expression cannot be used in {context}"
            )

        return value

    # ==================================================
    # EMIT INSTRUCTION
    # ==================================================

    def emit(
        self,
        op,
        result=None,
        args=(),
        span=None
    ):

        if self.current_function is None:

            raise IRGenerationError(
                "No active function"
            )

        instruction = IRInstruction(
            op=op,
            result=result,
            args=tuple(args),
            span=span
        )

        self.current_function.instructions.append(
            instruction
        )

        # A new label starts a fresh basic block.

        if op == "label":

            self.block_terminated = False

        # These instructions terminate the current block.

        elif op in self.TERMINATING_OPERATIONS:

            self.block_terminated = True

        return instruction

    # ==================================================
    # SCOPE MANAGEMENT
    # ==================================================

    def push_scope(self, kind, name=""):

        parent_path = (
            self.scope_stack[-1]["path"]
            if self.scope_stack
            else ""
        )

        scope_id = self.next_scope_id

        self.next_scope_id += 1

        scope_name = name or str(scope_id)

        path = (
            f"{parent_path}/{kind}:{scope_name}"
            if parent_path
            else f"{kind}:{scope_name}"
        )

        scope = {
            "id": scope_id,
            "path": path,
            "symbols": {}
        }

        self.scope_stack.append(scope)

    def pop_scope(self):

        if not self.scope_stack:

            raise IRGenerationError(
                "Cannot remove an empty scope"
            )

        return self.scope_stack.pop()

    def declare_variable(
        self,
        name,
        data_type="int",
        kind="local",
        array_size=None
    ):

        if not self.scope_stack:

            raise IRGenerationError(
                "Variable declared without scope"
            )

        if self.current_function is None:

            raise IRGenerationError(
                "Variable declared outside function"
            )

        scope = self.scope_stack[-1]

        if name in scope["symbols"]:

            raise IRGenerationError(
                f"Duplicate IR variable: {name}"
            )

        variable = IRVariable(
            identity=self.new_variable(),
            source_name=name,
            data_type=data_type,
            kind=kind,
            scope_path=scope["path"],
            array_size=array_size
        )

        scope["symbols"][name] = variable

        if kind == "parameter":

            self.current_function.parameters.append(
                variable
            )

        else:

            self.current_function.locals.append(
                variable
            )

        return variable

    def lookup_variable(self, name):

        for scope in reversed(self.scope_stack):

            variable = scope["symbols"].get(name)

            if variable is not None:

                return variable

        raise IRGenerationError(
            f"Unknown variable during IR generation: {name}"
        )

    # ==================================================
    # FUNCTION GENERATION
    # ==================================================

    def generate_function(self, declaration):

        function = IRFunction(
            name=declaration.name,
            return_type=declaration.return_type
        )

        self.current_function = function

        self.scope_stack = []

        self.loop_stack = []

        self.block_terminated = False

        try:

            self.push_scope(
                "function",
                declaration.name
            )

            # Generate parameters.

            for parameter in declaration.parameters:

                if parameter.name is None:

                    raise IRGenerationError(
                        "Function parameter has no name"
                    )

                self.declare_variable(
                    name=parameter.name,
                    data_type=parameter.param_type,
                    kind="parameter"
                )

            # Generate function body.

            self.generate_block(
                declaration.body,
                create_scope=False
            )

            # Integer functions must end in a return.

            if declaration.return_type == "int":

                if not self.block_terminated:

                    raise IRGenerationError(
                        f"Integer function '{declaration.name}' "
                        "does not terminate with a return"
                    )

            # Void functions may fall through.

            elif declaration.return_type == "void":

                if not self.block_terminated:

                    self.emit("return_void")

            self.program.functions.append(function)

        finally:

            self.scope_stack.clear()

            self.loop_stack.clear()

            self.current_function = None

            self.block_terminated = False

    # ==================================================
    # VARIABLE DECLARATION
    # ==================================================

    def generate_variable_declaration(self, declaration):

        variable = self.declare_variable(
            name=declaration.name,
            data_type=declaration.var_type,
            kind="local"
        )

        if declaration.initializer is not None:

            value = self.require_value(
                self.generate_expression(
                    declaration.initializer
                ),
                "variable initialization"
            )

            self.emit(
                "store",
                args=(
                    variable.identity,
                    value
                ),
                span=getattr(declaration, "span", None)
            )

    # ==================================================
    def generate_array_declaration(self, declaration):
        self.declare_variable(
            declaration.name,
            declaration.var_type,
            "array",
            declaration.size
        )

    # BLOCK GENERATION
    # ==================================================

    def generate_block(
        self,
        block,
        create_scope=True
    ):

        if create_scope:

            scope_name = f"block{self.next_scope_id}"

            self.push_scope(
                "block",
                scope_name
            )

        try:

            for statement in block.statements:

                # Do not generate unreachable statements.

                if self.block_terminated:

                    break

                if isinstance(
                    statement,
                    VariableDeclaration
                ):

                    self.generate_variable_declaration(
                        statement
                    )

                elif isinstance(statement, ArrayDeclaration):
                    self.generate_array_declaration(statement)
                else:
                    self.generate_statement(statement)

        finally:

            if create_scope:

                self.pop_scope()

    # ==================================================
    # STATEMENT GENERATION
    # ==================================================

    def generate_statement(self, statement):

        # Empty or null statement.

        if statement is None:

            return

        if type(statement).__name__ in (
            "EmptyStatement",
            "NullStatement"
        ):

            return

        # Nested block.

        if isinstance(statement, BlockStatement):

            self.generate_block(statement)

            return

        # Variable declaration.

        if isinstance(statement, VariableDeclaration):

            self.generate_variable_declaration(
                statement
            )

            return

        if isinstance(statement, ArrayDeclaration):
            self.generate_array_declaration(statement)
            return

        # Expression statement.

        if isinstance(statement, ExpressionStatement):

            if statement.expression is not None:

                self.generate_expression(
                    statement.expression
                )

            return

        # If statement.

        if isinstance(statement, IfStatement):

            self.generate_if(statement)

            return

        # While loop.

        if isinstance(statement, WhileStatement):

            self.generate_while(statement)

            return

        # For loop.

        if isinstance(statement, ForStatement):

            self.generate_for(statement)

            return

        # Return statement.

        if isinstance(statement, ReturnStatement):

            if statement.value is None:

                self.emit(
                    "return_void",
                    span=getattr(statement, "span", None)
                )

            else:

                value = self.require_value(
                    self.generate_expression(
                        statement.value
                    ),
                    "return statement"
                )

                self.emit(
                    "return",
                    args=(value,),
                    span=getattr(statement, "span", None)
                )

            return

        # Break statement.

        if isinstance(statement, BreakStatement):

            if not self.loop_stack:

                raise IRGenerationError(
                    "break outside loop"
                )

            break_label, _ = self.loop_stack[-1]

            self.emit(
                "jump",
                args=(break_label,),
                span=getattr(statement, "span", None)
            )

            return

        # Continue statement.

        if isinstance(statement, ContinueStatement):

            if not self.loop_stack:

                raise IRGenerationError(
                    "continue outside loop"
                )

            _, continue_label = self.loop_stack[-1]

            self.emit(
                "jump",
                args=(continue_label,),
                span=getattr(statement, "span", None)
            )

            return

        raise IRGenerationError(
            f"Unsupported statement: {type(statement).__name__}"
        )

    # ==================================================
    # IF / ELSE GENERATION
    # ==================================================

    def generate_if(self, statement):

        then_label = self.new_label()

        end_label = self.new_label()

        has_else = statement.else_branch is not None

        if has_else:

            else_label = self.new_label()

        else:

            else_label = end_label

        # Generate condition and branch.

        self.generate_condition(
            statement.condition,
            then_label,
            else_label
        )

        # THEN BLOCK.

        self.emit(
            "label",
            args=(then_label,)
        )

        self.generate_statement(
            statement.then_branch
        )

        then_terminated = self.block_terminated

        if has_else:

            # Jump to merge only when THEN can fall through.

            if not then_terminated:

                self.emit(
                    "jump",
                    args=(end_label,)
                )

            # ELSE BLOCK.

            self.emit(
                "label",
                args=(else_label,)
            )

            self.generate_statement(
                statement.else_branch
            )

            else_terminated = self.block_terminated

            # Both branches terminate: no merge label is needed.

            if then_terminated and else_terminated:

                self.block_terminated = True

            else:

                # At least one branch reaches the merge point.

                self.emit(
                    "label",
                    args=(end_label,)
                )

        else:

            # THEN may terminate, but FALSE still reaches END.

            if not then_terminated:

                self.emit(
                    "jump",
                    args=(end_label,)
                )

            self.emit(
                "label",
                args=(end_label,)
            )

    # ==================================================
    # WHILE LOOP GENERATION
    # ==================================================

    def generate_while(self, statement):

        condition_label = self.new_label()

        body_label = self.new_label()

        end_label = self.new_label()

        # Condition block.

        self.emit(
            "label",
            args=(condition_label,)
        )

        self.generate_condition(
            statement.condition,
            body_label,
            end_label
        )

        # Loop body.

        self.emit(
            "label",
            args=(body_label,)
        )

        self.loop_stack.append(
            (end_label, condition_label)
        )

        try:

            self.generate_statement(
                statement.body
            )

        finally:

            self.loop_stack.pop()

        # Only add a back-edge when the body can fall through.

        if not self.block_terminated:

            self.emit(
                "jump",
                args=(condition_label,)
            )

        # Loop exit: reachable through false condition or break.

        self.emit(
            "label",
            args=(end_label,)
        )

    # ==================================================
    # FOR LOOP GENERATION
    # ==================================================

    def generate_for(self, statement):

        # A for loop owns its initializer scope.

        scope_name = f"for{self.next_scope_id}"

        self.push_scope(
            "for",
            scope_name
        )

        try:

            # INITIALIZER.

            initializer = statement.initializer

            if isinstance(
                initializer,
                VariableDeclaration
            ):

                self.generate_variable_declaration(
                    initializer
                )

            elif isinstance(initializer, ArrayDeclaration):
                self.generate_array_declaration(initializer)

            elif isinstance(
                initializer,
                ExpressionStatement
            ):

                if initializer.expression is not None:

                    self.generate_expression(
                        initializer.expression
                    )

            elif initializer is not None:

                self.generate_expression(initializer)

            # CREATE LABELS.

            condition_label = self.new_label()

            body_label = self.new_label()

            update_label = self.new_label()

            end_label = self.new_label()

            # CONDITION.

            self.emit(
                "label",
                args=(condition_label,)
            )

            if statement.condition is None:

                # An omitted condition means true.

                self.emit(
                    "jump",
                    args=(body_label,)
                )

            else:

                self.generate_condition(
                    statement.condition,
                    body_label,
                    end_label
                )

            # BODY.

            self.emit(
                "label",
                args=(body_label,)
            )

            self.loop_stack.append(
                (end_label, update_label)
            )

            try:

                self.generate_statement(
                    statement.body
                )

            finally:

                self.loop_stack.pop()

            # Back-edge to update is needed only if body falls through.

            if not self.block_terminated:

                self.emit(
                    "jump",
                    args=(update_label,)
                )

            # UPDATE.
            # Continue statements also target this label.

            self.emit(
                "label",
                args=(update_label,)
            )

            if statement.increment is not None:

                self.generate_expression(
                    statement.increment
                )

            self.emit(
                "jump",
                args=(condition_label,)
            )

            # LOOP EXIT.

            self.emit(
                "label",
                args=(end_label,)
            )

        finally:

            self.pop_scope()

    # ==================================================
    # CONDITION GENERATION
    # ==================================================

    def generate_condition(
        self,
        expression,
        true_label,
        false_label
    ):

        # Parenthesized condition.

        if isinstance(
            expression,
            ParenthesizedExpression
        ):

            self.generate_condition(
                expression.expression,
                true_label,
                false_label
            )

            return

        # Logical NOT.

        if isinstance(expression, UnaryExpression):

            if expression.operator == "!":

                self.generate_condition(
                    expression.operand,
                    false_label,
                    true_label
                )

                return

        if isinstance(expression, BinaryExpression):

            # SHORT-CIRCUIT AND.

            if expression.operator == "&&":

                right_label = self.new_label()

                self.generate_condition(
                    expression.left,
                    right_label,
                    false_label
                )

                self.emit(
                    "label",
                    args=(right_label,)
                )

                self.generate_condition(
                    expression.right,
                    true_label,
                    false_label
                )

                return

            # SHORT-CIRCUIT OR.

            if expression.operator == "||":

                right_label = self.new_label()

                self.generate_condition(
                    expression.left,
                    true_label,
                    right_label
                )

                self.emit(
                    "label",
                    args=(right_label,)
                )

                self.generate_condition(
                    expression.right,
                    true_label,
                    false_label
                )

                return

        # Normal integer condition.

        value = self.require_value(
            self.generate_expression(expression),
            "condition"
        )

        self.emit(
            "branch",
            args=(
                value,
                true_label,
                false_label
            ),
            span=getattr(expression, "span", None)
        )

    # ==================================================
    # BOOLEAN NORMALIZATION
    # ==================================================

    def generate_boolean_value(self, expression):
        """Produce one SSA result from short-circuit control flow."""

        result = self.new_temp()
        true_value = self.new_temp()
        false_value = self.new_temp()

        true_label = self.new_label()
        false_label = self.new_label()
        end_label = self.new_label()

        self.generate_condition(
            expression,
            true_label,
            false_label
        )

        # The true branch defines its own SSA value.
        self.emit("label", args=(true_label,))
        self.emit(
            "const",
            result=true_value,
            args=(1,)
        )
        self.emit("jump", args=(end_label,))

        # The false branch defines a different SSA value.
        self.emit("label", args=(false_label,))
        self.emit(
            "const",
            result=false_value,
            args=(0,)
        )
        self.emit("jump", args=(end_label,))

        # PHI must be the first instruction in the merge block.
        self.emit("label", args=(end_label,))
        self.emit(
            "phi",
            result=result,
            args=(
                (true_value, true_label),
                (false_value, false_label)
            )
        )

        return result

    # ==================================================
    # EXPRESSION GENERATION
    # ==================================================

    def generate_expression(self, expression):

        # INTEGER LITERAL.

        if isinstance(expression, IntegerLiteral):

            result = self.new_temp()

            self.emit(
                "const",
                result=result,
                args=(expression.value,),
                span=getattr(expression, "span", None)
            )

            return result

        # IDENTIFIER.

        if isinstance(expression, Identifier):

            variable = self.lookup_variable(
                expression.name
            )

            result = self.new_temp()

            self.emit(
                "load",
                result=result,
                args=(variable.identity,),
                span=getattr(expression, "span", None)
            )

            return result

        if isinstance(expression, ArrayAccessExpression):
            variable = self.lookup_variable(expression.array.name)

            if variable.kind != "array":
                raise IRGenerationError(
                    "Not an array: " + variable.source_name
                )

            index = self.require_value(
                self.generate_expression(expression.index),
                "array index"
            )

            result = self.new_temp()

            self.emit(
                "array_load",
                result=result,
                args=(variable.identity, index),
                span=expression.span
            )

            return result

        # PARENTHESIZED EXPRESSION.

        if isinstance(
            expression,
            ParenthesizedExpression
        ):

            return self.generate_expression(
                expression.expression
            )

        # UNARY EXPRESSION.

        if isinstance(expression, UnaryExpression):

            if expression.operator == "!":

                return self.generate_boolean_value(
                    expression
                )

            operand = self.require_value(
                self.generate_expression(
                    expression.operand
                ),
                "unary expression"
            )

            if expression.operator == "+":

                return operand

            result = self.new_temp()

            self.emit(
                "unary",
                result=result,
                args=(
                    expression.operator,
                    operand
                ),
                span=getattr(expression, "span", None)
            )

            return result

        # BINARY EXPRESSION.

        if isinstance(expression, BinaryExpression):

            operator = expression.operator

            # Logical operators use short-circuit evaluation.

            if operator in ("&&", "||"):

                return self.generate_boolean_value(
                    expression
                )

            left = self.require_value(
                self.generate_expression(
                    expression.left
                ),
                "left binary operand"
            )

            right = self.require_value(
                self.generate_expression(
                    expression.right
                ),
                "right binary operand"
            )

            result = self.new_temp()

            if operator in self.COMPARISON_OPERATORS:

                self.emit(
                    "compare",
                    result=result,
                    args=(
                        operator,
                        left,
                        right
                    ),
                    span=getattr(expression, "span", None)
                )

            else:

                self.emit(
                    "binary",
                    result=result,
                    args=(
                        operator,
                        left,
                        right
                    ),
                    span=getattr(expression, "span", None)
                )

            return result

        # ASSIGNMENT EXPRESSION.

        if isinstance(
            expression,
            AssignmentExpression
        ):

            # Evaluate RHS first.

            value = self.require_value(
                self.generate_expression(
                    expression.value
                ),
                "assignment"
            )

            target = expression.target

            # Unwrap parentheses around the target.

            while isinstance(
                target,
                ParenthesizedExpression
            ):

                target = target.expression

            if isinstance(target, ArrayAccessExpression):
                variable = self.lookup_variable(target.array.name)

                if variable.kind != "array":
                    raise IRGenerationError(
                        "Not an array: " + variable.source_name
                    )

                index = self.require_value(
                    self.generate_expression(target.index),
                    "array index"
                )

                self.emit(
                    "array_store",
                    args=(variable.identity, index, value),
                    span=expression.span
                )

                return value

            if not isinstance(target, Identifier):

                raise IRGenerationError(
                    "Assignment target must be an identifier"
                )

            variable = self.lookup_variable(
                target.name
            )

            self.emit(
                "store",
                args=(
                    variable.identity,
                    value
                ),
                span=getattr(expression, "span", None)
            )

            # Assignment expression returns assigned value.

            return value

        # FUNCTION CALL.

        if isinstance(expression, CallExpression):

            if not isinstance(
                expression.callee,
                Identifier
            ):

                raise IRGenerationError(
                    "Only direct function calls are supported"
                )

            function_name = expression.callee.name

            arguments = []

            # Evaluate arguments from left to right.

            for argument in expression.arguments:

                value = self.require_value(
                    self.generate_expression(argument),
                    "function argument"
                )

                arguments.append(value)

            return_type = self.function_return_types.get(
                function_name
            )

            if return_type is None:

                raise IRGenerationError(
                    f"Unknown function: {function_name}"
                )

            # VOID FUNCTION.

            if return_type == "void":

                self.emit(
                    "call",
                    args=(
                        function_name,
                        tuple(arguments)
                    ),
                    span=getattr(expression, "span", None)
                )

                return None

            # INTEGER FUNCTION.

            result = self.new_temp()

            self.emit(
                "call",
                result=result,
                args=(
                    function_name,
                    tuple(arguments)
                ),
                span=getattr(expression, "span", None)
            )

            return result

        raise IRGenerationError(
            f"Unsupported expression: {type(expression).__name__}"
        )

    # ==================================================
    # IR LABEL VALIDATION
    # ==================================================

    def validate_labels(self):

        for function in self.program.functions:

            defined_labels = set()

            referenced_labels = []

            for instruction in function.instructions:

                if instruction.op == "label":

                    label = instruction.args[0]

                    if label in defined_labels:

                        raise IRGenerationError(
                            f"Duplicate label '{label}' "
                            f"in function '{function.name}'"
                        )

                    defined_labels.add(label)

                elif instruction.op == "jump":

                    referenced_labels.append(
                        instruction.args[0]
                    )

                elif instruction.op == "branch":

                    referenced_labels.extend(
                        instruction.args[1:3]
                    )

            # Check every branch destination.

            for label in referenced_labels:

                if label not in defined_labels:

                    raise IRGenerationError(
                        f"Undefined label '{label}' "
                        f"in function '{function.name}'"
                    )


# ==================================================
# CONVENIENCE FUNCTION
# ==================================================

def generate_ir(program):

    generator = IRGenerator()

    return generator.generate(program)
