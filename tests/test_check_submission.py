"""check_submission: a no-cost pre-flight for student prompts."""
import check_submission as cs
import prompt_router as pr

GOOD = """## 1. Role
Team builder. Uses ch05_process_model.md and ch06_architecture.md.
## 2. Context
A study-room booking app for students at a university library.
## 3. Task/Objective
Build a booking app with HTML, CSS and JavaScript.
## 4. Requirements
- Students can book a room
## 5. Constraints
- Flat file layout, no folders
## 6. Process
1. Model 2. Design 3. Build
## 7. Output Format
One fenced code block per file, first line a comment with the file name.
## 8. Verification
List assumptions.
"""


def levels(r):
    return {check: level for level, check, _ in r.rows}


def write(tmp_path, text, name="team01_project.md"):
    p = tmp_path / name
    p.write_text(text)
    return p


def test_good_prompt_has_no_fail(prompts_dir, tmp_path):
    r = cs.check_file(write(tmp_path, GOOD), prompts_dir)
    assert r.worst() != "FAIL"
    assert levels(r)["Eight sections"] in ("PASS", "WARN")

def test_missing_sections_fail(prompts_dir, tmp_path):
    r = cs.check_file(write(tmp_path, "## 1. Role\nHi\n"), prompts_dir)
    assert levels(r)["Eight sections"] == "FAIL" and r.worst() == "FAIL"

def test_secret_fails(prompts_dir, tmp_path):
    r = cs.check_file(write(tmp_path, GOOD + "\nkey sk-abcdefghijklmnop1234\n"), prompts_dir)
    assert levels(r)["Secrets"] == "FAIL"

def test_email_warns(prompts_dir, tmp_path):
    r = cs.check_file(write(tmp_path, GOOD + "\nme@school.edu\n"), prompts_dir)
    assert levels(r)["Personal data"] == "WARN"

def test_unsupported_tech_and_folders_warn(prompts_dir, tmp_path):
    r = cs.check_file(write(tmp_path, GOOD + "\nUse React in src/app/main.jsx\n"), prompts_dir)
    assert levels(r)["Saveable technology"] == "WARN" and levels(r)["Flat file layout"] == "WARN"

def test_bad_file_name_warns(prompts_dir, tmp_path):
    r = cs.check_file(write(tmp_path, GOOD, "mine.md"), prompts_dir)
    assert levels(r)["File name"] == "WARN"

def test_missing_file_fails(prompts_dir, tmp_path):
    assert cs.check_file(tmp_path / "team09_project.md", prompts_dir).worst() == "FAIL"

def test_long_prompt_warns(prompts_dir, tmp_path):
    r = cs.check_file(write(tmp_path, GOOD + "x" * (pr.BRIEF_WARN_CHARS + 10)), prompts_dir)
    assert levels(r)["Length"] == "WARN"

def test_never_calls_the_model(prompts_dir, tmp_path):
    cs.check_file(write(tmp_path, GOOD), prompts_dir)       # would raise if it tried

def test_exit_code(prompts_dir, tmp_path, capsys):
    good, bad = write(tmp_path, GOOD), write(tmp_path, "nope", "team02_project.md")
    assert cs.main([str(good), "--prompts", str(prompts_dir)]) == 0
    assert cs.main([str(good), str(bad), "--prompts", str(prompts_dir)]) == 1
