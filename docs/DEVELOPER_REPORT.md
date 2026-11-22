# C Minor Compiler — Developer Report

## Architecture and student ownership
Input `.cm/.c` is read by `src/main.py` and passed in order through:

`Lexer -> tokens -> recursive-descent Parser -> AST -> SemanticAnalyzer/SymbolTable -> IRGenerator -> student TAC IR -> LLVMBackend -> LLVM textual IR -> llvm-as/opt/llc -> .s -> GNU assembler -> ELF executable`.

The first five compilation transformations are implemented in Python; LLVM receives **only** student-emitted backend IL. GCC receives **only** generated assembly or object files, never user C Minor source. There is no runtime library supplied by the project.

## Code map
- `src/tokens.py`: token kinds, lexemes, source path, 1-based source positions.
- `src/lexer.py`: student-authored scanner; whitespace/comment logic; longest operators; decimal constraints and unsupported features; diagnostic codes for lexical errors.
- `src/parser.py`: student-authored recursive-descent grammar and precedence; parenthesization and AST spans.
- `src/ast_nodes.py`: dataclasses for declarations, statements, expressions and source spans.
- `src/symbol_table.py`: lexical scopes, variable identities and function declarations.
- `src/semantic.py`: declaration-before-use, scopes and shadowing, `int`/`void`, direct calls/argument counts, return rules, loop control, required `main`.
- `src/ir.py`: student-owned three-address instruction representation, temporary identities, labels, branches, loops, side-effect sequencing, calls and return operations; `--dump-ir` exposes this independent form.
- `src/llvm_backend.py`: student-authored lowering from TAC to textual LLVM IR i32/i1 using branch, load/store and call operations.
- `src/main.py`: CLI validation and status codes, stage dumps, backend invocation and file output.
- `cminorcc`: executable Python launcher.

## Error and scope strategy
Lexical errors carry categories for unsupported syntax/literals/directives/splicing and unexpected characters. Parser raises `ParserError` which the driver labels `SYNTAX_ERROR`; semantic errors retain `SemanticError.code` and source spans. Semantic analysis is completed before assembly generation. AST spans and tokens include the originating filename; some global errors without spans may use `1:1` as a fallback. Error recovery is fail-fast rather than accumulating independent syntax diagnostics.

## Backend and release integrity
LLVM 21 is the tested development backend, not the SRS's reference version 23.1.3. `llvm-as` parses generated IL, `opt` verifies it, and `llc -O0 -mtriple=x86_64-pc-linux-gnu -filetype=asm` emits assembly. Generated native assembly is installed using `os.replace` after temporary-file completion to preserve any existing destination on LLVM failure. GNU `gcc -c` assembles and `gcc -no-pie` links with standard system startup.

## Verification walkthrough
Run `python3 scripts/verify_submission.py` in Ubuntu/WSL; the script executes automated tests, four SRS Appendix B examples and one additional native trace program. Successful execution generates stage-dump evidence in `build/`. The third example includes a `for` loop, shadowing and short-circuit side effects, while the second demonstrates prototypes and recursion. Source > tokens > AST > symbols > student TAC > LLVM IR > `.s` > `.o` > executable is shown without feeding C Minor source into GCC.

## Limits and unresolved review items
The WSL verification has completed automated, native, acceptance, malformed-input and resource-limit tests, along with requirement-ledger inspection. Final instructor acceptance still requires the student ownership walkthrough and institutional academic-integrity review. Do not claim full conformance from Python-only tests. No student optimizer or QBE backend is claimed.

## Third-party tools and academic integrity
Compiler code uses Python standard library; LLVM and GCC/binutils are external native backends and toolchain utilities. The project has used AI-assisted code review, diagnostic patches, regression ideas and document drafting; disclose the full scope of assistance under your institutional policy. Students are responsible for understanding and explaining every compulsory stage.
