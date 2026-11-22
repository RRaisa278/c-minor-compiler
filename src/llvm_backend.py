
from pathlib import Path

from src.ir import IRProgram


# ==========================================
# LLVM BACKEND ERROR
# ==========================================

class LLVMBackendError(Exception):
    pass


# ==========================================
# LLVM BACKEND
# ==========================================

class LLVMBackend:

    INTEGER_TYPE = "i32"

    BINARY_OPERATORS = {
        "+": "add",
        "-": "sub",
        "*": "mul",
        "/": "sdiv",
        "%": "srem",
    }

    COMPARISON_OPERATORS = {
        "==": "eq",
        "!=": "ne",
        "<": "slt",
        "<=": "sle",
        ">": "sgt",
        ">=": "sge",
    }

    def __init__(self, target_triple="x86_64-pc-linux-gnu"):

        self.target_triple = target_triple

        self.function_return_types = {}

        self.temporary_counter = 0

    # ======================================
    # RESET
    # ======================================

    def reset(self):

        self.function_return_types = {}

        self.temporary_counter = 0

    # ======================================
    # LLVM TYPE CONVERSION
    # ======================================

    def llvm_type(self, data_type):

        type_map = {
            "int": "i32",
            "void": "void",
        }

        result = type_map.get(data_type)

        if result is None:

            raise LLVMBackendError(
                f"Unsupported data type: {data_type}"
            )

        return result

    # ======================================
    # VALUE REFERENCES
    # ======================================

    def temp_ref(self, name):

        if not isinstance(name, str):

            raise LLVMBackendError(
                f"Invalid temporary value: {name}"
            )

        if not name.startswith("t"):

            raise LLVMBackendError(
                f"Invalid IR temporary: {name}"
            )

        return f"%{name}"

    def variable_pointer(self, name):

        if not isinstance(name, str):

            raise LLVMBackendError(
                f"Invalid variable identity: {name}"
            )

        if not name.startswith("v"):

            raise LLVMBackendError(
                f"Invalid IR variable: {name}"
            )

        return f"%{name}.addr"

    # ======================================
    # NEW LLVM TEMPORARY
    # ======================================

    def new_llvm_temp(self):

        name = f"llvm_cond_{self.temporary_counter}"

        self.temporary_counter += 1

        return f"%{name}"

    # ======================================
    # MAIN GENERATION
    # ======================================

    def generate(self, ir_program, source_filename="cminor"):

        if not isinstance(ir_program, IRProgram):

            raise TypeError(
                "Expected IRProgram object"
            )

        self.reset()

        for function in ir_program.functions:

            self.function_return_types[
                function.name
            ] = function.return_type

        escaped_filename = (
            source_filename
            .replace("\\", "\\5C")
            .replace('"', "\\22")
        )

        lines = [
            "; C Minor Compiler - LLVM Backend",
            f'source_filename = "{escaped_filename}"',
            f'target triple = "{self.target_triple}"',
            "",
        ]

        if any(
            ins.op in ("array_load", "array_store")
            for fun in ir_program.functions
            for ins in fun.instructions
        ):
            lines.append("declare void @llvm.trap()")
            lines.append("")

        for function in ir_program.functions:

            lines.extend(
                self.generate_function(function)
            )

            lines.append("")

        return "\n".join(lines).rstrip() + "\n"

    # ======================================
    # FUNCTION GENERATION
    # ======================================

    def generate_function(self, function):

        self.temporary_counter = 0

        return_type = self.llvm_type(
            function.return_type
        )

        parameters = []

        for index, parameter in enumerate(
            function.parameters
        ):

            parameter_type = self.llvm_type(
                parameter.data_type
            )

            parameters.append(
                f"{parameter_type} %arg{index}"
            )

        parameter_text = ", ".join(parameters)

        lines = [
            f"define {return_type} "
            f"@{function.name}({parameter_text}) {{",
            "entry:",
        ]

        # Allocate local variables and parameters.

        variables = (
            function.parameters
            + function.locals
        )

        seen_variables = set()

        for variable in variables:

            if variable.identity in seen_variables:

                raise LLVMBackendError(
                    f"Duplicate variable identity: "
                    f"{variable.identity}"
                )

            seen_variables.add(variable.identity)

            variable_type = self.llvm_type(
                variable.data_type
            )

            pointer = self.variable_pointer(
                variable.identity
            )

            if variable.kind == "array":
                size = variable.array_size
                if not isinstance(size, int) or size <= 0:
                    raise LLVMBackendError(
                        f"Invalid array size: {size}"
                    )
                lines.append(
                    f"  {pointer} = alloca [{size} x i32], align 4"
                )
            else:
                lines.append(
                    f"  {pointer} = alloca "
                    f"{variable_type}, align 4"
                )

        # Store incoming function arguments.

        for index, parameter in enumerate(
            function.parameters
        ):

            parameter_type = self.llvm_type(
                parameter.data_type
            )

            pointer = self.variable_pointer(
                parameter.identity
            )

            lines.append(
                f"  store {parameter_type} "
                f"%arg{index}, ptr {pointer}, align 4"
            )

        # ==================================
        # TRANSLATE INSTRUCTIONS
        # ==================================

        block_terminated = False

        for instruction in function.instructions:

            # ----------------------------------
            # LABEL HANDLING
            # ----------------------------------

            if instruction.op == "label":

                label = instruction.args[0]

                # IMPORTANT FIX:
                # If the previous block has not terminated,
                # create an unconditional branch to this label.
                #
                # This is especially important for:
                # - for loops with initializers
                # - while loops
                # - first basic block entry
                # - natural fall-through between blocks

                if not block_terminated:

                    lines.append(
                        f"  br label %{label}"
                    )

                    block_terminated = True

                lines.append(
                    f"{label}:"
                )

                block_terminated = False

                continue

            # ----------------------------------
            # CHECK BLOCK TERMINATION
            # ----------------------------------

            if block_terminated:

                raise LLVMBackendError(
                    "Instruction found after a "
                    "terminator without a new label"
                )

            translated, terminated = (
                self.translate_instruction(
                    instruction,
                    function
                )
            )

            for item in translated:

                lines.append(
                    f"  {item}"
                )

            if terminated:

                block_terminated = True

        # ==================================
        # FINAL BLOCK VALIDATION
        # ==================================

        if not block_terminated:

            raise LLVMBackendError(
                f"Function '{function.name}' "
                "has an unterminated basic block"
            )

        lines.append("}")

        return lines

    # ======================================
    # INSTRUCTION TRANSLATION
    # ======================================

    def translate_instruction(
        self,
        instruction,
        function
    ):

        op = instruction.op

        result = instruction.result

        args = instruction.args

        # ----------------------------------
        # CONSTANT
        # ----------------------------------

        if op == "phi":
            if result is None or len(args) < 2:
                raise LLVMBackendError(
                    "Invalid PHI instruction"
                )

            incoming = ", ".join(
                f"[ {self.temp_ref(value)}, %{label} ]"
                for value, label in args
            )

            return [
                f"{self.temp_ref(result)} = phi i32 {incoming}"
            ], False

        if op == "const":

            if result is None:

                raise LLVMBackendError(
                    "Constant instruction has no result"
                )

            value = args[0]

            return [
                f"{self.temp_ref(result)} = "
                f"add i32 0, {value}"
            ], False

        # ----------------------------------
        # LOAD
        # ----------------------------------

        if op == "load":

            if result is None:

                raise LLVMBackendError(
                    "Load instruction has no result"
                )

            pointer = self.variable_pointer(
                args[0]
            )

            return [
                f"{self.temp_ref(result)} = "
                f"load i32, ptr {pointer}, align 4"
            ], False

        # ----------------------------------
        # STORE
        # ----------------------------------

        if op == "store":

            variable, value = args

            pointer = self.variable_pointer(
                variable
            )

            return [
                f"store i32 {self.temp_ref(value)}, "
                f"ptr {pointer}, align 4"
            ], False

        # ----------------------------------
        # ARRAY LOAD / STORE
        # ----------------------------------

        if op in ("array_load", "array_store"):
            expected = 2 if op == "array_load" else 3

            if len(args) != expected:
                raise LLVMBackendError(
                    f"Invalid {op} arguments"
                )

            if op == "array_load" and result is None:
                raise LLVMBackendError(
                    "Array load has no result"
                )

            variable_id, index_temp = args[:2]

            variable = next(
                (
                    v for v in function.parameters + function.locals
                    if v.identity == variable_id
                ),
                None
            )

            if variable is None or variable.kind != "array":
                raise LLVMBackendError(
                    f"Not an array: {variable_id}"
                )

            size = variable.array_size

            if not isinstance(size, int) or size <= 0:
                raise LLVMBackendError(
                    "Invalid array size"
                )

            base_ptr = self.variable_pointer(variable_id)
            index_ref = self.temp_ref(index_temp)

            bounds = self.new_llvm_temp()
            label_num = self.temporary_counter
            self.temporary_counter += 1

            good_label = f"arr_ok_{label_num}"
            bad_label = f"arr_bad_{label_num}"

            element_ptr = self.new_llvm_temp()

            code = [
                f"{bounds} = icmp ult i32 {index_ref}, {size}",
                f"br i1 {bounds}, label %{good_label}, label %{bad_label}",
                f"{bad_label}:",
                "call void @llvm.trap()",
                "unreachable",
                f"{good_label}:",
                f"{element_ptr} = getelementptr inbounds "
                f"[{size} x i32], ptr {base_ptr}, "
                f"i32 0, i32 {index_ref}",
            ]

            if op == "array_load":
                code.append(
                    f"{self.temp_ref(result)} = load i32, "
                    f"ptr {element_ptr}, align 4"
                )
            else:
                code.append(
                    f"store i32 {self.temp_ref(args[2])}, "
                    f"ptr {element_ptr}, align 4"
                )

            return code, False

        # ----------------------------------
        # UNARY OPERATIONS
        # ----------------------------------

        if op == "unary":

            operator, operand = args

            operand_ref = self.temp_ref(operand)

            result_ref = self.temp_ref(result)

            if operator == "-":

                return [
                    f"{result_ref} = "
                    f"sub i32 0, {operand_ref}"
                ], False

            if operator == "+":

                return [
                    f"{result_ref} = "
                    f"add i32 0, {operand_ref}"
                ], False

            if operator == "!":

                comparison = self.new_llvm_temp()

                return [
                    f"{comparison} = "
                    f"icmp eq i32 {operand_ref}, 0",

                    f"{result_ref} = "
                    f"zext i1 {comparison} to i32"
                ], False

            raise LLVMBackendError(
                f"Unsupported unary operator: {operator}"
            )

        # ----------------------------------
        # BINARY OPERATIONS
        # ----------------------------------

        if op == "binary":

            operator, left, right = args

            llvm_operator = self.BINARY_OPERATORS.get(
                operator
            )

            if llvm_operator is None:

                raise LLVMBackendError(
                    f"Unsupported binary operator: {operator}"
                )

            return [
                f"{self.temp_ref(result)} = "
                f"{llvm_operator} i32 "
                f"{self.temp_ref(left)}, "
                f"{self.temp_ref(right)}"
            ], False

        # ----------------------------------
        # COMPARISON OPERATIONS
        # ----------------------------------

        if op == "compare":

            operator, left, right = args

            predicate = self.COMPARISON_OPERATORS.get(
                operator
            )

            if predicate is None:

                raise LLVMBackendError(
                    f"Unsupported comparison: {operator}"
                )

            comparison = self.new_llvm_temp()

            return [
                f"{comparison} = "
                f"icmp {predicate} i32 "
                f"{self.temp_ref(left)}, "
                f"{self.temp_ref(right)}",

                f"{self.temp_ref(result)} = "
                f"zext i1 {comparison} to i32"
            ], False

        # ----------------------------------
        # FUNCTION CALL
        # ----------------------------------

        if op == "call":

            function_name, arguments = args

            return_type = self.function_return_types.get(
                function_name
            )

            if return_type is None:

                raise LLVMBackendError(
                    f"Unknown function: {function_name}"
                )

            llvm_return_type = self.llvm_type(
                return_type
            )

            llvm_arguments = ", ".join(
                f"i32 {self.temp_ref(argument)}"
                for argument in arguments
            )

            if return_type == "void":

                if result is not None:

                    raise LLVMBackendError(
                        "Void function cannot produce a result"
                    )

                return [
                    f"call void @{function_name}"
                    f"({llvm_arguments})"
                ], False

            if result is None:

                raise LLVMBackendError(
                    "Integer function call has no result"
                )

            return [
                f"{self.temp_ref(result)} = "
                f"call {llvm_return_type} "
                f"@{function_name}({llvm_arguments})"
            ], False

        # ----------------------------------
        # INTEGER RETURN
        # ----------------------------------

        if op == "return":

            if function.return_type != "int":

                raise LLVMBackendError(
                    "Integer return in a non-integer function"
                )

            value = self.temp_ref(args[0])

            return [
                f"ret i32 {value}"
            ], True

        # ----------------------------------
        # VOID RETURN
        # ----------------------------------

        if op == "return_void":

            if function.return_type != "void":

                raise LLVMBackendError(
                    "Void return in an integer function"
                )

            return [
                "ret void"
            ], True

        # ----------------------------------
        # JUMP
        # ----------------------------------

        if op == "jump":

            destination = args[0]

            return [
                f"br label %{destination}"
            ], True

        # ----------------------------------
        # CONDITIONAL BRANCH
        # ----------------------------------

        if op == "branch":

            value, true_label, false_label = args

            condition = self.new_llvm_temp()

            return [
                f"{condition} = "
                f"icmp ne i32 {self.temp_ref(value)}, 0",

                f"br i1 {condition}, "
                f"label %{true_label}, "
                f"label %{false_label}"
            ], True

        # ----------------------------------
        # LABEL
        # ----------------------------------

        if op == "label":

            raise LLVMBackendError(
                "Labels must be handled by function generation"
            )

        raise LLVMBackendError(
            f"Unsupported IR instruction: {op}"
        )

    # ======================================
    # WRITE LLVM IR FILE
    # ======================================

    def write_to_file(
        self,
        ir_program,
        output_path="build/output.ll",
        source_filename="cminor"
    ):

        llvm_text = self.generate(
            ir_program,
            source_filename
        )

        path = Path(output_path)

        path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        path.write_text(
            llvm_text,
            encoding="utf-8"
        )

        return path


# ==========================================
# CONVENIENCE FUNCTION
# ==========================================

def generate_llvm_ir(ir_program):

    backend = LLVMBackend()

    return backend.generate(ir_program)

