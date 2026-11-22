import argparse
import os
import shutil
import subprocess
import sys
import tempfile

from pathlib import Path

from src.lexer import Lexer, LexerError
from src.parser import Parser, ParserError
from src.semantic import SemanticAnalyzer, SemanticError
from src.ir import IRGenerator
from src.llvm_backend import LLVMBackend


VERSION = "1.0.0"
DEFAULT_TARGET = "x86_64-pc-linux-gnu"


class CompilerDriverError(Exception):
    """Compiler driver error."""
    pass


# ==========================================
# COMMAND LINE ARGUMENTS
# ==========================================

def create_argument_parser():

    parser = argparse.ArgumentParser(
        prog="cminorcc",
        description="C Minor Compiler",
        epilog="Example: ./cminorcc program.cm -S -o program.s"
    )

    parser.add_argument(
        "input",
        nargs="?",
        type=Path,
        help="Input C Minor source file"
    )

    parser.add_argument(
        "-o", "--output",
        type=Path,
        help="Output file"
    )

    output_group = parser.add_mutually_exclusive_group()

    output_group.add_argument(
        "-S", "--assembly",
        action="store_true",
        help="Generate native assembly"
    )

    output_group.add_argument(
        "-c", "--object",
        action="store_true",
        help="Generate object file"
    )

    output_group.add_argument(
        "--emit-llvm",
        "--emit-backend-ir",
        dest="emit_llvm",
        action="store_true",
        help="Generate LLVM IR file"
    )

    parser.add_argument(
        "--check",
        action="store_true",
        help="Perform semantic checking only"
    )

    parser.add_argument(
        "--dump-tokens",
        action="store_true",
        help="Display lexer tokens"
    )

    parser.add_argument(
        "--dump-ast",
        action="store_true",
        help="Display abstract syntax tree"
    )

    parser.add_argument(
        "--dump-symbols",
        action="store_true",
        help="Display symbol table"
    )

    parser.add_argument(
        "--dump-ir",
        action="store_true",
        help="Display student intermediate representation"
    )

    parser.add_argument(
        "--backend",
        choices=("llvm",),
        default="llvm",
        help="Selected backend (only LLVM is implemented)"
    )

    parser.add_argument(
        "--target-triple",
        default=DEFAULT_TARGET,
        help="LLVM target triple"
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"C Minor Compiler {VERSION}"
    )
    parser.add_argument(
        "--capabilities",
        action="store_true",
        help="Display compiler capabilities"
    )
    return parser


# ==========================================
# EXTERNAL TOOLS
# ==========================================

def find_tool(*names):

    for name in names:

        path = shutil.which(name)

        if path:
            return path

    raise CompilerDriverError(
        "BACKEND_ERROR: Required external tool not found: "
        + ", ".join(names)
    )


def run_command(command):

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=False
    )

    if result.returncode != 0:

        message = (
            f"Command failed: {' '.join(command)}"
        )

        if result.stderr:
            message += "\n" + result.stderr.strip()

        raise CompilerDriverError(
            f"BACKEND_ERROR: {message}; exit status {result.returncode}"
        )

    return result


# ==========================================
# OUTPUT MODE
# ==========================================

def determine_output_mode(args):

    if args.assembly:
        return "assembly"

    if args.object:
        return "object"

    if args.emit_llvm:
        return "llvm"

    if args.output:

        suffix = args.output.suffix.lower()

        if suffix == ".ll":
            return "llvm"

        if suffix == ".s":
            return "assembly"

        if suffix == ".o":
            return "object"

    return "assembly"


def determine_output_path(args, mode):

    if args.output:
        return args.output

    if mode == "assembly":
        return args.input.with_suffix(".s")

    if mode == "object":
        return args.input.with_suffix(".o")

    if mode == "llvm":
        return args.input.with_suffix(".ll")

    return Path("a.out")


# ==========================================
# COMPILATION PIPELINE
# ==========================================

def compile_source(source_path):

    if not source_path.exists():

        raise CompilerDriverError(
            f"Input file does not exist: {source_path}"
        )

    if not source_path.is_file():

        raise CompilerDriverError(
            f"Input path is not a file: {source_path}"
        )

    try:

        source = source_path.read_text(
            encoding="utf-8"
        )

    except (OSError, UnicodeError) as error:

        raise CompilerDriverError(
            f"Cannot read source file: {error}"
        ) from error

    tokens = Lexer(source, source_path=str(source_path)).tokenize()

    return source, tokens


def parse_source(tokens):

    return Parser(tokens).parse()


def perform_semantic_analysis(ast):

    analyzer = SemanticAnalyzer()

    analyzer.analyze(ast)

    return analyzer


def generate_student_ir(ast):

    generator = IRGenerator()

    return generator.generate(ast)


# ==========================================
# DISPLAY FUNCTIONS
# ==========================================

def display_tokens(tokens):

    print("\n========== TOKENS ==========")

    for token in tokens:
        print(token)

    print("============================\n")


def display_ast(ast):

    print("\n========== ABSTRACT SYNTAX TREE ==========")

    print(ast)

    print("==========================================\n")


def display_symbols(analyzer):

    # SymbolTable.dump() already includes
    # its own heading and footer.

    print(analyzer.symbol_table.dump())


def display_ir(ir_program):

    # IRProgram.dump() already includes
    # its own heading and footer.

    result = ir_program.dump()

    if isinstance(result, str):
        print(result)


def atomic_file_output(destination, source):
    """Install output only after complete successful generation."""
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    staged = None
    try:
        with tempfile.NamedTemporaryFile(
            dir=destination.parent, prefix=".cminorcc-",
            suffix=".tmp", delete=False
        ) as handle:
            staged = Path(handle.name)
        shutil.copyfile(source, staged)
        os.replace(staged, destination)
    finally:
        if staged is not None:
            staged.unlink(missing_ok=True)


def atomic_text_output(destination, contents):
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    staged = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=destination.parent,
            prefix=".cminorcc-", suffix=".tmp", delete=False
        ) as handle:
            staged = Path(handle.name)
            handle.write(contents)
        os.replace(staged, destination)
    finally:
        if staged is not None:
            staged.unlink(missing_ok=True)


# ==========================================
# LLVM ARTIFACT GENERATION
# ==========================================

def generate_llvm_artifact(
    ir_program,
    source_path,
    output_path,
    mode,
    target_triple
):

    if output_path is not None:
        output_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

    backend = LLVMBackend(
        target_triple=target_triple
    )

    llvm_text = backend.generate(
        ir_program,
        source_filename=source_path.name
    )

    build_directory = Path("build")

    build_directory.mkdir(
        parents=True,
        exist_ok=True
    )

    llvm_as = find_tool(
        "llvm-as-21",
        "llvm-as"
    )

    opt = find_tool(
        "opt-21",
        "opt"
    )

    with tempfile.TemporaryDirectory(
        prefix="cminorcc-",
        dir=str(build_directory)
    ) as temporary_directory:

        temp = Path(temporary_directory)

        llvm_file = temp / "module.ll"
        bitcode_file = temp / "module.bc"
        assembly_file = temp / "module.s"

        llvm_file.write_text(
            llvm_text,
            encoding="utf-8"
        )

        # LLVM Assembly

        run_command([
            llvm_as,
            str(llvm_file),
            "-o",
            str(bitcode_file)
        ])

        # LLVM Verification

        run_command([
            opt,
            "-passes=verify",
            "-disable-output",
            str(bitcode_file)
        ])

        # LLVM IR Output

        if mode == "llvm":
            if output_path is None:
                return llvm_text
            atomic_text_output(output_path, llvm_text)
            return

        # Native Assembly

        llc = find_tool(
            "llc-21",
            "llc"
        )

        run_command([
            llc,
            "-O0",
            f"-mtriple={target_triple}",
            "-filetype=asm",
            str(bitcode_file),
            "-o",
            str(assembly_file)
        ])

        if mode == "assembly":

            atomic_file_output(output_path, assembly_file)

            return

        # Object File / Executable

        compiler = find_tool(
            "gcc",
            "clang",
            "cc"
        )

        if mode == "object":

            run_command([
                compiler,
                "-c",
                str(assembly_file),
                "-o",
                str(output_path)
            ])

            return

        if mode == "executable":

            run_command([
                compiler,
                str(assembly_file),
                "-o",
                str(output_path)
            ])

            return

        raise CompilerDriverError(
            f"Unknown output mode: {mode}"
        )


# ==========================================
# MAIN COMPILER DRIVER
# ==========================================

def main(argv=None):

    parser = create_argument_parser()

    args = parser.parse_args(argv)

    # Display supported compiler features without requiring an input file.
    if args.capabilities:
        print(f"C Minor Compiler {VERSION}")
        print("Language: C Minor v1.0 (not full C23)")
        print("Supported backend: llvm")
        print("QBE backend: not implemented")
        for tool in ("llc-21", "llvm-as-21", "opt-21", "gcc"):
            resolved = shutil.which(tool)
            if resolved:
                try:
                    version = subprocess.run(
                        [resolved, "--version"], capture_output=True,
                        text=True, timeout=5
                    ).stdout.splitlines()
                    print(f"{tool}: {version[0] if version else 'version unavailable'}")
                except (OSError, subprocess.TimeoutExpired):
                    print(f"{tool}: installed; version unavailable")
            else:
                print(f"{tool}: not found")
        print("Input: one .cm or .c source file; no preprocessing")
        print("Limits (required minima): 32 KiB, 4000 tokens, 16 nesting levels, "
              "32 functions, 6 parameters, 64 locals/block, 2048 chars/line")
        print("Extensions: none claimed")
        print("Supported types: signed 32-bit int; void function returns")
        print("Unsupported types: char, bool, unsigned, float, double")
        print("Unsupported declarations: globals, arrays, pointers, structs, enums")
        print("Unsupported calls: external libraries, variadics, function pointers")
        print("Unsupported operators: ++, --, +=, bitwise, shifts, ternary, casts")
        print("Unsupported statements: do-while, switch, goto, labels")
        print("Unsupported literals: hex, octal, binary, floats, strings, characters")
        print("Preprocessing and backslash-newline splicing: disabled")
        print(f"Default target: {DEFAULT_TARGET}")
        print("Front end: Lexer, Parser, AST, Semantic Analysis")
        print("Analysis: Symbol Table, Three-Address-Code IR")
        print("Language features: functions, recursion, variables, expressions")
        print("Control flow: if/else, while, for, break, continue")
        print("Logical operations: short-circuit AND and OR")
        print("Outputs: LLVM IR, native assembly, object files, executables")
        print("Inspection: tokens, AST, symbols, IR")
        print("Validation: LLVM IR verification")
        return 0

    if args.input is None:

        parser.error(
            "an input source file is required"
        )

    if args.check and (
        args.assembly
        or args.object
        or args.emit_llvm
        or args.output
    ):

        parser.error(
            "--check cannot be combined "
            "with an output option"
        )

    dump_requested = any([
        args.dump_tokens,
        args.dump_ast,
        args.dump_symbols,
        args.dump_ir
    ])

    explicit_output = any([
        args.assembly,
        args.object,
        args.emit_llvm,
        args.output is not None
    ])

    inspection_only = (
        dump_requested
        and not args.check
        and not explicit_output
    )

    compile_requested = (
        not inspection_only
        and not args.check
    )

    if args.input.suffix not in (".cm", ".c"):
        parser.error("input must be a .cm or .c file")

    if sum((args.dump_tokens, args.dump_ast, args.dump_symbols, args.dump_ir)) > 1:
        parser.error("choose only one --dump-* stage")

    if args.check and dump_requested:
        parser.error("--check cannot be combined with stage dumps")

    if args.emit_llvm and dump_requested:
        parser.error("--emit-backend-ir cannot be combined with stage dumps")

    if dump_requested and explicit_output:
        parser.error("stage dumps cannot be combined with output options")

    if args.check and args.emit_llvm:
        parser.error("--check cannot be combined with backend IR emission")

    try:

        # STAGE 1: LEXICAL ANALYSIS

        _, tokens = compile_source(
            args.input
        )

        if args.dump_tokens:
            display_tokens(tokens)

        if (
            inspection_only
            and args.dump_tokens
            and not args.dump_ast
            and not args.dump_symbols
            and not args.dump_ir
        ):
            return 0

        # STAGE 2: PARSING

        ast = parse_source(tokens)

        if args.dump_ast:
            display_ast(ast)

        if (
            inspection_only
            and not args.dump_symbols
            and not args.dump_ir
        ):
            return 0

        # STAGE 3: SEMANTIC ANALYSIS

        analyzer = perform_semantic_analysis(ast)

        if args.dump_symbols:
            display_symbols(analyzer)

        if args.check:

            print("SEMANTIC CHECK PASSED!")

            return 0

        if (
            inspection_only
            and not args.dump_ir
        ):

            print(
                "COMPILER INSPECTION COMPLETED!"
            )

            return 0

        # STAGE 4: STUDENT IR

        ir_program = generate_student_ir(ast)

        if args.dump_ir:
            display_ir(ir_program)

        if inspection_only:
            return 0

        # STAGE 5: LLVM BACKEND

        if not compile_requested:
            return 0

        mode = determine_output_mode(args)

        output_path = determine_output_path(
            args,
            mode
        )

        if args.emit_llvm and args.output is None:
            output_path = None

        generated = generate_llvm_artifact(
            ir_program,
            args.input,
            output_path,
            mode,
            args.target_triple
        )

        if mode == "llvm" and output_path is None:
            sys.stdout.write(generated)
            return 0

        # SUCCESS

        print("\n================================")
        print("     C MINOR COMPILER")
        print("================================")

        print("Compilation successful!")
        print(f"Input:  {args.input}")
        print(f"Output: {output_path}")
        print(f"Format: {mode}")
        print("LLVM verification: PASSED")

        print("================================\n")

        return 0

    except LexerError as error:

        message = str(error)
        description, separator, location = message.rpartition(" at line ")

        if separator:
            line_text, comma, column_text = location.partition(", column ")

            if line_text.isdigit() and (
                not comma or column_text.isdigit()
            ):
                line = line_text
                column = column_text if comma else "1"
            else:
                description = message
                line = "1"
                column = "1"
        else:
            description = message
            line = "1"
            column = "1"

        print(
            f"{args.input}:{line}:{column}: error: "
            f"{error.diagnostic_category()}: {description}",
            file=sys.stderr
        )

        return 1

    except ParserError as error:
        message = str(error)
        description, separator, location = message.rpartition(" at line ")
        if separator:
            line_text, _, rest = location.partition(", column ")
            column_text = rest.split(".", 1)[0]
            if line_text.isdigit() and column_text.isdigit():
                print(
                    f"{args.input}:{line_text}:{column_text}: error: "
                    f"{error.code}: {description}", file=sys.stderr
                )
            else:
                print(
                    f"{args.input}:1:1: error: {error.code}: {message}",
                    file=sys.stderr
                )
        else:
            print(
                f"{args.input}:1:1: error: {error.code}: {message}",
                file=sys.stderr
            )
        return 1

    except SemanticError as error:
        span = error.span
        if span is not None:
            print(
                f"{span.source_path or args.input}:{span.start_line}:"
                f"{span.start_column}: error: {error.code}: {error.message}",
                file=sys.stderr
            )
        else:
            print(
                f"{args.input}:1:1: error: {error.code}: {error.message}",
                file=sys.stderr
            )
        return 1

    except (OSError, UnicodeError) as error:
        print(f"{args.input}:1:1: error: IO_ERROR: {error}", file=sys.stderr)
        return 1

    except CompilerDriverError as error:
        message = str(error)
        code = "BACKEND_ERROR" if "BACKEND_ERROR" in message else "IO_ERROR"
        print(f"cminorcc: error: {code}: {message}", file=sys.stderr)
        return 1

    except Exception as error:
        print(
            f"cminorcc: error: COMPILER_ERROR: {error}",
            file=sys.stderr
        )
        return 1


# ==========================================
# ENTRY POINT
# ==========================================

if __name__ == "__main__":

    raise SystemExit(main())

