# Team Workbook: CampusConnect UNT

> **How this was filled:** drafted by AI from the team's `FULL_SPEC_1.md` and `RUN_BRIEF_1.md` (Nov 19, 2026). Anything that depends on things that have not happened yet, or on facts not in those files, is marked **TEAM TO FILL**. Do not leave those blank, and do not invent results. Date and initial each entry you complete.

**Team name:** 02 **App:** CampusConnect UNT
**Members & roles:** Emmanuel Dickson (Product Owner, committer) | Aeshwa Kachhadiya (Process lead) | Jacob Tandoh (Architect) | Kavya Balaji Singh (Quality lead) | Darshil Amit Soni (Prompt engineer)

---
## 0. Charter (Ch 2, 3)
- **Process model chosen and why:** Incremental delivery with agile practices. Requirements are small and fairly stable, but registration rules and authorization are risky, so the team builds and tests the riskiest workflow (event, register, capacity) first and adds the rest in later increments instead of one big plan-driven build.
- **Agile practices we use:** ☑ user stories ☑ sprints (three one-week sprints) ☑ weekly stand-up ☑ retrospective (end of each sprint) ☑ pair/peer review (pull request, one approval) ☑ CI tests (automated tests on every change)
- **Definition of Done:** a feature is done only when (1) merged to `main` by pull request with at least one approval; (2) `uv run pytest` passes, including a test for the feature's Must-do requirement; (3) inputs are validated and failures show a clear message; (4) it works for the correct role only; (5) it works at phone width and by keyboard alone; (6) README steps still work on a clean setup.
- **How we communicate / meeting times:** GitHub board with issues; short weekly stand-up. Meeting day and time: **TEAM TO FILL**. Chat tool: **TEAM TO FILL**.
- **How we resolve disagreements:** **TEAM TO FILL** (for example: discuss, then the owner of that area decides, then the Product Owner breaks ties).
- **AI-use rules we agree to (Guide §5):** AI may draft requirements, models, tests and code from our own prompts. Every deliverable carries an "AI contribution" note. No unreviewed output is submitted, AI use is never hidden, and no secrets go into prompts or briefs. A teammate reads every AI-generated diff, runs the tests and checks permission and capacity rules by hand. The reviewer must be able to explain the code.

## 1. Requirements (Ch 4)
| ID | Type | Requirement | Priority | Acceptance test | Owner |
|---|---|---|---|---|---|
| R1 | F | Visitor creates a student or leader-pending account with unique email and password of 8+ characters. | Must | Valid sign-up stores a hashed password; duplicate email is rejected. | Aeshwa |
| R2 | F | Log in and log out; logged-out users cannot open protected pages. | Must | Wrong password shows an error; after logout `/my-registrations` redirects to login. | Aeshwa |
| R3 | F | Only an approved leader can use leader functions, and only for RSOs they manage. | Must | Student gets 403 on create-event; RSO A leader gets 403 on RSO B attendance. | Aeshwa |
| R4 | F | Approved leader creates an event (title, description, date, time, location, capacity 1+). | Must | Valid event is listed; capacity 0 or blank title is rejected. | Emmanuel |
| R5 | F | Logged-in user views upcoming events and searches by title or RSO name. | Must | Search "Data Science Club" returns only its events; past events hidden. | Emmanuel |
| R6 | F | Student registers once, never beyond capacity, even with simultaneous requests. | Must | Second attempt rejected; capacity 1 with two simultaneous requests gives exactly one success. | Darshil |
| R7 | F | Student views and cancels registrations; cancelling frees the spot at once. | Must | Cancel lowers the registered count by 1 and another student can register. | Darshil |
| R8 | F | Leader views participants of own events and marks attended or not attended. | Must | Attendance saved; marking a non-registered student is rejected. | Kavya |
| R9 | F | Event page shows registered and attended counts matching the database. | Must | 3 registered, 2 attended shows 3 and 2; after a cancellation shows 2 registered. | Kavya |
| R10 | NF (performance) | Listing and search respond in under 1 second with 500 events and 5,000 registrations. | Should | Seed that data and time the request in a test. | Kavya |
| R11 | NF (accessibility) | Labeled forms, keyboard-only use, usable at 360 px width. | Must | Tab through the register flow; accessibility checker shows no critical errors. | Darshil |
| R12 | NF (security/privacy) | Hashed passwords, protected cookies, validated inputs, attendance visible only to the owning RSO's leaders. | Must | No plain-text passwords in the database; student gets 403 on attendance data. | Jacob |
| R13 | NF (cost) | Free, open-source tools only; no paid APIs or hosting. | Must | Dependency list is open source; app runs with no API keys. | Emmanuel |

- **Stakeholders & what each wants:** Students want fast event discovery on a phone or computer, simple registration and cancelling, and a spot they can trust. RSO leaders want to publish events, know who registered, record attendance and see accurate totals. Instructor/graders want a traceable spec, justified decisions, tests that can fail and safe data handling. UNT/RSO advisors (indirect) want student privacy protected and no impersonation of an official system. The development team wants a scope small enough to finish and test.
- **Ambiguities / questions for the customer (and how resolved):** Can a leader manage more than one RSO, and can an RSO have several leaders? Yes to both, through `memberships`. Can attendance be corrected? Yes, by the owning leader, with `updated_at`. What happens to registrations when a leader cancels an event? Status becomes `cancelled`, registrations are kept, attendance cannot be recorded. Detect two events at the same time? Not in this version. Sprint dates? Three one-week sprints.
- **Requirements removed as unnecessary and why:** None removed. The brief's single "accounts, log in, log out" requirement was split into R1, R2 and R3 because it combined several operations.
- **AI contribution note:** AI split the brief's requirements, drafted the stories and tests and proposed the open-question answers. The team reviewed it and made no changes.

## 2. Models (Ch 5)
- **Context model:** `docs/FULL_SPEC_1.md`, section 3 (flowchart: student, leader and admin/seed script talk to the Flask app, which uses SQLite).
- **Use cases / sequence models:** `docs/FULL_SPEC_1.md`, section 3 (sequence diagram for "register for an event" with the `BEGIN IMMEDIATE` capacity check).
- **Class (structural) model:** `docs/FULL_SPEC_1.md`, section 3 (ER diagram of users, organizations, memberships, events, registrations, attendance).
- **State (behavioral) model:** event `active` -> `cancelled`; leader account `pending` -> `approved`.
- **Inconsistencies found and how resolved:** R3 (roles) appeared in no model at first, so `memberships` and the `role`/`approved` fields were added. The "cancelled event" state had no requirement, so the cancelled-event open question and edge-case tests were added.
- **Models produced by the final se-agent run:** link or file name **TEAM TO FILL after the run**.

## 3. Architecture (Ch 6)
- **Chosen pattern:** layered monolith in one Flask app: routes -> service layer -> data access (SQL) -> SQLite, with server-rendered pages.
- **Non-functional requirements that drove it:** R6 and R12 drove the service layer and database constraints; R11 drove server-rendered semantic HTML; R13 drove SQLite and local running. R10 drove nothing special at this size.
- **Alternatives rejected and why:** a separate JavaScript front end with REST API (more parts to test, no requirement needs it); PostgreSQL or hosted database (breaks R13 and adds setup); all checks in browser JavaScript (cannot be trusted for R3 and R6).

| # | Decision | Alternatives | Reason | Consequence |
|---|---|---|---|---|
| D1 | Leaders start pending; admin/seed script approves | Trust "leader" at sign-up; invite code | R3, R12: self-selected roles would expose attendance data | Needs a small approval step and seed data |
| D2 | Layered Flask monolith, server-rendered | SPA plus REST API | R11, R13: fewer parts to test and keep accessible | Less dynamic UI; page reloads |
| D3 | Capacity and duplicates in the DB transaction plus UNIQUE | Check only in Python before insert | R6: check-then-insert can race | SQLite write lock serializes registrations; fine at this scale |
| D4 | SQLite, local run, no hosting | Hosted PostgreSQL | R13: free, simple | Not usable online; deployment is future work |
| D5 | Attendance per registration, correctable by owning leader | Free-standing attendance list | R8, R9: totals stay consistent | Cancelling a registration also deletes its attendance row |

- **AI model/service in the app:** none, so no failure fallback and no per-use cost. AI is only used to help write the code through se-agent.
- **Flat-file adaptation for the final run (added):** the final prompt requires a flat layout with no folders, so Flask templates and the CSS file live beside the Python files, and CSRF is a small hand-written module instead of Flask-WTF to keep dependencies to Flask and pytest.

## 4. Design & implementation (Ch 7)
- **Modules and who owns each:** `app/__init__.py` and `config.py` (Emmanuel); `db.py`, schema, `seed.py` (Jacob); `auth.py` (Aeshwa); `events.py` and `event_service.py` (Emmanuel); `registration_service.py` (Darshil); `attendance_service.py` (Kavya); templates and static files (Darshil); tests (Kavya). In the generated flat layout the same modules become top-level files.
- **Patterns used and where:** application factory (Flask), service layer, decorators for access control (`@login_required`, `@leader_required`).
- **Reused code / libraries and licenses:** Flask, Werkzeug, Jinja2 (BSD-3-Clause), pytest (MIT), SQLite (public domain). Flask-WTF (BSD-3-Clause) was in the spec but is replaced by a hand-written CSRF module in the final prompt.
- **Branching & review rules:** feature branches; pull request into `main`; one approval from a teammate who did not write it; tests green before merge; AI-generated code reviewed like any other.
- **Technical debt knowingly taken on:** no hosting or production server; no email verification; no password reset; simple admin approval by script; no scheduling-conflict detection; no rate limiting on login.

## 5. Testing (Ch 8)
Status: the app has **not been generated or executed yet**, so "Passes?" cannot be filled honestly. Update this column after the instructor's run or your own run.

| Requirement | Test (file::name) | Type | Passes? | Does it fail when code is broken? (planned check) |
|---|---|---|---|---|
| R1 | `test_auth.py::test_signup_hashes_password`, `::test_duplicate_email_rejected` | unit/component | TEAM TO FILL | Store the raw password; test must fail |
| R2 | `test_auth.py::test_login_logout`, `::test_protected_page_requires_login` | component | TEAM TO FILL | Remove `@login_required`; test must fail |
| R3 | `test_permissions.py::test_student_cannot_create_event`, `::test_leader_cannot_access_other_rsos_attendance`, `::test_pending_leader_has_no_privileges` | component | TEAM TO FILL | Remove the membership check; test must fail |
| R4 | `test_events.py::test_create_event_valid`, `::test_capacity_below_one_rejected` | unit | TEAM TO FILL | Remove capacity validation; test must fail |
| R5 | `test_events.py::test_search_by_title_and_rso`, `::test_past_events_hidden` | unit | TEAM TO FILL | Break the search filter; test must fail |
| R6 | `test_registration.py::test_duplicate_registration_rejected`, `::test_capacity_never_exceeded`, `::test_two_simultaneous_requests_last_seat` | unit/component | TEAM TO FILL | Remove UNIQUE or the transaction; tests must fail |
| R7 | `test_registration.py::test_cancel_frees_spot` | component | TEAM TO FILL | Skip the delete on cancel; test must fail |
| R8 | `test_attendance.py::test_mark_attendance_registered_only`, `::test_attendance_correction` | component | TEAM TO FILL | Allow unregistered students; test must fail |
| R9 | `test_attendance.py::test_totals_match_records` | system | TEAM TO FILL | Hard-code a total; test must fail |
| R11 | `test_pages.py::test_forms_have_labels` plus manual keyboard check | system/user | TEAM TO FILL | Remove a label; test must fail |
| R12 | `test_auth.py::test_no_plaintext_passwords`, `::test_csrf_required` | component | TEAM TO FILL | Disable hashing or CSRF; tests must fail |

Test file names above are from the Full Spec. In the flat layout they are the same names without the `tests/` folder.
- **Test command:** `uv run pytest` (the generated README may give `python -m pytest`; use whichever the README says). **Not tested on purpose:** visual styling details, performance beyond R10, real UNT data or login, load with many real concurrent users.
- **User testing:** planned for Sprint 3 (Dec 3 to Dec 9) with 3 to 5 classmates outside the team, at least one on a phone and one keyboard-only. Goal: can they find, register for and cancel an event without help, and are forms and errors clear? Who and what they struggled with: **TEAM TO FILL**.
- **Bugs found after "done" and their cause:** **TEAM TO FILL**.

## 6. Evolution & retrospective (Ch 9)
- **Most likely future changes:** deploy online and replace own accounts with UNT login (or at least add email verification); add reminders for registered events.
- **Impact analysis (planned):** modules `auth`, `config`, `db`, plus a possible new reminder module; context model gains an external login provider; data model gains `external_id` or `email_verified`; requirements R1, R2, R3, R12, R13 change; auth and permission tests change while registration, attendance and event tests should not. Rough estimate: 1 to 2 weeks for login and hosting, 3 to 5 days for reminders.
- **Change request carried out (what, files touched, how long):** **TEAM TO FILL.** The Full Spec only plans this. The guide expects one realistic change to be carried out, for example adding the optional "leader cancels event" feature (R14) or a time limit on attendance corrections.
- **What would have made the change easier:** **TEAM TO FILL after the change.** Design choices already made to help: authentication kept behind one module, all SQL in one data layer, database path and secret key read from configuration.

## 7. AI & prompt log
| Run # | Date | Prompts used | Model | Tokens / cost | What was useful | What was wrong / rejected |
|---|---|---|---|---|---|---|
| Plan 1 | Sprint 1 | Modeling, architecture | gpt-6-luna | est. about $0.02 typical | TEAM TO FILL | TEAM TO FILL |
| Plan 2 | Sprint 2 | Design and implementation | gpt-6-luna | est. about $0.02 typical | TEAM TO FILL | TEAM TO FILL |
| Plan 3 | Sprint 3 | Testing | gpt-6-luna | est. about $0.02 typical | TEAM TO FILL | TEAM TO FILL |
| Final | TEAM TO FILL (instructor runs it) | Final prompt `teamXX_project.md` with the four engineering prompts | per instructor | cost estimator range on `gpt-6-luna`: about $0.01 light to $0.05 heavy | TEAM TO FILL after the run | TEAM TO FILL after the run |

Rows 1 to 3 are the Full Spec's plan; replace "est." with the measured numbers (`cost_estimate.py --measured-in/--measured-out`) for any run that actually happened, and delete rows that did not.
- **Changes we made to our prompts after reviewing runs and why:** the Run Brief was cut to 3,769 characters because the brief is sent with every model call. For the final project the prompt became a full eight-section document (about 11,900 characters) with a flat-file code rule, because the router only extracts html, css, js and py blocks and later steps overwrite files of the same name. More changes after real runs: **TEAM TO FILL**.

## 8. Sprint retrospectives
| Sprint | Went well | Went badly | One improvement we will try |
|---|---|---|---|
| 1 (Nov 19 to Nov 25) | TEAM TO FILL | TEAM TO FILL | TEAM TO FILL |
| 2 (Nov 26 to Dec 2) | TEAM TO FILL | TEAM TO FILL | TEAM TO FILL |
| 3 (Dec 3 to Dec 9) | TEAM TO FILL | TEAM TO FILL | TEAM TO FILL |

## 9. Final demo checklist
☐ App runs from the README steps on a clean machine ☐ Tests pass ☐ Each requirement traced to a test ☐ Every team member can explain the architecture ☐ AI contribution notes complete ☐ No secrets in the repo history

Only tick these after you have checked them yourselves.
