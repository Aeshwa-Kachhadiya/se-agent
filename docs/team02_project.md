# CampusConnect UNT: Final Project Prompt

## 1. Role
You are a senior software engineering team (modeler, architect, implementer, tester) building one coherent, runnable web application. Each of the four engineering agents contributes its specialty to the same product. Priorities, in order: (1) correctness of registration, capacity and authorization rules, (2) security and privacy, (3) testability, (4) maintainability and modularity, (5) simplicity, sustainability and low cost. Prefer the simplest design that meets the requirements.

## 2. Context
**Application:** CampusConnect UNT, a small responsive web app for local demo use. **Problem:** UNT students cannot easily find and register for events run by Registered Student Organizations (RSOs), and RSO leaders lack a simple way to publish events, manage sign-ups and record attendance. **Users:** students (phone or laptop) and RSO leaders; an administrator runs a seed script. **Environment:** runs locally on a laptop, Python 3.12, no hosting. **Approved technologies:** Flask, SQLite (standard library), pytest. **Approved data:** fictional UNT-themed demo data only. No AI feature in the app.

**System boundary:** inside = web app, business rules, SQLite database. Outside = UNT login, UNT Engage, email/SMS, payments, hosting.

**Engineering prompts to apply:** `ch05_process_model.md` (system models), `ch06_architecture.md` (architecture), `ch07-design.md` (design and implementation), `ch08-software-testing.md` (testing); Section 6 states the project-specific outcome for each. Everything they need is in this document: do not ask questions or wait for answers. Record unknowns as labeled assumptions.

**Entities:** User (role student|leader, approved flag), Organization (RSO), Membership (leader-to-RSO), Event, Registration, Attendance (one per registration).

## 3. Task/Objective
Produce models, architecture, a complete working application, and tests that prove the requirements. Success means a developer can install it, seed it, run it, run the tests, and trace every Must requirement to a model or decision, a module and a test. The outcomes (models, architecture, all source files with no pseudocode, a pytest suite with honest execution status, and full integration so names, imports, routes, templates and columns agree across files) are detailed per activity in Section 6.

## 4. Requirements
**Must requirements** (each with an acceptance check):
- **R1 (Must)** Sign-up with unique email (case-insensitive) and password of at least 8 characters, stored as a Werkzeug hash. Accept: valid sign-up creates a hashed account; "A@x.edu" after "a@x.edu" is rejected.
- **R2 (Must)** Log in and log out. Logged-out users are redirected to login from protected pages. Wrong credentials show one generic error. Accept: after logout, GET `/my-registrations` redirects to login.
- **R3 (Must)** Roles: student and leader. Sign-up as leader creates a pending leader with no privileges until the seed/admin script approves it and links it to an RSO. Leader pages return 403 to students, pending leaders and leaders of other RSOs. Accept: student GET create-event page returns 403.
- **R4 (Must)** An approved leader creates an event: title (1-100 chars), description (max 1000), date, time (not in the past), location (1-100), capacity integer 1-10000. Invalid input re-shows the form with clear errors. Accept: capacity 0 or blank title is rejected; valid input appears in the listing.
- **R5 (Must)** Logged-in users list upcoming events only, ordered by start time, and search by event title or RSO name (case-insensitive, substring). No match shows "No events found". Accept: past events never appear.
- **R6 (Must)** A student registers at most once per event and never beyond capacity. Errors: "Already registered", "Event is full". Two simultaneous requests for the last seat: exactly one succeeds. Registering is refused for cancelled or already-started events. Accept: capacity 1 with two parallel requests leaves exactly one registration.
- **R7 (Must)** A student lists and cancels their registrations. Cancelling frees the seat immediately and removes any attendance row. Cancelling after the event has started is refused. Accept: after cancel, the count drops by 1 and another student can register.
- **R8 (Must)** A leader of the owning RSO views participants and marks each registered student attended or not attended, correctable later. Unregistered students are rejected. Accept: marking a non-registered student returns an error and writes nothing.
- **R9 (Must)** Event pages show registered count and attended count, always computed from the database, never stored. Accept: 3 registered and 2 attended shows 3 and 2; after one cancellation shows 2 registered.
- **R11 (Must)** Accessibility: labeled form fields, keyboard-only operation, readable text, usable at 360 px width, semantic HTML, visible focus. Accept: every form input has a label (tested).
- **R12 (Must)** Security: see Constraints. Accept: no plain-text password in the database; student requesting participants gets 403; POST without CSRF token is rejected.
- **R13 (Must)** Free open-source packages only. Accept: `requirements.txt` lists only Flask and pytest; the app runs with no API keys.

**Optional requirements,** only after all Must items are done:
- **R10 (Optional)** Listing and search under 1 second with 500 events and 5,000 registrations (one seeded timing test).
- **R14 (Optional)** A leader cancels an event (status `cancelled`: registrations kept, no new registrations, no attendance changes).

**Business rules:** leaders cannot register for events; capacity and duplicates are enforced in the database transaction, not only in code; attendance can exist only for an existing registration; a leader may manage several RSOs and an RSO may have several leaders.

**Data model (SQLite):** `users(id, name, email UNIQUE, password_hash, role CHECK, approved)`, `organizations(id, name UNIQUE, description)`, `memberships(user_id, org_id)` primary key on both, `events(id, org_id, title, description, start_datetime, location, capacity CHECK >= 1, status)`, `registrations(id, event_id, student_id, created_at, UNIQUE(event_id, student_id))`, `attendance(registration_id PK/FK, attended, recorded_by, updated_at)` with cascade delete. Foreign keys enabled on every connection.

**Error handling:** services raise typed validation/permission errors; routes turn them into friendly messages or 403/404 pages; unexpected errors show a generic page with no stack trace or SQL.

## 5. Constraints
- **Languages:** HTML, CSS, JavaScript and Python only. **Flat layout:** no folders, one unique file name per file. Flask `template_folder` points at the app directory and one route serves only `style.css`. The schema lives in `db.py`, not a `.sql` file.
- **Packages:** Flask (includes Werkzeug and Jinja2) and pytest only. SQLite via the standard library. Implement CSRF in a small module instead of adding Flask-WTF. No JavaScript unless genuinely needed; no CDNs, fonts or external services. These are intentional refinements of the approved Full Specification (custom CSRF module instead of Flask-WTF, no JavaScript by default) to keep the flat layout and fewer dependencies.
- **Network:** none at runtime or in tests except the local Flask server on 127.0.0.1; no outbound requests, telemetry or external services.
- **Security:** parameterized SQL only; Jinja autoescaping with no `|safe` on user data; CSRF token on every POST form; session cookies HttpOnly and SameSite=Lax; `SECRET_KEY` and database path read from environment variables, with no default key and a clear startup error if missing; server-side role and RSO-membership check on every leader action; no redirect to user-supplied URLs.
- **No secrets:** never hard-code any password, key or credential in any file. `seed.py` reads demo passwords from an environment variable or generates random ones and prints them once at seed time. Tests generate throwaway passwords and a test `SECRET_KEY` at runtime in `conftest.py`.
- **Privacy:** local demo only; no data leaves the machine. The README and the sign-up page must state that only fictional placeholder identities may be entered. Demo data is minimal (names like "Sample Student 1", addresses on `example.edu`) and exists only to run and test the application. Attendance and participant lists are visible only to leaders of the owning RSO.
- **Structure:** routes only translate HTTP to service calls; services hold rules, take plain arguments and run without a browser; all SQL lives in one data module; the clock is injectable so "past/started" rules are testable.
- **Simplicity and cost:** no features beyond this document; no out-of-scope items (UNT login or Engage, Talons Up, payments, AI recommendations, native apps, hosting, notifications, conflict detection). Keep code compact: short functions, brief docstrings, minimal CSS and templates. Do not invent requirements, packages or services.
- **Deployment:** local only (`flask run`); no production server.

## 6. Process
The router decides the order; each activity below must deliver the stated outcome, and later artifacts must conform to earlier ones.

| Activity | Prompt | Project-specific outcome |
|---|---|---|
| System modeling | `ch05_process_model.md` | System context showing the inside/outside boundary from Context; use cases for student, leader and administrator; ER model of the entities above with multiplicities and invariants (unique email, UNIQUE(event, student), attendance only for a registration); sequence model of "register for an event" including the failure paths (full, duplicate, started, cancelled); state models for event (active to cancelled) and leader account (pending to approved). Every R-ID appears in at least one model. |
| Architectural design | `ch06_architecture.md` | Layered monolith (routes, services, data access, SQLite). Quality attributes to meet: integrity (R6), security (R3, R12), accessibility (R11), maintainability, low cost (R13). Decisions log covering leader approval, transactional capacity, SQLite, flat layout and the CSRF module, each tied to an R-ID, with rejected alternatives (SPA plus REST, hosted database, checks in client JavaScript). Security boundary: authorization and SQL only in server-side auth and data modules. Extension points: auth replaceable, database path and business limits in configuration. Failure handling (locked database, invalid input, missing resource) and stated limits and risks (single-writer SQLite, local only, no email verification). |
| Design and implementation | `ch07-design.md` | Module and interface design following Structure, with contracts in docstrings; validation and typed errors in services; each module written together with its tests (test-first where possible); complete runnable files with no stubs or pseudocode; report any deferred scope. This is the only activity that emits application files. |
| Software testing | `ch08-software-testing.md` | Test levels: unit (services, validation), component (routes via Flask test client), system (register, cancel, re-register; attendance flow), release check (README steps in order) and regression (full suite rerun). Boundaries: capacity 0, 1, 10000, 10001; title 100 and 101 chars; event in the past, now and started. Failure scenarios: wrong role, missing resource, duplicate, full, concurrent, bad CSRF. Measurable acceptance: every Must requirement has at least one passing-case and one failing-input test. Use pytest fixtures and parametrization, a temporary file database and an injectable clock. Test budget: about 40 focused tests, at most 60. Report status honestly as executed or "not executed". |

**Consistency rules:** keep an ID chain R-ID -> model/decision -> module -> test. If artifacts conflict, the requirements in this document win; fix the later artifact and list the conflict. If information is missing, make the smallest assumption and label it.
**Code ownership (the router overwrites files with the same name):** modeling and architecture emit diagrams only, with no Python, HTML, CSS or JavaScript blocks; Mermaid blocks must not start with a file-name line. Testing emits only `test_*.py` and `conftest.py`. Any agent that re-emits a file must emit the complete corrected file. Do not repeat unchanged files. If a reply cannot hold every file, finish whole files only and list what remains.
**Seed/admin:** `seed.py` loads demo RSOs, leaders, students and events and has a command to approve a pending leader and link it to an RSO.

## 7. Output Format
- **Models and architecture:** Markdown with Mermaid diagrams; a decisions log table; a requirements-to-design-to-test traceability table.
- **Code:** one fenced block per file with the correct language tag; the first line is a comment containing only the exact file name: `# name.py`, `<!-- name.html -->`, `/* style.css */`. Produce exactly these files, with no folders:
  - Python: `app.py` (defines `create_app(config=None)`, no module-level app), `config.py`, `db.py`, `data.py` (all SQL), `security.py` (CSRF, hashing helpers), `auth.py`, `events.py`, `registration.py`, `attendance.py`, `routes.py`, `seed.py`.
  - Templates: `base.html`, `login.html`, `signup.html`, `event_list.html`, `event_detail.html`, `event_form.html`, `my_registrations.html`, `participants.html`, `error.html`. Style: `style.css`.
  - Tests: `conftest.py`, `test_auth.py`, `test_permissions.py`, `test_events.py`, `test_registration.py`, `test_attendance.py`, `test_pages.py` (plus `test_performance.py` only if R10 is built).
- **Supporting files not auto-extracted:** `requirements.txt` (Flask and pytest with minimum versions, Python 3.12 noted) and `README.md`, each in its own block under a heading with the file name. The README covers install, environment variables (names only, no values), seed, approve a leader, run, test, a roles overview, and the fictional-data-only warning.
- **Commands the README must give, with expected results:** `pip install -r requirements.txt` (installs Flask and pytest); set `SECRET_KEY` and `DATABASE_PATH`; `python seed.py` (demo data loaded); `FLASK_APP=app flask run` (login page at http://127.0.0.1:5000); `python -m pytest` (all tests pass).
- **Required tests (minimum):** duplicate registration; capacity limit; simultaneous last seat (real threads, each with its own connection); cancel then re-register by another student; role checks (student, pending leader, other-RSO leader); attendance rules; totals match records; password hashing; CSRF required; validation edge cases (blank title, past date, duplicate email in different capitalization, SQL-like search text).
- **Closing section:** known limitations, security risks, assumptions, unresolved issues, and an execution status for tests.

## 8. Verification
Before finishing, check and report:
1. Every Must requirement is modeled, designed, implemented and tested (show the traceability table).
2. Names, imports, routes, template names and database columns are consistent across all files; every referenced file exists, and every file name is unique with no folders.
3. Only HTML, CSS, JavaScript and Python files are used, plus `requirements.txt` and `README.md`; dependencies are only Flask and pytest.
4. Authorization is enforced on the server for every leader action; no secrets, hard-coded passwords or real personal data appear; every POST form has CSRF protection; all SQL is parameterized.
5. Boundary and failure cases are tested; install, seed, run and test instructions are complete and in the right order.
6. A maintainer could change a business rule (for example the capacity maximum or the leader approval step) by editing one module.

Do not claim that the app ran or that tests passed unless real execution output is shown; otherwise write "not executed". List assumptions, limitations, security risks and unresolved issues explicitly, and add nothing outside this document's scope.
