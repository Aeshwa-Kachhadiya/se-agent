"""
check_submission.py -- will this student prompt run as intended?  (No model calls. No cost.)

Run it on each submission BEFORE you pay for a run:

  uv run python check_submission.py team03_project.md
  uv run python check_submission.py team*_project.md        several files, one summary table

It uses the router's own code to do what a real run would do, up to the point of
calling the model, and reports PASS / WARN / FAIL for each check:

  - the file name, encoding, and the eight required sections
  - how long the prompt is (the router warns above 4,000 characters)
  - secrets (API keys, passwords) and personal data (emails, phone numbers)
  - all four engineering prompts are named
  - technology the router can actually save as files (html, css, js, py; flat layout)
  - every agent in prompts/ really receives the team's text, and has room for earlier work
  - the estimated cost, from cost_estimate.py, for the model in your .env

A FAIL means do not run. A WARN means look, then decide. It cannot tell you whether the
model will write a good app; only a real run can. It can tell you the run will be fed
the right text, within limits, and will not cost more than you expect.
"""
import argparse
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
for _key in ("OPENAI_API_KEY", "GROQ_API_KEY"):          # never used: this script makes no model calls
    os.environ.setdefault(_key, "preflight-never-sent")
sys.path.insert(0, str(HERE))

import cost_estimate as ce          # noqa: E402
import prompt_router as pr          # noqa: E402


def _no_model(*args, **kwargs):
    raise RuntimeError("check_submission must never call the model")



NAME_RE = re.compile(r"^team\d{2}_project\.md$")
SECRET_RES = [
    (re.compile(r"sk-[A-Za-z0-9_-]{16,}"), "looks like an OpenAI-style API key"),
    (re.compile(r"gsk_[A-Za-z0-9]{16,}"), "looks like a Groq API key"),
    (re.compile(r"AKIA[0-9A-Z]{16}"), "looks like an AWS access key"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "contains a private key"),
    (re.compile(r"(?i)\b(api[_-]?key|secret|password|passwd|token)\b\s*[:=]\s*['\"]?[^\s'\"<>\[\]{}]{6,}"),
     "has a key, password or token with a value"),
]
PII_RES = [
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "an email address"),
    (re.compile(r"\b\d{3}[-.\s]\d{3}[-.\s]\d{4}\b"), "a phone number"),
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "something shaped like a Social Security number"),
]
# Languages and tools the router will not turn into files (it saves html, css, js, py blocks only).
NOT_SAVED = re.compile(r"\b(java|typescript|c#|c\+\+|golang|rust|php|ruby|kotlin|swift|dart|scala|"
                       r"react|angular|vue|next\.js|svelte|spring|django|flask|dotnet|\.net)\b", re.I)
FOLDER_PATH = re.compile(r"(?<![\w/])(?:src|tests?|lib|app|static|templates|public|utils)/[\w./-]+")


class Report:
    def __init__(self):
        self.rows = []                      # (level, check, detail)

    def add(self, level, check, detail=""):
        self.rows.append((level, check, detail))

    def worst(self):
        levels = [r[0] for r in self.rows]
        return "FAIL" if "FAIL" in levels else "WARN" if "WARN" in levels else "PASS"


def check_file(path, prompts_dir=None, max_typical=0.50):
    real = pr.call_model
    pr.call_model = _no_model            # belt and braces: no model call can happen during a check
    try:
        return _check(path, prompts_dir, max_typical)
    finally:
        pr.call_model = real


def _check(path, prompts_dir, max_typical):
    r = Report()
    path = Path(path)
    prompts_dir = Path(prompts_dir) if prompts_dir else pr.PROMPTS_DIR

    # --- the file itself -------------------------------------------------------------
    if NAME_RE.match(path.name):
        r.add("PASS", "File name", path.name)
    else:
        r.add("WARN", "File name", f"{path.name} does not match teamXX_project.md (for example team03_project.md)")
    try:
        text = path.read_text(encoding="utf-8").strip()
    except (OSError, UnicodeDecodeError) as e:
        r.add("FAIL", "Readable", f"could not read the file as UTF-8 text: {e}")
        return r
    if not text:
        r.add("FAIL", "Readable", "the file is empty")
        return r
    r.add("PASS", "Readable", f"{len(text):,} characters")

    # --- eight sections ---------------------------------------------------------------
    sections = pr.split_sections(text)
    missing = [n for n in pr.CANONICAL_SECTIONS if n not in sections]
    if missing:
        r.add("FAIL", "Eight sections", "missing: " + ", ".join(missing))
    else:
        thin = [n for n in pr.CANONICAL_SECTIONS if len(sections[n]) < 40]
        r.add("WARN" if thin else "PASS", "Eight sections",
              ("all present, but nearly empty: " + ", ".join(thin)) if thin else "all eight present")

    # --- length -----------------------------------------------------------------------
    n = len(text)
    if n > pr.BRIEF_WARN_CHARS * 4:
        r.add("WARN", "Length", f"{n:,} characters is unusually long (the router warns above {pr.BRIEF_WARN_CHARS:,})")
    elif n > pr.BRIEF_WARN_CHARS:
        r.add("WARN", "Length", f"{n:,} characters; the router will print its {pr.BRIEF_WARN_CHARS:,}-character warning (it is only a warning)")
    else:
        r.add("PASS", "Length", f"{n:,} characters, under the {pr.BRIEF_WARN_CHARS:,} warning")

    # --- secrets and personal data ----------------------------------------------------
    leaks = [why for rx, why in SECRET_RES if rx.search(text)]
    r.add("FAIL" if leaks else "PASS", "Secrets", "; ".join(leaks) if leaks else "none found")
    pii = [why for rx, why in PII_RES if rx.search(text)]
    r.add("WARN" if pii else "PASS", "Personal data", ("contains " + ", ".join(pii)) if pii else "none found")

    # --- the four engineering prompts are named ---------------------------------------
    files = sorted(p.name for p in prompts_dir.glob("*.md"))
    absent = [f for f in files if f.lower() not in text.lower()]
    if not files:
        r.add("FAIL", "Names the prompts", f"no .md files in {prompts_dir}")
    elif absent:
        r.add("WARN", "Names the prompts", "does not mention: " + ", ".join(absent))
    else:
        r.add("PASS", "Names the prompts", f"all {len(files)} named")

    # --- will the output be saved as files ---------------------------------------------
    odd = sorted({m.group(0) for m in NOT_SAVED.finditer(text)})
    r.add("WARN" if odd else "PASS", "Saveable technology",
          ("mentions " + ", ".join(odd) + "; the router saves only html, css, js and py code blocks") if odd
          else "no unsupported technology mentioned")
    folders = sorted(set(FOLDER_PATH.findall(text)))[:4]
    r.add("WARN" if folders else "PASS", "Flat file layout",
          ("mentions folders (" + ", ".join(folders) + "); the router saves bare file names, no folders") if folders
          else "no folder paths mentioned")
    out_text = sections.get("Output Format", "")
    if re.search(r"(?i)fence|code block|filename|file name", out_text):
        r.add("PASS", "Asks for labeled code files", "Output Format mentions code blocks or file names")
    else:
        r.add("WARN", "Asks for labeled code files",
              "Output Format does not ask for fenced code blocks with file names, so code may not be saved")

    # --- does every agent receive the team's text, with room for earlier work? ---------
    if not missing:
        agents = pr.discover_agents(prompts_dir)
        for aid, a in sorted(agents.items()):
            core = pr.extract_core_sections(a.raw, source_filename=a.path.name)
            filled = pr.fill_placeholders(core, text)
            slot = pr.takes_project_description(core) if hasattr(pr, "takes_project_description") else (text in filled)
            if text in filled:
                how = "in its prompt"
            elif hasattr(pr, "takes_project_description") and not slot:
                how = "with its request"
            else:
                how = None
            lead_len = 0 if how != "with its request" else len(text) + 24
            room = (pr.INPUT_TOKEN_BUDGET * pr.CHARS_PER_TOKEN - len(filled) - lead_len
                    - len("Proceed with the task as specified above.\n\n" + pr.ENVIRONMENT_NOTE) - 300)
            per_output = room // 3                                 # the last agent sees ~3 earlier outputs
            if how is None:
                r.add("FAIL", f"Agent {aid}",
                      "never receives the team's text (update prompt_router.py to the version that handles this)")
            elif per_output < 1500:
                r.add("WARN", f"Agent {aid}", f"gets the text {how}, but leaves almost no room for earlier work")
            else:
                r.add("PASS", f"Agent {aid}", f"gets the text {how}; room for earlier work: about {per_output:,} characters each")

        # --- cost --------------------------------------------------------------------
        try:
            prices = ce.load_prices()
            prompt_chars = [len(p.read_text(encoding="utf-8")) for p in sorted(prompts_dir.glob("*.md"))]
            entry = ce.find_price(prices, pr.MODEL, pr.PROFILE.get("price_key"))
            lines = []
            for label, steps, scale in ce.SCENARIOS:
                est = ce.estimate(prompt_chars, len(text), steps, reply_tokens=int(ce.AGENT_REPLY_TOKENS * scale))
                cost = ce.dollars(est["input"], est["output"], entry.get("input_per_m"), entry.get("output_per_m")) if entry else None
                lines.append((label, est["total"], cost))
            typ = next(c for l, t, c in lines if l == "Typical")
            summary = "; ".join(f"{l} {t:,} tokens {ce.money(c)}" for l, t, c in lines)
            detail = f"{pr.MODEL}: {summary}"
            if entry is None:
                r.add("WARN", "Estimated cost", f"no price for {pr.MODEL} in prices.json. " + summary)
            elif typ is not None and typ > max_typical:
                r.add("WARN", "Estimated cost", f"typical run is above ${max_typical:.2f}. " + detail)
            else:
                r.add("PASS", "Estimated cost", detail)
            heavy = lines[-1][2]
            if heavy is not None and heavy >= pr.MAX_COST_USD:
                r.add("WARN", "Spending guard",
                      f"a heavy run (about {ce.money(heavy)}) would reach the ${pr.MAX_COST_USD:.2f} guard and stop early")
        except (OSError, ValueError) as e:
            r.add("WARN", "Estimated cost", f"could not estimate: {e}")
    return r


def print_report(path, r):
    print(f"\n=== {Path(path).name}: {r.worst()}")
    for level, check, detail in r.rows:
        print(f"  [{level}] {check}" + (f": {detail}" if detail else ""))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Check student project prompts before paying for a run.")
    ap.add_argument("files", nargs="+", help="student prompt files, for example team03_project.md")
    ap.add_argument("--prompts", default=None, help="folder of engineering prompts (default: prompts/)")
    ap.add_argument("--max-typical", type=float, default=0.50,
                    help="warn if a typical run would cost more than this many dollars (default 0.50)")
    args = ap.parse_args(argv)
    results = []
    for f in args.files:
        r = check_file(f, args.prompts, args.max_typical)
        print_report(f, r)
        results.append((f, r))
    if len(results) > 1:
        print("\nSUMMARY")
        for f, r in results:
            print(f"  {r.worst():<5} {Path(f).name}")
    return 1 if any(r.worst() == "FAIL" for _, r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
