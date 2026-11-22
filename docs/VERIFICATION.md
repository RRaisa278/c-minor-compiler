# Verification Results and Evidence

## 1. Verification Environment

- Operating System: Ubuntu 26.04.1 LTS (WSL2)
- Architecture: x86_64
- Python: 3.14.4
- GCC: 15.2.0
- LLVM: 21.1.8
- Target: x86_64-pc-linux-gnu

## 2. Automated Testing

The complete automated test suite was executed in WSL.

- Total tests: 123
- Passed: 123
- Failed: 0

Evidence:
build/submission_evidence/full_test_results.txt

## 3. Resource Limit Testing

All eight resource-limit tests passed.

Verified categories:
- Source size
- Token count
- Line length
- Function count
- Function parameters
- Local variables
- Block nesting
- Expression nesting

Evidence:
build/submission_evidence/resource_test_results.txt

## 4. Native Verification

The native verification script completed successfully.

Verified acceptance programs:
- b1_precedence.cm
- b2_recursion.cm
- b3_loops.cm
- b4_functions.cm
- trace_loop_call.cm (additional source-to-executable trace)

All five native programs returned exit status zero.

Evidence:
build/submission_evidence/native_verification.txt

## 5. Additional Acceptance Testing

The separate acceptance suite contains 50 cases.

- Positive cases: 24
- Negative cases: 26
- Passed: 50
- Failed: 0

Evidence:
build/submission_evidence/acceptance_50_run.txt
build/submission_evidence/acceptance_50_results.csv

## 6. Compiler Capabilities

The compiler capability report records:
- Lexer, parser and semantic analysis
- Symbol table and student-developed three-address-code IR
- LLVM backend
- Native assembly and object generation
- Control flow and short-circuit logical operations
- Documented implementation limits

Evidence:
build/submission_evidence/capabilities.txt

## 7. Toolchain Compatibility

LLVM 21.1.8 was used instead of the SRS reference release
LLVM 23.1.3.

The version difference, target and verification environment
are documented separately.

See:
docs/TOOLCHAIN_COMPATIBILITY.md

## 8. Remaining Review Items

The successful test results do not independently establish
compliance with every SRS requirement.

The following activities remain:

- Requirement-by-requirement traceability review
- Verification of compulsory SRS conditions
- Final review of deliverables and documentation
- Confirmation of all dependency and submission conditions
- Final release cleanup

No blanket claim of complete SRS compliance is made
until these reviews are completed.

## 9. Evidence Capture Commands

Full test suite:
python3 -m unittest discover -s tests -v

Resource tests:
python3 -m unittest tests.test_resource_limits -v

Native verification:
python3 scripts/verify_submission.py

Acceptance suite:
python3 scripts/run_acceptance_50.py
