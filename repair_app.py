"""
repair_app.py -- OPTIONAL: close the loop.  Run the app's tests, send what failed back to the model, re-check.

This is an extra, not part of the final-project assignment. It makes model calls, so it costs a little
money on your own OpenAI key. It never changes the original run: the repaired app goes in a new folder.

  uv run python repair_app.py                                    newest run in output/
  uv run python repair_app.py output/20261203-073218 --prompt team01_project.md
  uv run python repair_app.py output/20261203-073218 --rounds 2 --yes

Each round:
  1. check_app.py runs the app's tests (and, with --prompt, the example commands in the prompt)
  2. if everything passes, it stops
  3. otherwise it sends the model: the project prompt, every current file, and the real failure output,
     and asks for corrected complete files
  4. the corrected files are saved to  output/<run>-repaired/app/  and step 1 runs again

It stops when the checks pass, after --rounds rounds (1 to 3, default 1), or if the model returns no code.
A round is one model call with the whole app in it: a few cents on a cheap model.

Safety: like check_app.py, this runs model-written code, in a throwaway folder with your keys removed from
the environment. It cannot stop that code from using the network or your files.
"""
import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import check_app as ca
import prompt_router as pr

REPAIR_SYSTEM = """\
You are a careful software engineer repairing generated code. You are given a project prompt (the \
requirements), the current source files, and the real output from running them: test failures, import \
errors, or example commands that failed. You cannot run anything yourself.

Fix the causes of the failures with the smallest changes that satisfy the project prompt. Rules:
- Change only what the failures require. Do not add features, files or dependencies the prompt does not ask for.
- If a test and the project prompt disagree, the project prompt is correct; change the test or the code to match it.
- Return the COMPLETE contents of every file you change, each in its own fenced python block whose first line is a \
comment with the file name, for example `# storage.py`. Do not return files you did not change.
- After the code, add a short list: what you changed, and what you could not fix or could not verify. Do not claim \
tests pass; you did not run them."""


def worst(rows):
    levels = [r[0] for r in rows]
    return "FAIL" if "FAIL" in levels else "WARN" if "WARN" in levels else "PASS"


def full_test_output(app_dir, limit=6000):
    """The tail of a real pytest run in a throwaway copy, with short tracebacks."""
    with tempfile.TemporaryDirectory(prefix="repair_app_") as tmp:
        for p in Path(app_dir).glob("*.py"):
            shutil.copy2(p, Path(tmp) / p.name)
        try:
            r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=short"],
                               cwd=tmp, env=ca.clean_env(), capture_output=True, text=True, timeout=ca.TEST_TIMEOUT)
            out = (r.stdout or "") + (r.stderr or "")
        except subprocess.TimeoutExpired:
            out = f"pytest took longer than {ca.TEST_TIMEOUT}s and was stopped."
    return out[-limit:]


def build_request(prompt_text, app_dir, rows, test_output):
    parts = ["## Project prompt (the requirements)\n", prompt_text.strip(), "\n\n## Current files\n"]
    for p in sorted(Path(app_dir).glob("*.py")):
        parts.append(f"### {p.name}\n```python\n{p.read_text(encoding='utf-8').rstrip()}\n```\n")
    parts.append("\n## What failed\n")
    parts += [f"- [{lvl}] {name}: {detail}" for lvl, name, detail in rows if lvl != "PASS"]
    if test_output.strip():
        parts.append("\n### pytest output (tail)\n```text\n" + test_output.strip() + "\n```")
    parts.append("\nReturn the corrected complete files.")
    return "\n".join(parts)


def apply_reply(reply, source_app, target_app):
    """Copy source_app to target_app, then write the files in the reply over it. Returns changed names."""
    target_app = Path(target_app)
    if Path(source_app).resolve() != target_app.resolve():        # later rounds edit the repaired copy in place
        if target_app.exists():
            shutil.rmtree(target_app)
        shutil.copytree(source_app, target_app, ignore=shutil.ignore_patterns("__pycache__"))
    changed = []
    for name, code in pr.extract_code_files(reply).items():
        if not name.endswith(".py"):
            continue
        (target_app / name).write_text(code, encoding="utf-8")
        changed.append(name)
    return changed


def summarize(rows):
    return {name.split(":")[0]: (lvl, detail) for lvl, name, detail in rows}.get("Tests", ("?", "no test result"))[1]


def repair(run_dir, prompt_path=None, rounds=1, assume_yes=False, out_root=None, ask=input):
    """Returns (exit code, folder with the repaired app or None)."""
    run_dir = Path(run_dir)
    out_root = Path(out_root) if out_root else run_dir.parent
    prompt_text = Path(prompt_path).read_text(encoding="utf-8") if prompt_path else ""
    current = run_dir / "app"
    rows = ca.run_checks(current, prompt_path)
    before = summarize(rows)
    print(f"Before: {before}")
    if worst(rows) != "FAIL":
        print("Nothing to repair: the checks pass.")
        return 0, None

    target = out_root / f"{run_dir.name}-repaired"
    target.mkdir(parents=True, exist_ok=True)
    pr._calls.clear()
    for n in range(1, rounds + 1):
        request = build_request(prompt_text or "(no project prompt was supplied)", current, rows, full_test_output(current))
        limit = pr.INPUT_TOKEN_BUDGET * pr.CHARS_PER_TOKEN
        if len(request) > limit:
            print(f"The request is {len(request):,} characters, over the model's {limit:,}-character budget. "
                  f"Stopping before spending anything. A shorter project prompt or smaller app would fit.")
            return 1, None
        print(f"\nRound {n} of {rounds}: one model call, about {len(request) // pr.CHARS_PER_TOKEN:,} tokens in "
              f"on {pr.MODEL}.")
        if not assume_yes and ask("Send it? [y/N] ").strip().lower() not in ("y", "yes"):
            print("Stopped. Nothing was sent.")
            return 1, None
        try:
            reply = pr.call_model(REPAIR_SYSTEM, request)
        except pr.ModelCallError as e:
            print(f"\n[stop] {e}")
            return 1, None
        (target / f"repair_reply_{n}.md").write_text(reply, encoding="utf-8")
        changed = apply_reply(reply, current, target / "app")
        if not changed:
            print("The model returned no python files, so nothing changed. See repair_reply_%d.md." % n)
            return 1, target
        current = target / "app"
        rows = ca.run_checks(current, prompt_path)
        print(f"Changed: {', '.join(changed)}\nAfter round {n}: {summarize(rows)}")
        if worst(rows) != "FAIL":
            break
    totals = pr.usage_report()
    pr.print_usage(totals)
    try:
        import json
        (target / "usage.json").write_text(json.dumps(totals, indent=2), encoding="utf-8")
    except OSError:
        pass
    print(f"\nBefore: {before}\nAfter:  {summarize(rows)}\nRepaired app: {target / 'app'}")
    for lvl, name, detail in rows:
        if lvl == "FAIL":
            print(f"  still failing: {name}: {detail[:160]}")
    return (0 if worst(rows) != "FAIL" else 1), target


def main(argv=None):
    ap = argparse.ArgumentParser(description="Optional: send failing tests back to the model and re-check.")
    ap.add_argument("run", nargs="?", help="a run folder in output/ (default: the newest)")
    ap.add_argument("--prompt", help="the team's prompt (recommended: the model needs the requirements)")
    ap.add_argument("--rounds", type=int, choices=[1, 2, 3], default=1, help="repair rounds, 1 to 3 (default 1)")
    ap.add_argument("--yes", action="store_true", help="do not ask before each model call")
    args = ap.parse_args(argv)
    run = Path(args.run) if args.run else ca.latest_run(ca.HERE / "output")
    if not run or not (run / "app").is_dir():
        print("No run folder with an app/ folder was found. Run prompt_router.py first, or name the folder.")
        return 2
    if not args.prompt:
        print("Tip: add --prompt team01_project.md so the model can see the requirements.\n")
    code, _ = repair(run, args.prompt, args.rounds, args.yes)
    return code


if __name__ == "__main__":
    sys.exit(main())
