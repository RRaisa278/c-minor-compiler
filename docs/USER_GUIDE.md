# C Minor Compiler — User Guide

## Purpose
C Minor v1.0 is the course-defined subset described in the Software Requirements Specification (SRS, 9 October 2026). This compiler does **not** implement all of C23.

## Reference environment and dependencies
- Ubuntu Linux x86-64 / WSL2; Python 3.14.4 used in original development.
- LLVM **21.1.8**, `llvm-as-21`, `opt-21`, `llc-21` (selected LLVM backend; SRS names LLVM 23.1.3 as reference; alternative release requires demonstrated compatibility).
- GCC 15.2.0, GNU binutils, native Linux system startup files.
- Python standard library only for compiler components. No project-specific runtime, GCC C frontend, QBE backend or network dependency is required.
- Public dependencies: https://www.python.org/ ; https://llvm.org/ ; https://gcc.gnu.org/ ; https://sourceware.org/binutils/ . Consult their applicable upstream licenses.

## Run commands (from project root)
```sh
chmod +x cminorcc
./cminorcc --version
./cminorcc --help
./cminorcc --capabilities
./cminorcc --backend=llvm examples/b1_precedence.cm -o build/demo.s
gcc -c build/demo.s -o build/demo.o
gcc -no-pie build/demo.o -o build/demo
./build/demo; echo "exit=$?"
./cminorcc --check examples/b1_precedence.cm
./cminorcc --dump-tokens examples/b1_precedence.cm
./cminorcc --dump-ast examples/b1_precedence.cm
./cminorcc --dump-symbols examples/b1_precedence.cm
./cminorcc --dump-ir examples/b1_precedence.cm
./cminorcc --emit-backend-ir examples/b1_precedence.cm > build/demo.ll
./cminorcc --emit-backend-ir examples/b1_precedence.cm -o build/demo.ll
python3 scripts/verify_submission.py
```

## Interface
Accept exactly one self-contained `.cm` or `.c`. Default action produces `.s`; `-o PATH` selects its destination. `-S` explicitly requests assembly, `-c` object, `--emit-backend-ir` (alias `--emit-llvm`) backend LLVM IL, to stdout unless `-o` given. `--backend=llvm` is the only selectable backend; `--backend=qbe` is not implemented. `--target-triple` sets LLVM target; native reference is `x86_64-pc-linux-gnu`. `--check` runs lexical, syntax and semantic validation without backend. Stage dumps use stdout, do not produce `.s` and are each selected alone. Incompatible combinations are invalid arguments.

Exit status: `0` success; `1` source, I/O or external failure; `2` command misuse. Diagnostics go to stderr. Externally generated machine assembly comes from LLVM `llc`, not student-written assembly.

## Language
- Value type `int` (signed i32); function return types `int` and `void`.
- Identifiers are ASCII letters/underscore followed by ASCII letters, digits, underscores. C23 keywords are excluded as identifiers.
- Decimal constants 0..2147483647. Functions have 0–6 `int` parameters. Every function must be defined in the same source unit; `int main(void)` is required.
- Local integers, block scopes and shadowing, function prototypes and definitions, recursion.
- `+ - * / %`, comparisons, `!`, `&&`, `||`, `=`; grouping and direct function calls.
- Blocks, `if`/`else`, `while`, `for`, `break`, `continue`, null expression statements and `return`.
- `int` functions must end with an explicit top-level `return <expression>;`.
- Both comment styles `//` and `/* ... */`; ASCII whitespace LF/CRLF.
- Evaluation order of operands and arguments is left-to-right; logical operators short circuit.

Not supported: preprocessor directives or line splicing; globals, pointers, arrays, floats, characters, strings, structures, enums, unsigned values, function pointers, external libraries, varargs, bitwise/shifts, compound assignment, ++/--, switch/do/goto, casts, ternary operators, nondecimal literals. Undefined arithmetic/reads are not required to be diagnosed; tests must avoid them. No print function is predefined.

## Quality limits
The SRS requires at least 32 KiB valid source, 4,000 tokens, 16 nested blocks/expressions, 32 functions, 6 args, 64 locals/block and 2,048-character lines. These are **required supported minima**; this implementation does not intentionally impose stricter limits. See `docs/VERIFICATION.md` for which limits have been tested.

## Failure safety
If source analysis fails, no final assembly is emitted. LLVM assembly output is first produced in a private temporary directory, then moved into place atomically upon success. Always test using a disposable build directory first.
