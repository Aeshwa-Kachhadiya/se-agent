"""
review_prompt.py -- a detailed pre-run review of a team's project prompt.  (No model calls. No cost.)

Run it when a team submits teamXX_project.md, BEFORE the paid run. Teams can run it too, to find
and fix problems before they submit.

  uv run python review_prompt.py team03_project.md
  uv run python review_prompt.py team03_project.md --save        also writes team03_project_review.md

It reads the prompt the way the final-project rubric (Section 12) does, and reports:

  - STRENGTHS: what the prompt already does well, with evidence taken from the prompt itself
  - one review per rubric category: how much evidence the prompt contains, what was found,
    and what would strengthen it
  - problems to fix before a run: cross-reference errors, contradictions, leftover placeholders,
    command-line details a program is likely to get wrong
  - the mechanical checks from check_submission.py and an estimated cost on every priced model

It does NOT grade. It looks for signs, in the text, of what each rubric category asks for. A prompt
can mention a topic without handling it well, and it can handle a topic in words this script does not
look for. Use it to find gaps and give feedback; the instructor decides the grade, from what the prompt
says and from what a run actually produces.
"""
import argparse
import re
import sys
from collections import Counter
from pathlib import Path

import check_submission as cs          # also prepares the router and cost modules safely
import cost_estimate as ce
import prompt_router as pr

RID = re.compile(r"\bR(\d{1,3})\b")
RANGE = re.compile(r"\bR(\d{1,3})\s*[–—-]\s*R?(\d{1,3})\b")
DEF_LINE = re.compile(r"^\s*(?:[-*]\s*)?\**R(\d{1,3})\b", re.M)
CHAPTERS = [("ch05", "Chapter 5 — System Modeling", 10), ("ch06", "Chapter 6 — Architectural Design", 10),
            ("ch07", "Chapter 7 — Design and Implementation", 10), ("ch08", "Chapter 8 — Software Testing", 10)]


def has(rx, text):
    return re.search(rx, text, re.I) is not None


def count(rx, text):
    return len(re.findall(rx, text, re.I))


# ---------------------------------------------------------------------------------------------
def requirement_ids(text, sections):
    """(defined ids, referenced ids). A range such as R26-R28 refers to every id in it."""
    req = sections.get("Requirements", "")
    defined = {int(m.group(1)) for m in DEF_LINE.finditer(req)}
    referenced = set()
    for m in RANGE.finditer(text):
        a, b = int(m.group(1)), int(m.group(2))
        if a <= b <= a + 60:
            referenced |= set(range(a, b + 1))
    referenced |= {int(m.group(1)) for m in RID.finditer(text)}
    return defined, referenced


def referenced_outside_definitions(text, defined):
    stripped = DEF_LINE.sub("", text)                    # drop the leading id of each definition line
    ids = set()
    for m in RANGE.finditer(stripped):
        a, b = int(m.group(1)), int(m.group(2))
        if a <= b <= a + 60:
            ids |= set(range(a, b + 1))
    ids |= {int(m.group(1)) for m in RID.finditer(stripped)}
    return ids


def chapter_text(process, filename):
    """The part of the Process section about one prompt file: from its name to the next bullet."""
    stem = filename.rsplit(".", 1)[0]
    m = re.search(re.escape(stem), process, re.I)
    if not m:
        return ""
    start = process.rfind("\n", 0, m.start()) + 1
    nxt = re.search(r"\n\s*[-*]\s+\**\w", process[m.end():])
    return process[start:m.end() + nxt.start()] if nxt else process[start:]


def rate(signals):
    """signals: list of (found, good, fix). Returns (level, found list, fix list)."""
    n = len(signals)
    found = [g for ok, g, f in signals if ok]
    fixes = [f for ok, g, f in signals if not ok]
    share = len(found) / n if n else 0
    level = "Strong" if share >= 0.85 else "Moderate" if share >= 0.6 else "Thin" if share >= 0.3 else "Missing"
    return level, found, fixes


def example_commands(text):
    return [m.group(1).strip() for m in re.finditer(r"`(python3? +\w+\.py[^`\n]*)`", text)]


def options_before_subcommand(cmd):
    """Options that appear before the subcommand in an example, such as --offline in
    `python app.py --offline init x`."""
    toks = cmd.split()[2:]
    opts = []
    for t in toks:
        if t.startswith("--"):
            opts.append(t.split("=")[0])
        else:
            break
    return opts


# ---------------------------------------------------------------------------------------------
def review(text, prompts_dir=None):
    """Returns a dict with strengths, categories, problems and notes."""
    prompts_dir = Path(prompts_dir) if prompts_dir else pr.PROMPTS_DIR
    sections = pr.split_sections(text)
    ctx, task, req = (sections.get(k, "") for k in ("Context", "Task/Objective", "Requirements"))
    cons, proc, outf, ver = (sections.get(k, "") for k in ("Constraints", "Process", "Output Format", "Verification"))
    role = sections.get("Role", "")
    files = sorted(p.name for p in prompts_dir.glob("*.md"))
    defined, referenced = requirement_ids(text, sections)
    outside = referenced_outside_definitions(text, defined)
    cats, problems, notes = [], [], []

    # ---- 1. format and compatibility -------------------------------------------------------
    missing = [n for n in pr.CANONICAL_SECTIONS if n not in sections]
    thin = [n for n in pr.CANONICAL_SECTIONS if n in sections and len(sections[n]) < 80]
    named = [f for f in files if f.lower() in text.lower()]
    sig = [
        (not missing, "All eight required sections are present and in the standard order.",
         "Missing sections: " + ", ".join(missing)),
        (not thin, "Every section has real content.", "Nearly empty sections: " + ", ".join(thin)),
        (not has(r"https?://|\battached\b|\bsee (the )?(docs?|file|link)\b", text),
         "The prompt is self-contained: it points to no outside links or attachments.",
         "It points to outside material (a link or attachment). Agents cannot open it; put what they need in the prompt."),
        (not has(r"\{\{|\bTBD\b|lorem ipsum|paste (it )?here|\[PROJECT_", text),
         "No leftover template text or placeholders.", "Leftover template text or placeholders remain."),
        (len(named) == len(files) and files, f"It names all {len(files)} engineering prompts by file name.",
         "It does not name: " + ", ".join(f for f in files if f not in named)),
        (has(r"fence|code block|```", outf) and has(r"file ?name|first line", outf),
         "The Output Format asks for fenced code blocks labeled with file names, which is what the router saves.",
         "The Output Format should ask for each code file in its own fenced block with the file name on the first line."),
    ]
    cats.append(("Structured prompt format and compatibility", 10, *rate(sig)))

    # ---- 2. context and objectives ---------------------------------------------------------
    sig = [
        (has(r"\bproblem\b|struggl|difficult|often|scattered|currently|no way|pain", ctx),
         "It states the problem the application solves.", "State the problem in the Context, in one or two sentences."),
        (has(r"\b(users?|students?|teachers?|customers?|staff|clients?|audience|persona)\b", ctx),
         "It identifies who the users are.", "Say who the users are and what they need."),
        (has(r"per (day|week|semester|month)|laptop|phone|offline|screen reader|windows|few times", ctx),
         "It describes how and where the app is used (frequency, device, or accessibility).",
         "Describe usage: how often, on what device, and any accessibility needs."),
        (has(r"boundar|in scope|out of scope|\bno (server|database|accounts?|web)|not in scope|exclude", ctx + cons),
         "It sets system boundaries and says what is out of scope.", "State what is in scope and what is out of scope."),
        (has(r"approved|data sources?|sample data|dataset", ctx + cons),
         "It names approved data sources.", "Name the approved data sources."),
        (len(task) >= 150 and has(r"deliver|produce|complete|must be able|runnable", task),
         "The Task/Objective says what to deliver and what done looks like.",
         "Make the Task/Objective say exactly what to deliver and what 'done' means."),
    ]
    cats.append(("Project context and objectives", 10, *rate(sig)))

    # ---- 3. requirements -------------------------------------------------------------------
    dang = sorted(referenced - defined) if defined else []
    nums = [l for l in req.splitlines() if RID.search(l) and has(r"\b\d+(\.\d+)?\s*(s|ms|seconds?|mb|kb|%|papers|records|items|tests|weeks|rows|users)\b|under \d|at least \d|at most \d", l)]
    sig = [
        (len(defined) >= 8, f"{len(defined)} numbered requirements (R-IDs) give the agents something to trace.",
         f"Only {len(defined)} numbered requirements; number each requirement (R1, R2, ...) so agents can trace them."),
        (has(r"\bmust\b", req) and has(r"\bshould\b|\bcould\b|\boptional\b", req),
         "Mandatory and optional requirements are clearly separated (Must / Should / Optional).",
         "Label requirements as Must, Should or Optional."),
        (len(nums) >= 2, f"{len(nums)} requirements carry measurable limits (times, counts, sizes).",
         "Add measurable non-functional requirements, such as 'under 2 s with 200 records'."),
        (has(r"acceptance|scenario|given .* when|→", req), "It includes acceptance criteria or concrete scenarios.",
         "Add acceptance criteria: an exact input and the exact expected result."),
        (has(r"reject|refus|must not|never|default|only", req), "Business rules and failure behavior are spelled out (reject, refuse, default, never).",
         "State the business rules and what happens on invalid input."),
        (has(r"full spec|approved spec|specification", text), "It ties the requirements to the approved Full Specification.",
         "Say that the requirement IDs match your approved Full Specification."),
        (not dang, "Every requirement ID cited anywhere in the prompt is defined in the Requirements section.",
         "Cited but never defined: " + ", ".join(f"R{i}" for i in dang)),
    ]
    cats.append(("Functional and non-functional requirements", 15, *rate(sig)))

    # ---- 4-7. chapters ---------------------------------------------------------------------
    groups = {
        "ch05": [("entities and attributes", r"attribute|entit|class"), ("relationships or multiplicities", r"multiplicit|relationship|ownership|association"),
                 ("invariants or rules", r"invariant|constraint|rule"), ("system boundary and context", r"boundar|context|external"),
                 ("states, paths or interactions", r"state|sequence|use case|interaction|precondition|path"),
                 ("failure cases", r"failure|error|reject"), ("traceability to requirements", r"trace|R-ID")],
        "ch06": [("an architectural pattern or style", r"layer|pattern|adapter|strategy|client-server|mvc|pipe"),
                 ("the quality attributes it must meet", r"quality|non-functional|nfr|performance|security|maintain|testab|\bR\d+"),
                 ("decisions to justify and trade-offs", r"justify|trade-?off|\bvs\.?\b|alternative|decision"),
                 ("dependencies and interfaces", r"dependenc|interface|import|contract"), ("documentation or views", r"view|diagram|document"),
                 ("extension points", r"extens|new source|replace|swap|registration"), ("privacy or security boundaries", r"privacy|security|trust"),
                 ("limits and risks", r"limit|risk|single-writer|atomic")],
        "ch07": [("test-first development", r"test-first|tdd|tests? first"), ("modularity and separation of concerns", r"modul|separation|layer|imports? neither|logic modules"),
                 ("validation and error handling", r"validat|error|reject|sanitiz"), ("the business rules to implement", r"rule|identity|scoring|ranking|deterministic"),
                 ("documentation of contracts", r"document|docstring|contract"), ("complete, runnable code (no stubs)", r"complete|no stubs|runnable|integrated"),
                 ("stable interfaces", r"interface|stable"), ("reporting of deferred scope", r"defer|scope|increment")],
        "ch08": [("the test levels", r"unit|component|system|release|integration|acceptance"), ("boundary conditions", r"boundar|limit|threshold|edge"),
                 ("failure scenarios", r"failure|error|inject|invalid|malformed|provider"), ("requirement-to-test traceability", r"trace|map tests|R-ID"),
                 ("measurable acceptance", r"acceptance|scenario|exactly|under \d|\d+ (s|seconds)"), ("parameterized tests and fixtures", r"parameteri|fixture|deterministic|inject"),
                 ("honest status reporting (executed or not)", r"not executed|executed|evidence"), ("a test budget or coverage target", r"budget|at most|coverage|cost")],
    }
    for key, title, pts in CHAPTERS:
        fname = next((f for f in files if f.lower().startswith(key)), None)
        body = chapter_text(proc, fname) if fname else ""
        if not fname:
            cats.append((title, pts, "Missing", [], [f"No prompt file for {key} was found in prompts/."]))
            continue
        if not body:
            cats.append((title, pts, "Missing", [], [f"The Process section never refers to {fname}. Reference it and say what the project needs from it."]))
            continue
        sig = [(has(rx, body), f"It tells {fname} about {label}.", f"Tell {fname} about {label}.") for label, rx in groups[key]]
        sig.insert(0, (True, f"It references {fname} and adds project-specific direction ({len(body.split())} words) instead of repeating the prompt.", ""))
        cats.append((title, pts, *rate(sig)))

    # ---- 8. sustainability -----------------------------------------------------------------
    sig = [
        (has(r"standard library|sole (test )?dependency|no (other )?dependenc|only dependency", text), "It limits dependencies (standard library, a single test dependency).",
         "Limit dependencies and say which are allowed."),
        (has(r"readme|install", text), "It requires installation and run instructions.", "Require a README with installation and run steps."),
        (has(r"document|docstring|decision|issues?\.md|assumption", text), "It requires documentation of decisions, assumptions and open issues.",
         "Require documentation of decisions and assumptions."),
        (has(r"layer|modul|separation|import|interface", text), "It asks for modularity and clear separation between parts.", "Ask for modularity and separation of concerns."),
        (has(r"extens|new source|adapter|plugin|registration|extension point", text), "It plans for extension (adapters, extension points).", "Say how the design should allow later extension."),
        (has(r"simpl|minimal|avoid|prefer", text), "It asks for simplicity over extra configuration.", "Ask for the simplest design that meets the requirements."),
        (has(r"windows|macos|linux|reproduc|pinned|version", text), "It addresses platforms and reproducibility.", "Name the platforms and versions the app must run on."),
        (has(r"traceab|test report|not executed|executed", text), "It asks for evidence of quality (a traceability table, executed or not-executed status).",
         "Ask for traceability and honest executed / not-executed reporting."),
    ]
    cats.append(("Sustainability, maintainability, and extensibility", 10, *rate(sig)))

    # ---- 9. privacy and security -----------------------------------------------------------
    sig = [
        (has(r"approved data|data sources?", text), "It names approved data sources.", "Name the approved data sources."),
        (has(r"personal data|\bpii\b|privacy", text), "It excludes personal data.", "State that no personal or sensitive data is collected or used."),
        (has(r"secret|credential|api key|\bkeys?\b", text), "It forbids secrets and credentials in code, tests and output.", "Forbid keys and credentials in code, tests, docs and output."),
        (has(r"validat|sanitiz", text), "It requires input validation.", "Require validation of every input."),
        (has(r"network|offline|no other", text), "It limits network use.", "State what network access is allowed."),
        (has(r"write only|only the|no other (file|network)", text), "It limits what the program may write.", "Limit what files the program may write."),
        (has(r"no (paid|ai|server|accounts?)|use nothing else|unauthori[sz]ed", text), "It prohibits unapproved services.", "Prohibit unapproved services and tools."),
    ]
    cats.append(("Privacy and security", 5, *rate(sig)))

    # ---- 10. efficiency and cost -----------------------------------------------------------
    n = len(text)
    sig = [
        (has(r"reus|reference .* by|omit .* cop|do not (repeat|duplicate)|re-emit only|only when changed|by R-ID", text), "It reuses existing prompts and avoids repeating itself.",
         "Reference the existing prompts instead of repeating their methods."),
        (has(r"\bbrief\b|short|concise|compact|at most", text), "It asks for brevity where the output could sprawl.", "Ask for short documents so code and tests fit."),
        (has(r"budget|at most \d+|limit", text), "It states budgets or limits (for example a test budget).", "State a budget, such as a maximum number of tests."),
        (has(r"optional|exclude|out of scope|stay within|do not add", text), "It controls scope and excludes optional work.", "Say what to exclude."),
        (n <= pr.BRIEF_WARN_CHARS, f"At {n:,} characters it is under the router's {pr.BRIEF_WARN_CHARS:,}-character warning.",
         f"At {n:,} characters it is {n / pr.BRIEF_WARN_CHARS:.1f}x the router's {pr.BRIEF_WARN_CHARS:,}-character warning; the text is sent with every model call. Trim repetition."),
    ]
    cats.append(("Prompt efficiency and cost awareness", 5, *rate(sig)))

    # ---- 11. generated application (what the prompt sets up; a run confirms it) ------------
    cmds = example_commands(text)
    tests = has(r"pytest|unittest|python -m|npm test", text)
    filelist = set(re.findall(r"`([\w-]+\.(?:py|js|html|css))`", outf))
    sig = [
        (len(filelist) >= 3, f"The Output Format lists {len(filelist)} exact file names.", "List the exact files to produce, by name."),
        (bool(cmds), "It gives an exact entry-point command to run the app.", "Give the exact command that runs the app."),
        (has(r"readme", outf), "It requires a README with install and run steps.", "Require a README."),
        (tests, "It gives the command that runs the tests.", "Give the exact command that runs the tests."),
        (count(r"→", req) >= 3, "Its acceptance criteria show exact commands and expected results.", "Show acceptance criteria as exact commands with expected results."),
        (not has(r"\b(react|angular|vue|java|typescript|c\+\+|golang|rust|php|ruby)\b", text), "It sticks to technology the router can save as files.",
         "Technology outside html, css, js and py is not saved as files by the router."),
    ]
    cats.append(("Generated application functionality (confirmed only by a run)", 5, *rate(sig)))

    # ---- problems ---------------------------------------------------------------------------
    if dang:
        problems.append(("WARN", "Requirement IDs cited but never defined", ", ".join(f"R{i}" for i in dang) +
                         ". An agent will invent or guess what these mean. Define them or remove the citations."))
    gaps = sorted(set(range(min(defined), max(defined) + 1)) - defined) if defined else []
    if gaps:
        notes.append("Requirement numbers skipped: " + ", ".join(f"R{i}" for i in gaps) +
                     ". Fine if they match your Full Specification; otherwise renumber so agents are not left looking for them.")
    unref = sorted(defined - outside)
    if unref:
        notes.append(f"{len(unref)} requirements are never named outside their own definition ("
                     + ", ".join(f"R{i}" for i in unref[:12]) + ("..." if len(unref) > 12 else "")
                     + "). That is fine if Verification asks agents to trace every Must; otherwise name the ones that need special care.")
    if has(r"if the run continues|beginning with|first increment|start with inc", text) and has(r"\ball\b[^.\n]{0,40}\bfiles\b|exact names|each completed increment", text):
        if has(r"supply all|all section 7 files|all of the files|every file", text):
            problems.append(("WARN", "Scope and deliverables may conflict",
                             "The prompt asks agents to start with the first increment (or continue only 'if the run continues') and also to supply all the listed files. "
                             "Agents tend to build the first increment only. Say plainly which increments are required in this run, and whether files for later increments may be stubs."))
    for c in cmds:
        opts = options_before_subcommand(c)
        if opts and not has(r"global option|before the (sub)?command|before the (sub)?command name|accepted (before|either)|any position|top-level option", text):
            problems.append(("WARN", f"Command-line detail: {', '.join(opts)} placed before the subcommand",
                             f"In `{c}` the option(s) {', '.join(opts)} come before the subcommand. Programs often define such options on each subcommand instead, "
                             f"so the example fails. State in the Requirements that these are program-level options accepted before the subcommand "
                             f"(and whether they are also accepted after it), and make that example one of the acceptance tests."))
            break
    if has(r"\bUNKNOWN\b", text):
        problems.append(("WARN", "The word UNKNOWN appears",
                         "The router fills any unfilled placeholder with the word UNKNOWN, so this text may read oddly to graders and agents. Reword it unless it is intentional."))
    stray = [f for f in set(re.findall(r"\bch\d{2}[\w-]*\.md\b", text, re.I)) if f.lower() not in {x.lower() for x in files}]
    if stray:
        problems.append(("WARN", "Refers to prompt files that do not exist", ", ".join(sorted(stray)) + ". The router can only use files in prompts/."))
    long_reqs = [(m.group(1), len(l)) for l in req.splitlines() for m in [DEF_LINE.match(l)] if m and len(l) > 900]
    if long_reqs:
        notes.append("Very long requirements (over 900 characters): " + ", ".join(f"R{i} ({n:,})" for i, n in long_reqs) +
                     ". Long rules are easy for agents to half-implement; consider splitting each into several numbered requirements.")
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", text)) if len(s.strip()) > 70]
    repeats = [s for s, k in Counter(sentences).items() if k > 1]
    if repeats:
        notes.append(f"{len(repeats)} long sentence(s) appear more than once, for example: \"{repeats[0][:90]}...\". Repetition costs tokens on every call.")
    big = sorted(((len(v), k) for k, v in sections.items()), reverse=True)[:3]
    notes.append("Longest sections: " + ", ".join(f"{k} ({n:,} chars)" for n, k in big) + ".")
    return {"cats": cats, "problems": problems, "notes": notes, "defined": defined}


# ---------------------------------------------------------------------------------------------
def cost_table(text, prompts_dir=None):
    prompts_dir = Path(prompts_dir) if prompts_dir else pr.PROMPTS_DIR
    try:
        prices = ce.load_prices()
        chars = [len(p.read_text(encoding="utf-8")) for p in sorted(prompts_dir.glob("*.md"))]
    except (OSError, ValueError):
        return ["(no cost estimate: prices.json or prompts not readable)"]
    rows = [f"{'Model':<34}{'Light (4)':>12}{'Typical (6)':>14}{'Heavy (8)':>12}"]
    for name, entry in prices["models"].items():
        cells = []
        for _label, steps, scale in ce.SCENARIOS:
            est = ce.estimate(chars, len(text), steps, reply_tokens=int(ce.AGENT_REPLY_TOKENS * scale))
            cells.append(ce.money(ce.dollars(est["input"], est["output"], entry.get("input_per_m"), entry.get("output_per_m"))))
        rows.append(f"{name[:33]:<34}{cells[0]:>12}{cells[1]:>14}{cells[2]:>12}")
    return rows


def render(path, text, prompts_dir=None, max_typical=0.50):
    r = cs.check_file(path, prompts_dir, max_typical)
    out = [f"# Prompt review: {Path(path).name}", ""]
    rv = review(text, prompts_dir)
    cats = rv["cats"]

    out += ["## What this prompt does well", ""]
    any_found = False
    for title, pts, level, found, fixes in cats:
        if found:
            any_found = True
            out.append(f"**{title}**")
            out += [f"- {f}" for f in found]
            out.append("")
    if not any_found:
        out += ["- (Nothing specific stood out yet; see the review below.)", ""]

    out += ["## Review by rubric category", "",
            "Evidence level shows how much of what the category asks for appears in the text. It is not a grade.", ""]
    for title, pts, level, found, fixes in cats:
        out.append(f"### {title} ({pts} points): evidence {level}")
        out += [f"- Found: {f}" for f in found]
        out += [f"- To strengthen: {f}" for f in fixes if f]
        out.append("")

    out += ["## Fix before a run", ""]
    fails = [row for row in r.rows if row[0] == "FAIL"]
    warns = [row for row in r.rows if row[0] == "WARN"]
    if not fails and not rv["problems"]:
        out.append("- Nothing blocks a run.")
    out += [f"- [FAIL] {c}: {d}" for _l, c, d in fails]
    out += [f"- [{lv}] {t}: {d}" for lv, t, d in rv["problems"]]
    out += [f"- [WARN] {c}: {d}" for _l, c, d in warns]
    out.append("")
    if rv["notes"]:
        out += ["## Worth knowing", ""] + [f"- {n}" for n in rv["notes"]] + [""]

    out += ["## Mechanical checks (from check_submission.py)", ""]
    out += [f"- [{l}] {c}" + (f": {d}" if d else "") for l, c, d in r.rows]
    out += ["", "## Estimated cost of one run, by model", "", "```"] + cost_table(text, prompts_dir) + ["```",
            "Prices come from prices.json (a third-party list; check them against the provider's page).", ""]
    verdict = "Not ready: fix the FAIL items first." if fails else (
        "Ready to run. Read the warnings above first." if (warns or rv["problems"]) else "Ready to run.")
    out += ["## Verdict", "", f"- {verdict}",
            "- This review looks for signs in the text. It cannot judge whether the prompt will make the agents build a good app; a run shows that.", ""]
    return "\n".join(out), (1 if fails else 0)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Detailed pre-run review of a team project prompt.")
    ap.add_argument("file", help="the team prompt, for example team03_project.md")
    ap.add_argument("--prompts", default=None, help="folder of engineering prompts (default: prompts/)")
    ap.add_argument("--max-typical", type=float, default=0.50, help="warn above this typical-run cost in dollars")
    ap.add_argument("--save", action="store_true", help="also save the review next to the prompt as <name>_review.md")
    args = ap.parse_args(argv)
    path = Path(args.file)
    try:
        text = path.read_text(encoding="utf-8").strip()
    except (OSError, UnicodeDecodeError) as e:
        print(f"Could not read {path}: {e}")
        return 2
    report, code = render(path, text, args.prompts, args.max_typical)
    print(report)
    if args.save:
        target = path.with_name(path.stem + "_review.md")
        target.write_text(report + "\n", encoding="utf-8")
        print(f"Saved {target}")
    return code


if __name__ == "__main__":
    sys.exit(main())
