# C Minor Compiler - Student Walkthrough

## Compiler Stages
1. Lexer: src/lexer.py
2. Tokens: src/tokens.py
3. Parser: src/parser.py
4. AST: src/ast_nodes.py
5. Symbol Table: src/symbol_table.py
6. Semantic Analysis: src/semantic.py
7. Student TAC IR: src/ir.py
8. LLVM Lowering: src/llvm_backend.py
9. Driver: src/main.py

## Live Demonstration Commands
Run individually from the project root:

    ./cminorcc --capabilities
    ./cminorcc --dump-tokens examples/trace_loop_call.cm
    ./cminorcc --dump-ast examples/trace_loop_call.cm
    ./cminorcc --dump-symbols examples/trace_loop_call.cm
    ./cminorcc --dump-ir examples/trace_loop_call.cm
    ./cminorcc --emit-backend-ir examples/trace_loop_call.cm -o build/demo.ll
    ./cminorcc examples/trace_loop_call.cm -o build/demo.s
    gcc -c build/demo.s -o build/demo.o
    gcc -no-pie build/demo.o -o build/demo
    ./build/demo
    echo $?

## Verification Evidence
123 automated tests PASS; 50 acceptance tests PASS; 5 native tests PASS.

## Academic Integrity
See README.md, docs/DEPENDENCIES.md and docs/DEVELOPER_REPORT.md for assistance and dependencies. Student ownership demonstration and university policy review remain pending.

## Review Status
This guide prepares a walkthrough; it does not certify that the walkthrough has been completed.
