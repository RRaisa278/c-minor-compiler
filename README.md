# C Minor Compiler (student-developed)

C Minor v1.0 student compiler: handwritten Python lexer/parser, AST, semantic analysis and symbol tables, independent three-address-code IR, LLVM IR lowering and `llc` native assembly. **Not a full ISO C23 compiler.**

## Quick start (Ubuntu Linux / WSL2)

```sh
chmod +x cminorcc
./cminorcc --help
./cminorcc --capabilities
./cminorcc --check examples/b1_precedence.cm
./cminorcc examples/b1_precedence.cm -o build/b1.s
gcc -c build/b1.s -o build/b1.o
gcc -no-pie build/b1.o -o build/b1
./build/b1; echo "exit=$?"
python3 scripts/verify_submission.py
```

Requires Python, LLVM 21 binaries (`llvm-as-21`, `opt-21`, `llc-21`), GNU GCC and binutils on Linux x86-64. LLVM 21 differs from the SRS's LLVM 23 reference; demonstrate compatibility and record versions. LLVM and GCC must never compile raw `.cm/.c` as C source.

## Contents

- `src/` student code for Lexer, Parser/AST, semantics/symbols, independent IR and LLVM lowering.
- `tests/` automated tests, including malformed-source CLI robustness tests.
- `examples/` four Appendix B acceptance programs and an additional loop/call trace program.
- `scripts/verify_submission.py` runs tests, native acceptance and captures trace outputs.
- `docs/USER_GUIDE.md` complete language and command-line usage.
- `docs/DEVELOPER_REPORT.md` architecture, implementation references and compiler walkthrough.
- `docs/VERIFICATION.md` observed results, not-yet-verified claims and evidence commands.
- `docs/requirements_trace.csv` all 98 compulsory requirements with individual verification status and evidence.
- `build/` example/malformed fixtures and previous build evidence; regenerated artifacts are not necessary for source compilation.

## Project status
Latest WSL verification: 123 automated tests PASS; 50/50 acceptance tests PASS; 100 malformed-input tests PASS; 8/8 resource-limit tests PASS; 5/5 native execution tests PASS. LLVM 21.1.8 compatibility documented. **Traceability audit completed; final ownership, academic-integrity and acceptance reviews remain open.**

## AI and third-party disclosure
AI assistance included code-development support, code review, diagnostic fixes, regression-test ideas and documentation drafting. Verify the complete disclosure against institutional policy. All external backend/toolchain components are upstream LLVM, GCC and Binutils; source language semantics are implemented within this project.

## Project Structure

- `src/` — Compiler implementation
- `tests/` — Automated and acceptance tests
- `examples/` — C Minor example programs
- `scripts/` — Verification scripts
- `docs/` — Technical documentation
- `build/` — Generated files and evidence
- `backups/` — Development backups

## Documentation

- `docs/USER_GUIDE.md`
- `docs/DEVELOPER_REPORT.md`
- `docs/DEPENDENCIES.md`
- `docs/VERIFICATION.md`
- `docs/TOOLCHAIN_COMPATIBILITY.md`
- `docs/requirements_trace.csv`

## Verification Results

Latest recorded results:

- Automated tests: 123 passed
- Resource tests: 8 passed
- Acceptance tests: 50 passed
- Malformed CLI cases: 100 passed
- Native execution tests: 5 passed (4 Appendix B programs and 1 additional trace program)

These results do not independently certify all SRS requirements.

## Academic Integrity

LLVM, GCC and GNU Binutils are external tools.
AI-assisted development and documentation support
were used. Disclose assistance according to the
institutional academic-integrity requirements.
