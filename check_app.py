"""
check_app.py -- does the app a run produced actually work?  (No model calls. No cost.)

After a run, point it at the run folder (or leave the folder off to use the newest one):

  uv run python check_app.py                                   newest run in output/
  uv run python check_app.py output/20261203-073218
  uv run python check_app.py output/20261203-073218 --prompt team01_project.md

It copies the saved app/ files into a temporary folder, so nothing in your project changes, and then:

  1. compiles every .py file (syntax errors)
  2. checks that each file the code imports from the project actually exists
  3. runs the app's own tests with pytest and counts passes and failures
  4. with --prompt, runs the example commands the team wrote, such as
     `python compass.py --offline init thesis --interest "x"`, and reports whether they run

This gives you execution evidence: what really ran, as opposed to what the agents said.

Safety: this runs code that a model wrote. It runs in a throwaway folder, with your API keys and
tokens removed from the environment, and with time limits. It does not stop that code from using the
network or your files, so run it on your own machine only for work you are comfortable testing.
"""
import argparse
import ast
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
TEST_TIMEOUT = 180
COMMAND_TIMEOUT = 30
SECRET_ENV = re.compile(r"KEY|TOKEN|SECRET|PASSWORD|PASSWD|CREDENTIAL|AUTH", re.I)
DEMO_RE = re.compile(r"`(python3? +\w+\.py[^`\n]*)`")
SHELL_CHARS = set(";|&<>$")


def latest_run(output_dir):
    runs = sorted(p for p in Path(output_dir).glob("*") if (p / "app").is_dir())
    return runs[-1] if runs else None


def clean_env():
    env = {k: v for k, v in os.environ.items() if not SECRET_ENV.search(k)}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def local_imports(path, local_names):
    """Top-level imports that are neither installed, nor standard library, nor a file in the project."""
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except (SyntaxError, UnicodeDecodeError):
        return set()
    wanted = set()
    # Only imports at the top of the file: they run when the file loads. An import inside a
    # function (a lazy import of an optional library) only matters if that code path runs.
    for node in tree.body:
        if isinstance(node, ast.Import):
            wanted |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            wanted.add(node.module.split(".")[0])
    stdlib = getattr(sys, "stdlib_module_names", set())
    # a name is "missing from the project" only if it is not stdlib, not installed, and not a file here
    import importlib.util
    missing = set()
    for name in wanted:
        if name in local_names or name in stdlib or name in ("pytest", "_pytest"):
            continue
        try:
            if importlib.util.find_spec(name) is None:
                missing.add(name)
        except (ImportError, ValueError):
            missing.add(name)
    return missing


def demo_commands(prompt_path):
    """Example commands from the team's prompt: `python something.py ...`, one run each."""
    text = Path(prompt_path).read_text(encoding="utf-8")
    seen, out = set(), []
    for m in DEMO_RE.finditer(text):
        cmd = m.group(1).strip()
        if cmd in seen or any(c in SHELL_CHARS for c in cmd):
            continue
        if re.search(r"<[^>]+>|\.\.\.|\bpytest\b", cmd):         # placeholders or the test command
            continue
        seen.add(cmd)
        out.append(cmd)
    return out


def run_checks(app_dir, prompt=None):
    """Returns a list of (level, name, detail). Levels: PASS, WARN, FAIL."""
    rows = []
    app_dir = Path(app_dir)
    py_files = sorted(app_dir.glob("*.py"))
    if not py_files:
        return [("FAIL", "Code files", f"no .py files in {app_dir}")]
    rows.append(("PASS", "Code files", f"{len(py_files)} files: " + ", ".join(p.name for p in py_files)))

    with tempfile.TemporaryDirectory(prefix="check_app_") as tmp:
        work = Path(tmp)
        for p in py_files:
            shutil.copy2(p, work / p.name)
        names = {p.stem for p in py_files}
        env = clean_env()

        bad = []
        for p in sorted(work.glob("*.py")):
            try:
                compile(p.read_text(encoding="utf-8"), p.name, "exec")
            except (SyntaxError, UnicodeDecodeError, ValueError) as e:
                bad.append(f"{p.name}: {e}")
        rows.append(("FAIL" if bad else "PASS", "Syntax", "; ".join(bad) if bad else "every file compiles"))

        missing = {}
        for p in sorted(work.glob("*.py")):
            m = local_imports(p, names)
            if m:
                missing[p.name] = sorted(m)
        if missing:
            rows.append(("FAIL", "Imports", "; ".join(f"{f} needs {', '.join(ms)} (not in the project)"
                                                   for f, ms in missing.items())))
        else:
            rows.append(("PASS", "Imports", "every imported project file exists"))

        tests = sorted(work.glob("test_*.py"))
        if not tests:
            rows.append(("FAIL", "Tests", "no test_*.py files were produced"))
        else:
            try:
                r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                                    "--tb=line"],
                                   cwd=work, env=env, capture_output=True, text=True, timeout=TEST_TIMEOUT)
                out = (r.stdout or "") + (r.stderr or "")
                summary = next((l for l in reversed(out.splitlines())
                                if re.search(r"\b(passed|failed|error|errors|no tests ran)\b", l)), "no summary line")
                failed = [l.strip() for l in out.splitlines() if l.startswith(("FAILED", "ERROR"))]
                if "No module named pytest" in out:
                    rows.append(("WARN", "Tests", "pytest is not installed here (uv run python check_app.py adds it)"))
                elif r.returncode == 0:
                    rows.append(("PASS", "Tests", summary.strip("= ")))
                else:
                    detail = summary.strip("= ")
                    if failed:
                        detail += " | " + " ; ".join(f[:140] for f in failed[:6]) + (" ; ..." if len(failed) > 6 else "")
                    rows.append(("FAIL", "Tests", detail))
            except subprocess.TimeoutExpired:
                rows.append(("FAIL", "Tests", f"pytest took longer than {TEST_TIMEOUT}s and was stopped"))

        if prompt:
            cmds = demo_commands(prompt)
            if not cmds:
                rows.append(("WARN", "Example commands", "the prompt has no `python file.py ...` example to run"))
            for cmd in cmds:
                try:
                    argv = shlex.split(cmd)
                except ValueError:
                    continue
                if not (work / argv[1]).exists():
                    rows.append(("FAIL", f"Example: {cmd}", f"{argv[1]} was not produced"))
                    continue
                argv[0] = sys.executable
                try:
                    r = subprocess.run(argv, cwd=work, env=env, capture_output=True, text=True,
                                       timeout=COMMAND_TIMEOUT, input="")
                    if r.returncode == 0:
                        first = (r.stdout.strip().splitlines() or ["(no output)"])[0][:100]
                        rows.append(("PASS", f"Example: {cmd}", f"exit 0; first line: {first}"))
                    else:
                        err = (r.stderr.strip().splitlines() or r.stdout.strip().splitlines() or ["(no message)"])[-1][:140]
                        rows.append(("FAIL", f"Example: {cmd}", f"exit {r.returncode}; {err}"))
                except subprocess.TimeoutExpired:
                    rows.append(("FAIL", f"Example: {cmd}", f"no result after {COMMAND_TIMEOUT}s"))
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description="Check whether the app from a run works.")
    ap.add_argument("run", nargs="?", help="a run folder in output/ (default: the newest)")
    ap.add_argument("--prompt", help="the team's prompt, to run the example commands in it")
    ap.add_argument("--save", action="store_true", help="also save the report in the run folder as app_check.txt")
    args = ap.parse_args(argv)

    run = Path(args.run) if args.run else latest_run(HERE / "output")
    if not run or not (run / "app").is_dir():
        print("No run folder with an app/ folder was found. Run prompt_router.py first, or name the folder.")
        return 2
    rows = run_checks(run / "app", args.prompt)
    worst = "FAIL" if any(r[0] == "FAIL" for r in rows) else "WARN" if any(r[0] == "WARN" for r in rows) else "PASS"
    lines = [f"=== {run.name}: {worst}"] + [f"  [{l}] {n}: {d}" for l, n, d in rows]
    print("\n".join(lines))
    if args.save:
        (run / "app_check.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"\nSaved {run / 'app_check.txt'}")
    return 1 if worst == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main())
