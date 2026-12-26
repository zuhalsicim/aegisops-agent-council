from __future__ import annotations

import ast
import difflib
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any


def analyze_python_ast(source: str) -> list[dict[str, Any]]:
    """Real Python AST static security & reliability analyzer (zero LLM hallucination)."""
    findings: list[dict[str, Any]] = []
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        return [{"severity": "CRITICAL", "rule": "SYNTAX_ERROR", "line": exc.lineno or 1, "detail": str(exc)}]

    for node in ast.walk(tree):
        # Detect f-string SQL query construction
        if isinstance(node, ast.JoinedStr):
            joined_txt = "".join(
                v.value for v in node.values if isinstance(v, ast.Constant) and isinstance(v.value, str)
            ).upper()
            if any(kw in joined_txt for kw in ("SELECT ", "DELETE ", "UPDATE ", "INSERT ")):
                findings.append(
                    {
                        "severity": "CRITICAL",
                        "rule": "SQL_INJECTION_FSTRING",
                        "line": getattr(node, "lineno", 1),
                        "detail": "Dynamic SQL built via f-string interpolation instead of parameterized placeholders (?)",
                    }
                )
        # Detect non-constant-time token comparison
        if isinstance(node, ast.Compare):
            seg = ast.unparse(node) if hasattr(ast, "unparse") else ""
            if any(tok in seg.lower() for tok in ("token", "secret", "password", "signature")):
                findings.append(
                    {
                        "severity": "HIGH",
                        "rule": "TIMING_ATTACK_COMPARISON",
                        "line": getattr(node, "lineno", 1),
                        "detail": f"Direct secret comparison `{seg}` vulnerable to timing side-channel; use hmac.compare_digest()",
                    }
                )
        # Detect float annotation on money/amount parameter
        if isinstance(node, ast.arg) and node.arg in {"amount", "price", "balance"}:
            ann = ast.unparse(node.annotation) if node.annotation and hasattr(ast, "unparse") else ""
            if ann == "float":
                findings.append(
                    {
                        "severity": "CRITICAL",
                        "rule": "FLOAT_CURRENCY_PRECISION",
                        "line": getattr(node, "lineno", 1),
                        "detail": f"Monetary parameter `{node.arg}: float` causes binary floating-point rounding drift; use Decimal",
                    }
                )
        # Detect empty record_success / noop handlers
        if isinstance(node, ast.FunctionDef) and len(node.body) == 1 and isinstance(node.body[0], ast.Pass):
            findings.append(
                {
                    "severity": "HIGH",
                    "rule": "NOOP_STATE_HANDLER",
                    "line": node.lineno,
                    "detail": f"Method `{node.name}()` is an empty `pass` stub causing stuck state transitions",
                }
            )
        # Detect append without pruning on self.buckets
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "append":
            if "buckets" in source and "popleft" not in source and "del " not in source:
                findings.append(
                    {
                        "severity": "HIGH",
                        "rule": "UNBOUNDED_STATE_GROWTH",
                        "line": getattr(node, "lineno", 1),
                        "detail": "Unbounded list.append() without TTL eviction causes progressive memory leak / OOM",
                    }
                )
        # Detect dangerous eval/exec
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in {"eval", "exec"}:
            findings.append(
                {
                    "severity": "CRITICAL",
                    "rule": "ARBITRARY_CODE_EXECUTION",
                    "line": getattr(node, "lineno", 1),
                    "detail": f"Unsafe `{node.func.id}()` call detected",
                }
            )

    # Deduplicate by (rule, line)
    seen: set[tuple[str, int]] = set()
    unique: list[dict[str, Any]] = []
    for f in findings:
        key = (f["rule"], f["line"])
        if key not in seen:
            seen.add(key)
            unique.append(f)
    return unique


def run_in_sandbox(code: str, test_script: str, timeout_sec: float = 4.0) -> dict[str, Any]:
    """Execute code + test assertions inside an isolated short-timeout subprocess."""
    combined = code.rstrip() + "\n\n# --- SANDBOX VERIFICATION HARNESS ---\n" + test_script.lstrip() + "\nprint('AEGIS_SANDBOX_PASS')\n"
    t0 = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="aegis_sbx_") as td:
        script_path = Path(td) / "verify_target.py"
        script_path.write_text(combined, encoding="utf-8")
        try:
            proc = subprocess.run(
                [sys.executable, "-I", str(script_path)],
                capture_output=True,
                text=True,
                timeout=timeout_sec,
                cwd=td,
            )
            elapsed = round((time.perf_counter() - t0) * 1000.0, 2)
            passed = proc.returncode == 0 and "AEGIS_SANDBOX_PASS" in proc.stdout
            return {
                "passed": passed,
                "returncode": proc.returncode,
                "stdout": proc.stdout.strip()[-1500:],
                "stderr": proc.stderr.strip()[-1500:],
                "duration_ms": elapsed,
            }
        except subprocess.TimeoutExpired:
            return {
                "passed": False,
                "returncode": -1,
                "stdout": "",
                "stderr": f"Sandbox execution timed out after {timeout_sec}s (possible infinite loop / deadlock)",
                "duration_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }


def make_unified_diff(before: str, after: str, filename: str = "service.py") -> str:
    diff = difflib.unified_diff(
        before.splitlines(keepends=True),
        after.splitlines(keepends=True),
        fromfile=f"a/{filename}",
        tofile=f"b/{filename}",
    )
    return "".join(diff)
