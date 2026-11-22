#!/usr/bin/env python3
"""Run offline tests and, when available, native acceptance checks on WSL/Linux."""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMPILER = ROOT / "cminorcc"
TRACE_EXAMPLE = ROOT / "examples" / "trace_loop_call.cm"
EXAMPLES = sorted((ROOT / "examples").glob("b*.cm")) + [TRACE_EXAMPLE]


def run(argv, *, timeout=30):
    result = subprocess.run([str(x) for x in argv], cwd=ROOT,
                            capture_output=True, text=True, timeout=timeout)
    return result


def main():
    failures = 0
    print("=== TOOL VERSIONS ===", flush=True)
    print(sys.version.splitlines()[0])
    for name in ("llc-21", "llvm-as-21", "opt-21", "gcc"):
        print(f"{name}: {shutil.which(name) or 'not available'}")
    print("=== TEST SUITE ===", flush=True)
    suite = run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-q"], timeout=180)
    print(suite.stdout, suite.stderr, sep="\n", flush=True)
    if suite.returncode:
        failures += 1
    has_native = all(shutil.which(name) for name in ("llc-21", "llvm-as-21", "opt-21", "gcc"))
    if not has_native:
        print("NATIVE CHECK: NOT VERIFIED (LLVM/GCC dependencies missing)")
        return 1 if failures else 3
    print("=== NATIVE ACCEPTANCE ===", flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for example in EXAMPLES:
            stage = folder / example.stem
            asm = stage.with_suffix(".s")
            obj = stage.with_suffix(".o")
            steps = [
                [COMPILER, "--backend=llvm", example, "-o", asm],
                ["gcc", "-c", asm, "-o", obj],
                ["gcc", "-no-pie", obj, "-o", stage],
                [stage],
            ]
            ok = True
            for cmd in steps:
                result = run(cmd)
                if result.returncode:
                    print("FAIL:", example.name, "command", ' '.join(map(str,cmd)), flush=True)
                    print(result.stdout, result.stderr, flush=True)
                    ok = False
                    failures += 1
                    break
            if ok:
                print("PASS:", example.name, "exit 0", flush=True)
        # stage trace evidence from original sample file
        source = TRACE_EXAMPLE
        for flag, name in (("--dump-tokens", "tokens.txt"),
                           ("--dump-ast", "ast.txt"),
                           ("--dump-symbols", "symbols.txt"),
                           ("--dump-ir", "student_ir.txt"),
                           ("--emit-backend-ir", "backend.ll")):
            result = run([COMPILER, flag, source])
            if result.returncode:
                print("TRACE FAIL:", flag, result.stderr)
                failures += 1
            else:
                (ROOT / "build").mkdir(exist_ok=True)
                (ROOT / "build" / name).write_text(result.stdout)
        print("Trace files: build/tokens.txt, ast.txt, symbols.txt, student_ir.txt, backend.ll")
    print("=== RESULT ===", "PASS" if failures == 0 else f"FAIL ({failures} checks)")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
