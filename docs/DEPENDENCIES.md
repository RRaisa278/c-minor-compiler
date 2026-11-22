# Dependencies and Reference Environment

## Reference environment
- OS: Ubuntu 26.04.1 LTS (WSL2)
- Architecture: x86_64
- Python: 3.14.4
- GCC: 15.2.0
- LLVM: 21.1.8

## Required tools
- Python 3
- GCC
- LLVM llc
- LLVM llvm-as
- LLVM opt

## Backend
The compiler uses LLVM textual IR and LLVM llc
to generate native assembly.

## Compatibility
The installed reference environment uses LLVM 21.1.8.
The SRS references LLVM 23.1.3.
Compatibility with LLVM 23.1.3 remains to be verified.

## Third-party licenses and attribution

The following publicly available tools are used as external
dependencies, not as substitutes for student-developed compiler stages.

| Dependency | License / licensing reference |
|---|---|
| Python 3 and standard library | Python Software Foundation License (PSF) |
| LLVM (llvm-as, opt, llc) | Apache License 2.0 with LLVM exceptions |
| GCC | GNU General Public License; applicable GCC runtime libraries have the GCC Runtime Library Exception |
| GNU Binutils | GNU GPL licensing; consult the installed package's copyright file for component-specific terms |

Official licensing sources:
- Python: https://www.python.org/about/legal/
- LLVM: https://llvm.org/docs/DeveloperPolicy.html
- GCC: https://gcc.gnu.org/onlinedocs/
- GNU Binutils: https://www.gnu.org/software/binutils/

No third-party C Minor frontend or prebuilt C Minor compiler is
claimed as part of the student implementation.

AI assistance included code-development support, review, diagnostic
fixes, regression-test ideas and documentation drafting, as described
in docs/DEVELOPER_REPORT.md. The student must verify this disclosure
against the institution's academic-integrity policy and add any
additional assistance or reused material before submission.

## SRS version and compatibility

The implementation targets C Minor SRS version 1.0,
dated 9 October 2026. No course-wide amendment is claimed.

LLVM 21.1.8 was tested on Linux x86-64 instead of the SRS
reference version 23.1.3. Compatibility evidence is documented in
docs/TOOLCHAIN_COMPATIBILITY.md. Testing LLVM 23.1.3 itself is
not claimed.
