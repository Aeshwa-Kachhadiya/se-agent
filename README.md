# se-agent

A small prompt router for the Software Engineering course (CSCE 5565). Structured prompts (one per
Sommerville topic) live in `prompts/`. A **Router** reads a project prompt, picks which prompt-agent runs
next, passes earlier work forward, and saves everything to `output/<timestamp>/`.

The four engineering prompts (Chapters 5 to 8) are already in `prompts/`. A team's job is to write **one
project-specific prompt**, `teamXX_project.md`, that uses them (see `docs/TEAM_PROJECT_GUIDE.md`). The
instructor runs the framework.

## What you need
- Python 3.12 and [uv](https://docs.astral.sh/uv/) (or pip)
- An OpenAI API key **only if you are the one running it** (the instructor, or anyone experimenting on their own).
  Students do not need a key to write and check a prompt.

## Setup (once)
```
git clone https://github.com/gitmystuff/se-agent
cd se-agent
uv sync
copy .env.example .env      (Mac/Linux: cp .env.example .env)
```
Open `.env` and paste your key. **Never commit `.env`.** It is not included in a clone, so repeat this step on
each new machine. For this project, also set:
```
MODEL=gpt-6-luna
REPLY_TOKENS=32000
```
`REPLY_TOKENS` matters: reasoning models spend part of each reply on hidden thinking, and with the default the
first agent can run out of room and return an empty reply.

## Check everything works (costs nothing)
```
uv run pytest
```
All tests should pass. They use a fake model, so no key is spent.

## The tools at a glance

| Script | What it does | Calls the model? | Who |
|---|---|---|---|
| `review_prompt.py` | Detailed review of a project prompt by rubric category: strengths first, then what to fix | No | Students and instructor |
| `check_submission.py` | Quick pass/warn/fail check: file name, 8 sections, secrets, length, cost | No | Students and instructor |
| `cost_estimate.py` | Estimated dollars for a Light / Typical / Heavy run on each model | No | Anyone |
| `prompt_router.py` | The real run: routes between agents and saves the results | **Yes, costs money** | Instructor |
| `check_app.py` | Runs the generated app's tests and the prompt's example commands | No | Instructor |
| `repair_app.py` | **Optional.** Sends failing checks back to the model for a repair round | **Yes, costs money** | Optional |

## For students: before you submit
Save your prompt as `teamXX_project.md` (for example `team03_project.md`) in the repo folder, then run:
```
uv run python review_prompt.py team03_project.md
```
It reads your prompt the way the final-project rubric does. It lists what your prompt already does well, how
much evidence each rubric category has, and problems to fix before a run (undefined requirement IDs,
contradictions, leftover placeholder text, command-line details a program is likely to get wrong). Add `--save`
to keep the review as `team03_project_review.md`.

For a shorter list of pass / warn / fail results:
```
uv run python check_submission.py team03_project.md
```
A **FAIL** means fix it before submitting. A **WARN** means read it and decide. Neither tool grades your work,
and neither can tell whether the model will build a good app. They look for signs in the text. Only a run shows that.

## For the instructor: running a team's prompt
1. `uv run python review_prompt.py teamXX_project.md --save` for the review (free).
2. `uv run python cost_estimate.py teamXX_project.md` for the cost on each model (free).
3. `uv run python prompt_router.py teamXX_project.md` for the real run (costs money; usually 5 to 15 minutes).
4. `uv run python check_app.py output/<timestamp> --prompt teamXX_project.md` for execution evidence (free).

Watch for these in the router output:
- `[route] ...` which agent the Router chose and why
- `[model] asking ...` a call is in flight (long answers take a minute or more); `answered in Ns` follows
- `TOKENS AND COST` at the end, and `usage.json` in the run folder
- `[stop] Spending guard` the run hit its cost or token limit; finished work is still saved
- `[stop] The Router sent ... back for the 3rd time in a row` a stuck loop was stopped; read the last output

Results land in `output/<timestamp>/`: one markdown file per step, `usage.json`, and the code files in `app/`.

### Checking the generated app
```
uv run python check_app.py                                   newest run
uv run python check_app.py output/<timestamp> --prompt teamXX_project.md
```
It copies `app/` to a throwaway folder, compiles every file, checks imports, runs `pytest`, and with `--prompt`
runs the `python file.py ...` examples written in the team's prompt. **It runs model-written code.** It does so
in a temporary folder with your keys removed from the environment and with time limits, but it cannot stop that
code from using the network or your files. Add `--save` to keep the report as `app_check.txt`.

### Optional: a repair round
```
uv run python repair_app.py output/<timestamp> --prompt teamXX_project.md
```
This is an extra, not part of the assignment. It checks the app, and if anything fails it sends the model the
project prompt, every current file and the real failure output, and asks for corrected files. The repaired app
goes in `output/<timestamp>-repaired/`; the original run is never changed. It asks before each model call
(`--yes` skips the question) and stops when the checks pass, or after `--rounds` rounds (1 to 3, default 1).
One round is a single call with the whole app in it, a few cents on a cheap model. Anyone can clone the repo
and try it on their own key.

## How the router treats a prompt
- Agents are plain model calls. They **cannot run commands, open files or edit a repository**. The router adds a
  short note to every agent request saying so, and telling the agent to deliver all work as text, to write complete
  code where the task calls for it, and to mark anything it could not execute as "not executed."
- A project prompt reaches **every** agent, whether or not the agent's own prompt has a placeholder for it.
  Placeholders such as `{{PROJECT_DESCRIPTION}}` are filled when present; any placeholder whose name contains
  DESCRIPTION receives the project text. Other unfilled placeholders become the word `UNKNOWN`.
- Only `html`, `css`, `js` and `python` code blocks are saved as files, in a flat layout with no folders, and a
  later file with the same name overwrites an earlier one. Ask for each file in its own fenced block with the file
  name on the first line.
- If the Router sends the same agent back three times in a row, the run stops. The overall limit is `MAX_STEPS`.
- The project text goes into every model call, so a long prompt costs more. The router warns above 4,000
  characters; it is only a warning.

## Where things go
```
prompts/    the four engineering prompts (Ch 5 to 8)
examples/   a sample brief
docs/       the team project guide, workbook and templates
tests/      the test suite (fake model; nothing real is called)
output/     run results (git-ignored)
```

## Settings (`.env`)
`PROFILE` (`openai`, `groq`, `ollama` or a custom provider), `MODEL`, `REPLY_TOKENS`, `MAX_COST_USD` (default
2.00), `MAX_RUN_TOKENS` (default 1,000,000), `MAX_STEPS`, `INPUT_TOKEN_BUDGET`. See `.env.example`. Prices for
the estimates are in `prices.json`; they come from a third-party list, so check them against OpenAI's pricing page.

## Honest limits
The output is a **first draft** generated by a model. Someone must read it, test it, and fix it. A run that
"finishes" has not proven the app works, and the agents cannot execute code, so a passing run is not a
passing app. `check_app.py` is how you find out. The reviews and checks here look for signs in a prompt's text;
they are not grades.
