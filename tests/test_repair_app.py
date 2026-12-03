"""repair_app: send failing checks back to the model (fake model; nothing real is called)."""
import repair_app as ra
import prompt_router as pr

BUG = "def add(a, b):\n    return a - b\n"
TEST = "from calc import add\n\ndef test_add():\n    assert add(1, 2) == 3\n"
FIX = "Here is the fix.\n\n```python\n# calc.py\ndef add(a, b):\n    return a + b\n```\n\nChanged add.\n"


def make_run(tmp_path, code=BUG):
    run = tmp_path / "output" / "20260101-000000"
    app = run / "app"; app.mkdir(parents=True)
    (app / "calc.py").write_text(code)
    (app / "test_calc.py").write_text(TEST)
    return run


def test_nothing_is_sent_when_checks_already_pass(model, tmp_path, capsys):
    run = make_run(tmp_path, "def add(a, b):\n    return a + b\n")
    assert ra.repair(run, assume_yes=True)[0] == 0
    assert model.calls == []

def test_failing_app_is_repaired_into_a_new_folder(model, tmp_path):
    model.agent_reply = lambda n: FIX
    run = make_run(tmp_path)
    code, target = ra.repair(run, assume_yes=True)
    assert code == 0 and target.name == "20260101-000000-repaired"
    assert "a + b" in (target / "app" / "calc.py").read_text()
    assert "a - b" in (run / "app" / "calc.py").read_text()          # the original run is untouched

def test_request_contains_prompt_files_and_the_real_failure(model, tmp_path):
    model.agent_reply = lambda n: FIX
    run = make_run(tmp_path)
    prompt = tmp_path / "team.md"; prompt.write_text("REQUIREMENT: add must add.")
    ra.repair(run, prompt, assume_yes=True)
    user = model.agent_calls()[0][2]
    assert "REQUIREMENT: add must add." in user and "return a - b" in user and "assert add(1, 2) == 3" in user
    assert "1 failed" in user

def test_declining_sends_nothing(model, tmp_path):
    run = make_run(tmp_path)
    code, target = ra.repair(run, ask=lambda _: "n")
    assert code == 1 and target is None and model.calls == []

def test_reply_without_code_changes_nothing(model, tmp_path):
    model.agent_reply = lambda n: "I could not find the problem."
    code, target = ra.repair(make_run(tmp_path), assume_yes=True)
    assert code == 1 and "a - b" in (target / "app" / "calc.py").read_text() if target and (target / "app").exists() else code == 1

def test_rounds_stop_as_soon_as_checks_pass(model, tmp_path):
    model.agent_reply = lambda n: FIX
    ra.repair(make_run(tmp_path), rounds=3, assume_yes=True)
    assert len(model.agent_calls()) == 1

def test_a_wrong_fix_gets_another_round_up_to_the_limit(model, tmp_path):
    model.agent_reply = lambda n: "```python\n# calc.py\ndef add(a, b):\n    return a * b\n```\n"
    code, _ = ra.repair(make_run(tmp_path), rounds=2, assume_yes=True)
    assert code == 1 and len(model.agent_calls()) == 2

def test_oversized_request_stops_before_spending(model, tmp_path, monkeypatch):
    monkeypatch.setattr(pr, "INPUT_TOKEN_BUDGET", 50)
    code, _ = ra.repair(make_run(tmp_path), assume_yes=True)
    assert code == 1 and model.calls == []

def test_rounds_must_be_1_to_3(tmp_path, capsys):
    import pytest
    with pytest.raises(SystemExit):
        ra.main([str(make_run(tmp_path)), "--rounds", "9"])

def test_missing_run_folder_is_a_clear_message(tmp_path, capsys):
    assert ra.main([str(tmp_path / "nope")]) == 2
