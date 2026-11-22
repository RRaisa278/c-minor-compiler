# CLI Verification Evidence

Environment: Ubuntu WSL2, LLVM 21.1.8

## Observed results
- First CLI verification: 14/14 PASS
- Second CLI verification: 6/6 PASS
- Total: 20/20 PASS

## Checked behavior
- Help, version and capabilities
- Semantic checking
- Token, AST, symbol and IR dumps
- LLVM IR and native assembly generation
- .cm and .c input acceptance
- Default .s output
- Dumps to stdout without creating assembly
- Invalid source: exit 1
- Missing input: exit 2
- Unsupported backend: exit 2
- Conflicting options: exit 2
- Multiple input files: exit 2
- Error diagnostics on stderr

Tests were executed manually in Ubuntu using
temporary source files and subprocess checks.
