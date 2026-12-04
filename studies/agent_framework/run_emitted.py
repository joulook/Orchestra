"""Runs emitted Agent Framework tests without pytest (the pinned environment has none): each test_*.py in a directory is
imported with a minimal stand-in for pytest.mark.asyncio and its async test function is awaited.

    python run_emitted.py <dir>"""
import asyncio
import importlib.util
import os
import sys
import traceback
import types


def main():
    """Runs every emitted test in the directory and prints one line per test."""
    stub = types.ModuleType("pytest")
    stub.mark = types.SimpleNamespace(asyncio=lambda f: f)
    sys.modules["pytest"] = stub
    d = sys.argv[1]
    for fn in sorted(os.listdir(d)):
        if not (fn.startswith("test_") and fn.endswith(".py")):
            continue
        spec = importlib.util.spec_from_file_location(fn[:-3], os.path.join(d, fn))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for name in dir(mod):
            if name.startswith("test_"):
                try:
                    asyncio.run(getattr(mod, name)())
                    print(f"PASSED {fn}::{name}")
                except AssertionError as e:
                    print(f"FAILED {fn}::{name}: {str(e)[:300]}")
                except Exception:  # noqa: BLE001
                    print(f"ERROR {fn}::{name}: {traceback.format_exc(limit=1)[-300:]}")


if __name__ == "__main__":
    main()
