#!/usr/bin/env python3
import os
import sys
import pathlib

OK = "✅"
WARN = "⚠️"
ERR = "❌"

REQUIRED_ENV = [
    "OPENAI_API_KEY",
]

REQUIRED_IMPORTS = [
    ("openai", "OpenAI SDK"),
    ("agno", "Agno framework"),
    ("lancedb", "LanceDB"),
]

TMP_DIRS = [
    pathlib.Path("tmp"),
    pathlib.Path("tmp/lancedb"),
]
TMP_FILES = [
    pathlib.Path("tmp/agents.db"),
    pathlib.Path("tmp/workflow.db"),
]


def check_env_vars():
    print("\nEnvironment variables:")
    all_ok = True
    for var in REQUIRED_ENV:
        if os.getenv(var):
            print(f"  {OK} {var} is set")
        else:
            print(f"  {ERR} {var} is NOT set")
            all_ok = False
    return all_ok


def check_imports():
    print("\nPython dependencies:")
    all_ok = True
    for mod, desc in REQUIRED_IMPORTS:
        try:
            __import__(mod)
            print(f"  {OK} {desc} (`{mod}`) import ok")
        except Exception as e:
            print(f"  {ERR} {desc} (`{mod}`) import failed: {e}")
            all_ok = False
    return all_ok


def ensure_tmp_paths():
    print("\nData paths:")
    all_ok = True
    for d in TMP_DIRS:
        try:
            d.mkdir(parents=True, exist_ok=True)
            test_file = d / ".write_test"
            test_file.write_text("ok")
            test_file.unlink(missing_ok=True)
            print(f"  {OK} directory `{d}` writable")
        except Exception as e:
            print(f"  {ERR} directory `{d}` not writable: {e}")
            all_ok = False
    for f in TMP_FILES:
        try:
            f.parent.mkdir(parents=True, exist_ok=True)
            if not f.exists():
                f.touch()
            # try writing
            with open(f, "a") as fh:
                fh.write("")
            print(f"  {OK} file `{f}` accessible")
        except Exception as e:
            print(f"  {ERR} file `{f}` not accessible: {e}")
            all_ok = False
    return all_ok


def check_venv():
    print("\nVirtual environment:")
    venv = os.getenv("VIRTUAL_ENV")
    if venv:
        print(f"  {OK} active venv: {venv}")
        return True
    else:
        print(f"  {WARN} no active venv detected (recommended: `.venvs/agno`)\n")
        return False


def main():
    print("Setup checker for agno_assignment_marking")
    v_ok = check_venv()
    e_ok = check_env_vars()
    i_ok = check_imports()
    p_ok = ensure_tmp_paths()

    all_ok = e_ok and i_ok and p_ok
    print("\nSummary:")
    if all_ok:
        print(f"  {OK} setup looks good. You can run the scripts.")
        code = 0
    else:
        print(f"  {ERR} setup incomplete. Fix issues above and retry.")
        code = 1

    # Recommend commands if not in venv
    if not v_ok:
        print("\nTip: activate venv")
        print("  source .venvs/agno/bin/activate")

    sys.exit(code)


if __name__ == "__main__":
    main()
