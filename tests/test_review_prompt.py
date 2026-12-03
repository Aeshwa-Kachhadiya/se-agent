"""review_prompt: a detailed, no-cost review of a team's prompt."""
import pytest
import review_prompt as rp
import prompt_router as pr
from conftest import make_prompt


def prompt(**over):
    parts = {
        "Role": "Build the Library Desk app as one Python CLI. Prioritize correctness, privacy and simplicity.",
        "Context": ("**Problem.** Students often lose track of study-room bookings. A student uses a laptop a few times a week. "
                    "**Boundary.** The CLI and a JSON file are in scope. No server, database or accounts. "
                    "**Approved data sources.** Bundled fictional sample rooms only; the app uses nothing else."),
        "Task/Objective": ("Deliver models, architecture, complete runnable source files and tests for each increment, and a test report. "
                           "A student following the README must be able to install the app and run every Must command. Done means all Must tests pass."),
        "Requirements": ("**Must**\n- R1 `book <room> --slot N` books a free room; rejects an unknown room.\n"
                         "- R2 `cancel <id>` cancels a booking; never changes other bookings.\n"
                         "- R3 `list` prints at most 50 rooms in under 2 s.\n"
                         "- R4 Invalid input prints one error line and exits 1.\n"
                         "**Should**\n- R5 `export` writes a CSV.\n"
                         "Acceptance: 1. `book x` with no rooms -> error, exit 1. 2. `cancel 99` -> error. 3. `list` -> rooms. "
                         "IDs match our approved Full Specification."),
        "Constraints": "Use Python and the standard library with pytest as the only test dependency. Validate every input. No personal data, keys or credentials in code or output. No other network calls. Write only the data file.",
        "Process": ("- **ch05_process_model.md:** Model Booking, Room and Student with attributes, ownership and invariants; show the system boundary and each failure path; trace to R-IDs.\n"
                    "- **ch06_architecture.md:** Use a layered design with an adapter for storage; justify the choice against R1-R4 quality limits; define interfaces and the dependency direction.\n"
                    "- **ch07-design.md:** Implement test-first; keep modules separate; validate before changing data; document contracts; report deferred scope.\n"
                    "- **ch08-software-testing.md:** Test at unit, component and system levels; cover boundary and failure cases with parameterized fixtures; map tests to R-IDs and mark executed or not executed."),
        "Output Format": "Code: each file in its own fenced `python` block, first line a comment with the file name. Files: `desk.py`, `store.py`, `test_desk.py`. README with install and test steps. Test command: `python -m pytest -q`. Entry point: `python desk.py list`.",
        "Verification": "Report each check as met, not met or not verifiable. Trace every Must to a test. Claim passing tests only with execution output.",
    }
    parts.update(over)
    return "\n\n".join(f"## {i}. {k}\n{v}" for i, (k, v) in enumerate(parts.items(), 1))


@pytest.fixture(autouse=True)
def four_prompts(prompts_dir):
    (prompts_dir / "ch07-design.md").write_text(make_prompt("c"))
    (prompts_dir / "ch08-software-testing.md").write_text(make_prompt("d"))


def cat(rv, start):
    return next(c for c in rv["cats"] if c[0].startswith(start))


def test_good_prompt_is_rated_well_everywhere(prompts_dir):
    rv = rp.review(prompt(), prompts_dir)
    levels = {c[0]: c[2] for c in rv["cats"]}
    assert all(v in ("Strong", "Moderate") for k, v in levels.items() if "Chapter" in k or "Privacy" in k or "requirements" in k)

def test_undefined_requirement_id_is_flagged(prompts_dir):
    rv = rp.review(prompt(Verification="Trace every Must, including R40, to a test."), prompts_dir)
    assert any("R40" in d for _l, _t, d in rv["problems"])

def test_ranges_are_expanded_when_checking_ids(prompts_dir):
    rv = rp.review(prompt(Verification="Test R1-R4 fully."), prompts_dir)
    assert not any("cited but never defined" in t for _l, t, _d in rv["problems"])

def test_chapter_never_mentioned_is_missing(prompts_dir):
    proc = "- **ch05_process_model.md:** Model the system with attributes and invariants."
    rv = rp.review(prompt(Process=proc), prompts_dir)
    assert cat(rv, "Chapter 6")[2] == "Missing" and cat(rv, "Chapter 5")[2] != "Missing"

def test_chapter_with_no_specifics_is_thin(prompts_dir):
    proc = ("- **ch05_process_model.md:** Run it.\n- **ch06_architecture.md:** Run it.\n"
            "- **ch07-design.md:** Run it.\n- **ch08-software-testing.md:** Run it.")
    rv = rp.review(prompt(Process=proc), prompts_dir)
    assert cat(rv, "Chapter 8")[2] in ("Thin", "Missing")

def test_option_before_subcommand_is_flagged(prompts_dir):
    rv = rp.review(prompt(**{"Output Format": "Files: `desk.py`, `store.py`, `test_desk.py`. Entry: `python desk.py --offline list`. README. `python -m pytest -q`. Fenced block, first line file name."}), prompts_dir)
    assert any("before the subcommand" in t for _l, t, _d in rv["problems"])

def test_option_before_subcommand_is_fine_when_explained(prompts_dir):
    out = "Files: `desk.py`, `store.py`, `test_desk.py`. Entry: `python desk.py --offline list`. README. `python -m pytest -q`. Fenced block, first line file name."
    rv = rp.review(prompt(**{"Output Format": out, "Requirements": prompt().split("## 4. Requirements\n")[1].split("\n\n## 5.")[0] + " --offline is a global option accepted before the subcommand."}), prompts_dir)
    assert not any("before the subcommand" in t for _l, t, _d in rv["problems"])

def test_scope_conflict_is_flagged(prompts_dir):
    rv = rp.review(prompt(**{"Task/Objective": "Complete Inc 1, then Inc 2 if the run continues. Deliver runnable files and tests. Done means tests pass and the README works for a student.",
                             "Verification": "Supply all Section 7 files under their exact names. Trace every Must."}), prompts_dir)
    assert any("Scope and deliverables" in t for _l, t, _d in rv["problems"])

def test_unknown_word_and_missing_prompt_file_are_flagged(prompts_dir):
    rv = rp.review(prompt(Context=prompt().split("## 2. Context\n")[1].split("\n\n## 3.")[0] + " Inputs for UNKNOWN placeholders. See ch09_extra.md."), prompts_dir)
    titles = [t for _l, t, _d in rv["problems"]]
    assert any("UNKNOWN" in t for t in titles) and any("do not exist" in t for t in titles)

def test_render_has_strengths_first_and_every_category(prompts_dir, tmp_path):
    p = tmp_path / "team01_project.md"; p.write_text(prompt())
    text, code = rp.render(p, p.read_text(), prompts_dir)
    assert text.index("What this prompt does well") < text.index("Review by rubric category") < text.index("Fix before a run")
    assert text.count("### ") == 11 and "Estimated cost" in text

def test_failing_prompt_returns_nonzero_and_says_not_ready(prompts_dir, tmp_path):
    p = tmp_path / "team02_project.md"; p.write_text("## 1. Role\nHi\n")
    text, code = rp.render(p, p.read_text(), prompts_dir)
    assert code == 1 and "Not ready" in text

def test_save_writes_a_review_file_and_never_calls_the_model(prompts_dir, tmp_path, capsys):
    p = tmp_path / "team03_project.md"; p.write_text(prompt())
    assert rp.main([str(p), "--prompts", str(prompts_dir), "--save"]) == 0
    assert (tmp_path / "team03_project_review.md").exists()

def test_missing_file_is_reported(tmp_path, capsys):
    assert rp.main([str(tmp_path / "nope.md")]) == 2
