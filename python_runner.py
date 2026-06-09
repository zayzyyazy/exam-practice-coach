from __future__ import annotations

import contextlib
import io
import traceback
from dataclasses import dataclass


@dataclass
class RunResult:
    ok: bool
    stdout: str
    error: str


SAFE_BUILTINS = {
    "abs": abs,
    "all": all,
    "any": any,
    "bool": bool,
    "dict": dict,
    "enumerate": enumerate,
    "float": float,
    "int": int,
    "len": len,
    "list": list,
    "max": max,
    "min": min,
    "pow": pow,
    "print": print,
    "range": range,
    "round": round,
    "set": set,
    "sorted": sorted,
    "str": str,
    "sum": sum,
    "tuple": tuple,
    "zip": zip,
}


def run_python(code: str) -> RunResult:
    buffer = io.StringIO()
    env = {"__builtins__": SAFE_BUILTINS}
    try:
        with contextlib.redirect_stdout(buffer):
            exec(code, env, {})
        return RunResult(ok=True, stdout=buffer.getvalue(), error="")
    except Exception:
        return RunResult(ok=False, stdout=buffer.getvalue(), error=traceback.format_exc(limit=3))
