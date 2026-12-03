"""check_app: run the app a run produced, in a throwaway folder."""
import os
import check_app as ca

GOOD = "def add(a, b):\n    return a + b\n"
GOOD_TEST = "from calc import add\n\ndef test_add():\n    assert add(1, 2) == 3\n"


def make_app(tmp_path, files):
    app = tmp_path / "run" / "app"
    app.mkdir(parents=True)
    for name, text in files.items():
        (app / name).write_text(text)
    return app


def by_name(rows):
    return {n.split(":")[0]: (l, d) for l, n, d in rows}


def test_working_app_passes(tmp_path):
    rows = ca.run_checks(make_app(tmp_path, {"calc.py": GOOD, "test_calc.py": GOOD_TEST}))
    r = by_name(rows)
    assert r["Syntax"][0] == r["Imports"][0] == r["Tests"][0] == "PASS"
    assert "1 passed" in r["Tests"][1]

def test_failing_test_is_reported_with_counts(tmp_path):
    bad = GOOD_TEST + "\ndef test_wrong():\n    assert add(1, 1) == 3\n"
    r = by_name(ca.run_checks(make_app(tmp_path, {"calc.py": GOOD, "test_calc.py": bad})))
    assert r["Tests"][0] == "FAIL" and "1 failed" in r["Tests"][1] and "1 passed" in r["Tests"][1]

def test_syntax_error_is_reported(tmp_path):
    r = by_name(ca.run_checks(make_app(tmp_path, {"calc.py": "def add(:\n", "test_calc.py": GOOD_TEST})))
    assert r["Syntax"][0] == "FAIL" and "calc.py" in r["Syntax"][1]

def test_import_of_a_file_that_was_never_written_is_reported(tmp_path):
    r = by_name(ca.run_checks(make_app(tmp_path, {"test_x.py": "import topics\n\ndef test_a():\n    pass\n"})))
    assert r["Imports"][0] == "FAIL" and "topics" in r["Imports"][1]

def test_lazy_import_inside_a_function_is_not_a_failure(tmp_path):
    code = "def search():\n    import optional_sdk_not_installed\n    return optional_sdk_not_installed\n"
    r = by_name(ca.run_checks(make_app(tmp_path, {"src.py": code, "test_s.py": "def test_a():\n    pass\n"})))
    assert r["Imports"][0] == "PASS"

def test_no_tests_is_a_failure(tmp_path):
    r = by_name(ca.run_checks(make_app(tmp_path, {"calc.py": GOOD})))
    assert r["Tests"][0] == "FAIL"

def test_empty_folder_fails(tmp_path):
    app = tmp_path / "app"; app.mkdir()
    assert ca.run_checks(app)[0][0] == "FAIL"

def test_does_not_touch_the_original_files(tmp_path):
    app = make_app(tmp_path, {"calc.py": GOOD, "test_calc.py": GOOD_TEST})
    before = sorted(p.name for p in app.iterdir())
    ca.run_checks(app)
    assert sorted(p.name for p in app.iterdir()) == before


# ---- the team's example commands -------------------------------------------------------
def test_example_commands_are_found_and_unsafe_ones_skipped(tmp_path):
    p = tmp_path / "t.md"
    p.write_text('Run `python app.py --offline init x --interest "y"`. Test: `python -m pytest -q`. '
                 'Bad: `python app.py ; rm -rf x` and `python app.py <name>`.')
    assert ca.demo_commands(p) == ['python app.py --offline init x --interest "y"']

def test_working_example_command_passes_and_broken_one_fails(tmp_path):
    app = make_app(tmp_path, {"app.py": "import sys\nprint('hi', sys.argv[1:])\n", "test_a.py": "def test_a():\n    pass\n"})
    prompt = tmp_path / "t.md"
    prompt.write_text("`python app.py hello` and `python nothere.py go`")
    r = {n: (l, d) for l, n, d in ca.run_checks(app, prompt)}
    assert r["Example: python app.py hello"][0] == "PASS"
    assert r["Example: python nothere.py go"][0] == "FAIL"

def test_example_that_the_cli_rejects_is_a_failure(tmp_path):
    code = "import argparse\np = argparse.ArgumentParser()\np.add_argument('cmd')\np.parse_args()\n"
    app = make_app(tmp_path, {"app.py": code, "test_a.py": "def test_a():\n    pass\n"})
    prompt = tmp_path / "t.md"; prompt.write_text("`python app.py --offline init`")
    r = {n: (l, d) for l, n, d in ca.run_checks(app, prompt)}
    assert r["Example: python app.py --offline init"][0] == "FAIL" and "exit 2" in r["Example: python app.py --offline init"][1]


# ---- safety and the command line --------------------------------------------------------
def test_secrets_are_removed_from_the_environment(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-secret")
    monkeypatch.setenv("MY_TOKEN", "t")
    monkeypatch.setenv("HARMLESS", "ok")
    env = ca.clean_env()
    assert "OPENAI_API_KEY" not in env and "MY_TOKEN" not in env and env["HARMLESS"] == "ok"

def test_latest_run_picks_the_newest_folder_with_an_app(tmp_path):
    for name in ["20260101-000000", "20260202-000000"]:
        (tmp_path / name / "app").mkdir(parents=True)
    (tmp_path / "20260303-000000").mkdir()                       # newest, but no app/
    assert ca.latest_run(tmp_path).name == "20260202-000000"

def test_exit_code_and_save(tmp_path, capsys):
    app = make_app(tmp_path, {"calc.py": GOOD, "test_calc.py": GOOD_TEST})
    assert ca.main([str(app.parent), "--save"]) == 0
    assert (app.parent / "app_check.txt").exists()
    app2 = make_app(tmp_path / "two", {"calc.py": GOOD})
    assert ca.main([str(app2.parent)]) == 1

def test_missing_run_folder_is_a_clear_message(tmp_path, capsys):
    assert ca.main([str(tmp_path / "nope")]) == 2
