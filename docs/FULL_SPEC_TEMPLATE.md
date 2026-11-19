# Full Spec: CampusConnect UNT

**Team:** Emmanuel Dickson, Aeshwa Kachhadiya, Kavya Balaji Singh, Darshil Amit Soni, Jacob Tandoh  **Date:** Nov 19, 2026  **Committer:** Aeshwa Kachhadiya

**Roles:** Product Owner Emmanuel Dickson | Process lead Aeshwa Kachhadiya | Architect Jacob Tandoh | Quality lead Kavya Balaji Singh | Prompt engineer Darshil Amit Soni

---

## 0. The idea (Chapter 1)
- **Main problem, and for whom:** UNT students lack a central, easy-to-use place for discovering Registered Student Organization (RSO) events and signing up for them. On the other side, RSO leaders need a straightforward way to announce events, manage who signs up, and track actual attendance.
- **Who is harmed if this app fails, is wrong, or leaks data?**
  - Students: a data leak would expose their names, emails, and event history. If the app drops a registration without telling them, they may turn up believing they have a place when they do not.
  - RSO leaders: inaccurate capacity or attendance numbers lead to poor planning and misleading reports.
  - Other organizations: one leader being able to view another RSO's attendance records would break their privacy.
- **The app must never:**
  - Keep any password in plain text.
  - Let a student get into leader-only features.
  - Let a leader view or modify another RSO's registrations or attendance.
  - Go over an event's capacity.
  - Include real student information (demo data is invented and UNT-themed).

## 1. Process and plan (Chapters 2 and 3)  Owner: Aeshwa Kachhadiya
- **Process model:** We follow incremental delivery with agile practices. The requirements are limited in number and unlikely to change much, but authorization and the registration rules are where the risk is. For that reason, rather than doing a single plan-driven build, we develop and test the riskiest flow (event, register, capacity) first and bring in the other features in later increments.
- **Practices we actually use:** issues tracked on a GitHub board, a short stand-up each week, sprints lasting one week, pull-request reviews (one approval required), automated tests run on every change, and a short retrospective when each sprint ends.
- **Definition of Done** (we treat a feature as done only if all of these hold):
  - [ ] It is merged into `main` through a pull request that has at least one approval.
  - [ ] `uv run pytest` passes, with tests covering the feature's Must-do requirement.
  - [ ] All inputs are validated, and errors are shown with a clear message.
  - [ ] Only the intended role can use it (students and leaders are kept out of each other's functions).
  - [ ] It can be used on a phone-width screen and entirely by keyboard.
  - [ ] Following the README on a clean setup still works.
- **Deployment decision:** The app is run **locally** (`flask run`) with made-up demo data. We do not host it, which keeps us inside the "free tools only" constraint. Hosting stays out of scope unless spare time remains.

| Sprint | Working software at the end | se-agent run? |
|---|---|---|
| 1 (Nov 19 to Nov 25) | Accounts, login/logout, roles, leader authorization, database schema, seeded demo data | Yes (run 1) |
| 2 (Nov 26 to Dec 2) | Leaders create events; students browse and search; registration with duplicate and capacity enforcement; students see and cancel their registrations | Yes (run 2) |
| 3 (Dec 3 to Dec 9) | Leaders see participants and take attendance; registration and attendance totals; accessibility check; README. Should-dos only if time is left | Yes (run 3) |

- **Biggest schedule risk and response:** Authorization and registration integrity may take more time than expected. Our response is to build them first (sprints 1 and 2), write their tests before or together with the code, and give up all Should-dos before any Must-do is cut.
- **Timeline:** Three sprints, one week long each: Sprint 1 Nov 19 to Nov 25, Sprint 2 Nov 26 to Dec 2, Sprint 3 Dec 3 to Dec 9. This answers open question 3 in the brief.
- **AI contribution:** AI produced the first draft of this section using the Project Brief and the professor's feedback, and later rephrased it. The team reviewed it and made no content changes.

## 2. Requirements (Chapter 4)  Owner (Product Owner): Emmanuel Dickson
**Stakeholders and what each wants:**

| Stakeholder | Wants |
|---|---|
| UNT students | Find events quickly from a phone or computer, register in just a few steps, cancel easily, and rely on their spot being real |
| RSO leaders | Announce events, know who registered, record attendance, and see correct totals |
| Course instructor / graders | A spec that can be traced, decisions that are justified, tests that can actually fail, and data handled safely |
| UNT / RSO advisors (indirect) | Student privacy kept safe; the app does not pose as an official system |
| Development team | A scope that is small enough to finish and test |

**User stories** (each with acceptance criteria):
1. As a student, I want to make an account and log in, so that I can register for events.
   - Accept: a valid sign-up goes through; an email already in use is rejected; an incorrect password shows an error; logout ends the session.
2. As an RSO leader, I want to create an event with a title, description, date, time, location, and capacity, so that students are able to find and join it.
   - Accept: the event is shown in the listing; any missing field or a capacity less than 1 is rejected.
3. As a student, I want to search upcoming events by event title or RSO name, so that I can get to relevant events quickly.
   - Accept: a "career" search returns only upcoming events that match; if there are no matches, "no events found" appears.
4. As a student, I want to register for an event, so that a spot is held for me.
   - Accept: the first registration succeeds; a repeat attempt shows a duplicate error; trying to register for a full event shows a capacity error.
5. As a student, I want to view and cancel my registrations, so that I can release my spot when I cannot attend.
   - Accept: once cancelled, the event leaves my list and the spot opens up for another student.
6. As an RSO leader, I want to see the registered students and record who attended, so that I can keep track of engagement.
   - Accept: the list is visible only to that RSO's leader; attendance can be marked only for registered students.
7. As an RSO leader, I want registration and attendance totals for every event, so that I can evaluate turnout.
   - Accept: totals stay equal to the stored records after registrations, cancellations, and attendance edits.

**Requirements table**

| ID | Type | Requirement (one testable sentence) | Priority | Acceptance test (input -> expected result) |
|---|---|---|---|---|
| R1 | F | A visitor can register an account as a student or as a pending leader, with an email that is not already used and a password of 8 or more characters. | Must | Valid sign-up -> account created and password saved as a hash; email already used -> error, no account created. |
| R2 | F | A user can log in and log out, and protected pages cannot be opened while logged out. | Must | Correct credentials -> session starts; incorrect password -> error; after logout, going to `/my-registrations` sends the user to login. |
| R3 | F | The system enforces roles: only approved RSO leaders can use leader functions, and only for the RSOs they are responsible for. | Must | Student opens the create-event page -> 403; leader of RSO A opens attendance for an event of RSO B -> 403. |
| R4 | F | An approved leader can create an event containing a title, description, date, time, campus location, and a capacity of at least 1. | Must | All fields valid -> event is listed; capacity 0 or a blank title -> validation error. |
| R5 | F | A logged-in user can see upcoming events and search for them by event title or RSO name. | Must | Search for "Data Science Club" -> only that RSO's events; past events are hidden. |
| R6 | F | A student can register for an event only once and never above its capacity, including when two requests arrive simultaneously. | Must | Register twice -> second one rejected; capacity 1 with two simultaneous requests -> exactly one succeeds. |
| R7 | F | A student can view their registrations and cancel any of them, which releases the spot immediately. | Must | Cancel -> no longer in the list, registered count decreases by 1, another student is now able to register. |
| R8 | F | A leader can view who is registered for their own events and mark each registered participant as attended or not attended. | Must | Mark attended -> stored; mark a student who is not registered -> rejected. |
| R9 | F | The event page shows a registered count and an attended count that both agree with the database. | Must | 3 registered, 2 attended -> page displays 3 and 2; after one cancellation -> displays 2 registered. |
| R10 | NF (performance) | With up to 500 events and 5,000 registrations, event listing and search return in under 1 second on a typical laptop. | Should | Seed that volume of data and time the request in a test -> under 1 s. |
| R11 | NF (usability / accessibility) | All forms are labeled, all pages can be used with only a keyboard, and the layout works at 360 px wide. | Must | Complete the register flow using only the keyboard; run an accessibility checker on the main pages -> no critical errors. |
| R12 | NF (security / privacy) | Passwords are stored hashed, session cookies are protected, all form inputs are validated, and attendance data can be seen only by the owning RSO's leaders. | Must | Check the database -> no plain-text passwords; student requests attendance data -> 403. |
| R13 | NF (cost) | The app uses free, open-source tools only, with no paid APIs or hosting. | Must | Dependency list includes only open-source packages; the app runs with no API keys. |

**Out of scope:**
- Linking to official UNT login systems, UNT Engage, or any university event system.
- Official RSO event approvals and Talons Up point awards.
- Payment handling and ticket sales.
- Event recommendations powered by AI.
- Native Android or iOS applications.
- Real student data; online hosting (unless it is added later).
- Detection of scheduling conflicts between events (see open questions).

**Requirements we removed as unnecessary, and why:**
- We **split** the brief's one "create accounts, log in, log out" requirement into R1, R2, and R3, since the feedback noted that it mixed several operations into one.

**Open questions and how we resolved them** (owner in brackets):
- May a leader manage more than one RSO, and may an RSO have more than one leader? Decision: yes to both, handled by a `memberships` table. [Architect]
- May attendance be corrected once it has been recorded? Decision: yes, by the owning leader, tracked with an `updated_at` timestamp. [Product Owner]
- What happens to registrations when a leader cancels an event? Decision: the event status is set to `cancelled`; registrations remain; attendance cannot be recorded. [Product Owner]
- Should the app notice when a student signs up for two events at the same time? Decision: not in this version; recorded as a Should/future item. [Product Owner]
- Exact sprint dates. Decision: three one-week sprints (see section 1). [Process lead]

**Check:** Vague words were replaced with things we can observe (for example, "fast" turned into "under 1 second with 500 events", and "secure" turned into hashed passwords, role checks, and 403 responses).
- **AI contribution:** AI split the brief's requirements, produced the first draft of the stories and tests, proposed answers to the open questions, and later rephrased the section. The team reviewed it and made no content changes.

## 3. Models (Chapter 5)  Owner (Architect): Jacob Tandoh

**Context model**
- **Inside the system:** the Flask web app (pages and routes), the business logic, and the SQLite database.
- **Outside the system (actors):** Student (browser), RSO leader (browser), and a system administrator who seeds the demo data and approves leaders (see D1).
- **Crossing the boundary:** HTTP requests and responses (forms and page views), the session cookie, and the demo data seed script.
- **Explicitly outside:** UNT login, UNT Engage, email or SMS services, and payment systems.

```mermaid
flowchart LR
  S[Student browser] -->|HTTP: browse, register, cancel| APP[CampusConnect UNT Flask app]
  L[RSO leader browser] -->|HTTP: create event, view participants, record attendance| APP
  A[Admin / seed script] -->|approve leaders, load demo data| APP
  APP --> DB[(SQLite database)]
```

**Use cases / sequence model for the most important story (register for an event)**

Use cases: Student: sign up, log in, browse and search, register, view registrations, cancel. Leader: log in, create event, view participants, record attendance, view totals.

```mermaid
sequenceDiagram
  participant St as Student
  participant UI as Flask route
  participant Svc as Registration service
  participant DB as SQLite
  St->>UI: POST /events/12/register
  UI->>UI: check logged in and role = student
  UI->>Svc: register(student_id, event_id)
  Svc->>DB: BEGIN IMMEDIATE
  Svc->>DB: count registrations for event 12
  alt count >= capacity
    Svc->>DB: ROLLBACK
    Svc-->>UI: error "Event is full"
  else already registered (UNIQUE violated)
    Svc->>DB: ROLLBACK
    Svc-->>UI: error "Already registered"
  else ok
    Svc->>DB: INSERT registration
    Svc->>DB: COMMIT
    Svc-->>UI: success
  end
  UI-->>St: page with message
```

**Class / data model** (relational)

```mermaid
erDiagram
  USERS ||--o{ MEMBERSHIPS : "leads (as leader)"
  ORGANIZATIONS ||--o{ MEMBERSHIPS : "has leaders"
  ORGANIZATIONS ||--o{ EVENTS : hosts
  USERS ||--o{ REGISTRATIONS : makes
  EVENTS ||--o{ REGISTRATIONS : receives
  REGISTRATIONS ||--o| ATTENDANCE : "may have"
  USERS {
    int id PK
    string name
    string email UK
    string password_hash
    string role "student | leader"
    int approved "0 or 1 (leaders start at 0)"
  }
  ORGANIZATIONS {
    int id PK
    string name UK
    string description
  }
  MEMBERSHIPS {
    int user_id FK
    int org_id FK
  }
  EVENTS {
    int id PK
    int org_id FK
    string title
    string description
    string start_datetime
    string location
    int capacity "CHECK >= 1"
    string status "active | cancelled"
  }
  REGISTRATIONS {
    int id PK
    int event_id FK
    int student_id FK
    string created_at
  }
  ATTENDANCE {
    int registration_id PK, FK
    int attended "0 or 1"
    int recorded_by FK
    string updated_at
  }
```

Rules in the data model:
- `REGISTRATIONS` carries `UNIQUE(event_id, student_id)`, so duplicates are blocked by the database.
- A leader is a `USERS` row whose `role = leader`, tied to one or more organizations via `MEMBERSHIPS`; an organization can have multiple leaders.
- Attendance hangs off a registration, which means attendance can only exist for a registered student.
- Capacity is enforced within the registration transaction (see section 4, D3).

**State model:**
- Event: `active` -> `cancelled`. Once an event is `cancelled`, it takes no new registrations and no attendance changes.
- Leader account: `pending` -> `approved`. Leader functions are unavailable to a pending leader (see D1).
- The app has no other modes.

**Consistency check:**
- Requirement R3 (roles) was initially missing from every model. We addressed this by adding `MEMBERSHIPS` and the `role`/`approved` fields to the data model.
- The state model's "cancelled event" was not backed by any requirement. We addressed this by adding the cancelled-event open question and edge-case tests (section 6).
- **AI contribution:** AI drafted the diagrams and rules and later rephrased the section. The team reviewed it and made no content changes.

## 4. Architecture (Chapter 6)  Owner (Architect): Jacob Tandoh
- **Pattern we chose:** A layered monolith within one Flask app: routes (presentation) -> service layer (business rules) -> data access (SQL) -> SQLite. The server renders the pages, and only light JavaScript is used.
- **Non-functional requirements that drove it:** R6 (integrity) and R12 (security) are the reason for the service layer and database constraints. R11 (usability) is the reason for server-rendered semantic HTML. R13 (cost) is the reason for SQLite and a local setup. R10 (performance) is simple to meet at this scale and did not shape the design.
- **Alternatives we rejected, and why:**
  - A standalone JavaScript front end with a REST API: adds more pieces to build and test, and nothing in the requirements needs it.
  - PostgreSQL or a hosted database: conflicts with R13 (free, no hosting) and makes setup harder.
  - Putting every check in JavaScript on the page: such checks cannot be relied on for R3 and R6.
- **AI use in the app:** None. Because the app has no AI feature, there is no model fallback and no cost per use. (AI only helps write code through se-agent.)

**Authentication and authorization design (professor's highest-priority item)**
- **Roles:** `student` and `leader`. Permissions:

| Action | Visitor | Student | Leader (own RSO) | Leader (other RSO) |
|---|---|---|---|---|
| Sign up / log in | Yes | n/a | n/a | n/a |
| Browse / search events | No (login required) | Yes | Yes | Yes |
| Register / cancel own registration | No | Yes | No | No |
| Create / edit event | No | No | Yes | No |
| View participants and totals | No | No | Yes | No |
| Record or correct attendance | No | No | Yes | No |

- **How an account becomes an RSO leader:** Selecting "leader" at sign-up does nothing more than create a **pending** leader request, which the app does **not** trust. Leader privileges are granted only once an administrator (or the seed script, for the demo data) approves the account and connects it to an organization in `memberships`. This closes the gap the feedback pointed out. Because official UNT verification is out of scope, this approval step plays the role the university would normally play.
- **Preventing students from reaching leader functions:** A server-side `@leader_required` check guards every leader route, and every route that deals with an event also verifies that the user is a member of that event's `org_id`. Otherwise, it responds with 403. Hiding buttons in the interface is just cosmetic.
- **Passwords and sessions:** Passwords are hashed using a salted algorithm (Werkzeug `generate_password_hash`). Flask signed session cookies are set with `HttpOnly` and `SameSite=Lax`. The secret key is read from an environment variable and is never committed. All POST forms include a CSRF token. The session is ended at logout.

**Registration integrity design (professor's second priority item)**
- Duplicate prevention: `UNIQUE(event_id, student_id)` in the database.
- Capacity: each registration runs inside a SQLite `BEGIN IMMEDIATE` transaction that counts existing registrations and inserts only if `count < capacity`. Because SQLite allows just one writer at a time, two simultaneous requests for the last seat can never both go through.
- Cancellation: deleting the registration (together with its attendance row) makes the spot available immediately; cancellation is blocked after the event has started.
- Proof: a test fires two registrations in parallel at an event with capacity 1 and asserts that exactly one wins (section 6).

**Decisions log**

| # | Decision | Alternatives | Reason (tie to an R-number) | Consequence |
|---|---|---|---|---|
| D1 | New leader accounts are pending until an admin or the seed script approves them | Trust the "leader" choice at sign-up; invite code | R3, R12: letting users choose their own role would let anyone view attendance data | Adds a small admin approval step and needs demo seed data |
| D2 | Layered Flask monolith with pages rendered on the server | SPA plus REST API | R11, R13: fewer pieces to test and keep accessible | Interface is less dynamic; actions cause page reloads |
| D3 | Capacity and duplicates enforced by a database transaction plus a UNIQUE constraint | Checking only in Python before inserting | R6: checking and then inserting in code can race | SQLite's write lock processes registrations one by one, which is fine at our scale |
| D4 | SQLite run locally, with no hosting | Hosted PostgreSQL | R13: free and easy to set up | Not available to real users online; deployment is left for future work |
| D5 | Attendance saved per registration, and correctable by the owning leader | An independent attendance list | R8, R9: totals remain consistent with registrations | Cancelling a registration also deletes its attendance row |

- **AI contribution:** AI proposed D1 to D5 and the transaction design, and later rephrased the section. The team reviewed it and made no content changes.

## 5. Design and implementation (Chapter 7)  Owner: Darshil Amit Soni
- **Modules, and the owner of each:**

| Module | Owner | Responsibility |
|---|---|---|
| `app/__init__.py`, `config.py` | Emmanuel Dickson | Flask app factory, configuration, loading the secret key from the environment |
| `app/db.py`, `schema.sql`, `seed.py` | Jacob Tandoh | Managing connections, the schema and its constraints, fictional UNT-themed demo data |
| `app/auth.py` | Aeshwa Kachhadiya | Sign-up, login, logout, password hashing, `@login_required`, `@leader_required`, org-membership check |
| `app/events.py` (routes) + `services/event_service.py` | Emmanuel Dickson | Event creation, listing and searching upcoming events |
| `services/registration_service.py` | Darshil Amit Soni | Registration, cancellation, capacity and duplicate rules (run as a transaction) |
| `services/attendance_service.py` | Kavya Balaji Singh | Taking and correcting attendance, working out totals |
| `templates/`, `static/` | Darshil Amit Soni | Accessible HTML, CSS, and minimal JavaScript |
| `tests/` | Kavya Balaji Singh | Unit, component, and system tests |

- **Where the logic lives apart from the display:** in `services/`. Each service takes simple arguments (user id, event id) and returns a result or raises a validation error, which lets us unit-test it without a browser. Routes do nothing but turn HTTP requests into service calls.
- **Design patterns:** Application factory (Flask), service layer, and decorators used for access control. Others: none at this point.
- **Code or libraries to reuse, with licenses:** Flask (BSD-3-Clause), Werkzeug (BSD-3-Clause), Jinja2 (BSD-3-Clause), pytest (MIT), Flask-WTF for CSRF (BSD-3-Clause). SQLite is public domain. The final list is maintained in the repo's requirements file.
- **Branching and review rule:** develop on feature branches, merge into `main` through a pull request, require one approval from a teammate other than the author, and make sure `uv run pytest` is green before merging. AI-generated code goes through the same review as any other code (the reviewer has to be able to explain it).
- **Technical debt we are knowingly accepting:** no hosting or production server; no email verification; no password reset; a simple admin approval (a script or a minimal admin page); no scheduling-conflict detection.
- **AI contribution:** AI proposed the module split and later rephrased the section. The team reviewed it and made no content changes.

## 6. Testing (Chapter 8)  Owner (Quality lead): Kavya Balaji Singh
**Requirement-to-test map**

| Requirement | Test (file::name) | Type | How we will check it can fail |
|---|---|---|---|
| R1 | `tests/test_auth.py::test_signup_hashes_password`, `::test_duplicate_email_rejected` | unit / component | Store the raw password temporarily; the test should fail |
| R2 | `tests/test_auth.py::test_login_logout`, `::test_protected_page_requires_login` | component | Take out `@login_required`; the test should fail |
| R3 | `tests/test_permissions.py::test_student_cannot_create_event`, `::test_leader_cannot_access_other_rsos_attendance`, `::test_pending_leader_has_no_privileges` | component | Take out the org-membership check; the test should fail |
| R4 | `tests/test_events.py::test_create_event_valid`, `::test_capacity_below_one_rejected` | unit | Take out the capacity validation; the test should fail |
| R5 | `tests/test_events.py::test_search_by_title_and_rso`, `::test_past_events_hidden` | unit | Break the search filter; the test should fail |
| R6 | `tests/test_registration.py::test_duplicate_registration_rejected`, `::test_capacity_never_exceeded`, `::test_two_simultaneous_requests_last_seat` | unit / component | Take out the UNIQUE constraint or the transaction; the tests should fail |
| R7 | `tests/test_registration.py::test_cancel_frees_spot` | component | Leave out the delete on cancel; the test should fail |
| R8 | `tests/test_attendance.py::test_mark_attendance_registered_only`, `::test_attendance_correction` | component | Let unregistered students through; the test should fail |
| R9 | `tests/test_attendance.py::test_totals_match_records` | system | Hard-code a total; the test should fail |
| R11 | `tests/test_pages.py::test_forms_have_labels` (+ manual keyboard check) | system / user | Take out a label; the test should fail |
| R12 | `tests/test_auth.py::test_no_plaintext_passwords`, `::test_csrf_required` | component | Switch off hashing/CSRF; the test should fail |

**The three most important tests, in plain language:**
1. Two students try to register for a capacity-1 event at the exact same time -> one succeeds, the other is told the event is "full", and the database contains a single registration.
2. A student (or a leader from another RSO) tries to open an event's participant list or attendance page -> they are denied (403) and receive no data.
3. One student registers and cancels, then a second student registers for the open spot -> the second registration goes through and the registered count stays at or below capacity.

- **Edge cases we will try to break each Must-do with:** capacity set to 0, a negative value, or an extremely large value (1,000,000); a blank title or description; past dates; very long text; the same email with different capitalization; a blank search; registering for a cancelled event or one that has already begun; marking attendance for a student who has cancelled; two leaders editing attendance at the same time; SQL-like input in search fields.
- **User testing:** 3 to 5 classmates from outside the team (including at least one phone user and one keyboard-only user). Our goal is to learn whether they can find, register for, and cancel an event on their own, and whether the forms and error messages are easy to understand. Planned for sprint 3 (Dec 3 to Dec 9).
- **Deliberately not testing:** fine visual styling; performance past the R10 check; real UNT data or login; load from many real users at once (SQLite single-machine demo scope).
- **Test command:** `uv run pytest`
- **AI contribution:** AI drafted the test list and the "how it can fail" checks, and later rephrased the section. The team reviewed it and made no content changes.

## 7. Evolution (Chapter 9)  Owner: Aeshwa Kachhadiya
- **Most likely future change:** moving the app online and swapping our own accounts for UNT login (or, at minimum, adding email verification), and also adding reminders for events students have registered for.
- **Impact analysis:**
  - Modules: `auth.py` (the login method), `config.py` and `db.py` (a hosted database), and maybe a new reminder/notification module.
  - Models: an external login provider is added to the context model; `external_id` or `email_verified` is added to the data model.
  - Requirements: R1, R2, R3, R12, and R13 are affected (cost and hosting).
  - Tests: auth and permission tests are affected; registration, attendance, and event tests should remain unchanged.
  - Rough time: approximately 1 to 2 weeks for the login change and hosting, and approximately 3 to 5 days for reminders. These are rough figures.
- **Design choice today that makes it easier:** route all authentication through `auth.py` and `@login_required`/`@leader_required`, keep every SQL statement in the data layer so a database change happens in one place, and load the database path and secret key from configuration.
- **AI contribution:** AI proposed the change and the estimates, and later rephrased the section. The team reviewed it and made no content changes.

## 8. Decisions we are least sure about
(We expect questions on these.)
- D1: Is admin approval of leaders practical for a student project, or would an invite code for each RSO be easier while still being safe enough?
- D3: Does SQLite's single-writer transaction actually prevent overselling in our Flask setup, and do our concurrency tests truly demonstrate it (threads compared with real parallel processes)?
- Whether leaders should be allowed to correct attendance with no time limit, or only for a set period after the event.
- Whether keeping a single registration table and deleting on cancel throws away useful history (adding a `status` column might work better).
- Local-only deployment: is it sufficient to demonstrate the project?

## 9. Run plan and cost (se-agent)  Owner (Prompt engineer): Darshil Amit Soni
- **Prompts in `prompts/` we will use, in order:**
  1. `prompts/CH5_System_Modeling.md`: system models (context, use case, sequence, class, state) generated from the Run Brief.
  2. `prompts/CH6_Architectural_Design.md`: architecture record (layered Flask monolith, module decomposition).
  3. `prompts/CH7_OO_Detailed_Design.md`: detailed class and interface design covering auth, events, registration, and attendance.
  4. `prompts/CH8-9_Testing_and_Evolution.md`: test plan (duplicates, capacity, last seat, role checks) and evolution plan.

  At each step, the router selects a prompt based on its Role and Task, so this list shows the order we plan for rather than a fixed sequence.
- **Model:** `gpt-6-luna` for iteration; we will check before switching to a stronger model.
- **Planned runs (default: one per sprint):**

| Run | Sprint | Prompts (focus) | Model | Estimated cost (`uv run python cost_estimate.py docs/RUN_BRIEF.md`) |
|---|---|---|---|---|
| 1 | 1 | CH5, CH6 | gpt-6-luna | $0.02 typical (range $0.01 to $0.05) |
| 2 | 2 | CH7 | gpt-6-luna | $0.02 typical (range $0.01 to $0.05) |
| 3 | 3 | CH8-9 | gpt-6-luna | $0.02 typical (range $0.01 to $0.05) |

- **Cost estimate details:** 4 prompt files (around 4,811 tokens each) and the Run Brief (around 1,077 tokens). A single full run comes to about 138,000 tokens typically (6 steps), 69,000 in a light run (4 steps), and 280,000 in a heavy run (8 steps). Across all three runs, that is about $0.06 typically and $0.15 at the most. Prices come from `prices.json` as of 2026-10-20. After every real run, we will log the actual usage with `--measured-in` / `--measured-out`.
- **Before we request a run, we confirmed:**
  - [x] `uv run pytest` passes (143 passed, Nov 19, 2026).
  - [x] The Run Brief is no longer than 4,000 characters (3,769).
  - [x] Each prompt uses the 8-section template (Role, Context, Task/Objective, Requirements, Constraints, Process, Output Format, Verification).
- **How AI-generated code is reviewed:** before merging, a teammate reads each diff, runs the tests, and manually checks the permission and capacity rules.

## 10. Run Brief
The Run Brief lives in its own **separate file**: `docs/RUN_BRIEF.md`.

- **Characters in our Run Brief:** 3,769 (out of a 4,000 limit)
- **What we cut to fit, and why it was safe to cut:** the process reasoning, the stakeholder table, the diagrams, the decision log, and lengthy explanations. The agents need only the Must-dos, constraints, quality rules, and acceptance checks, and every one of those is still included in plain words.

## 11. Presentation notes (six beats; every member speaks)

| Beat | Who | One sentence we will say |
|---|---|---|
| 1. Problem, user, Must-dos (Ch 4) | Emmanuel Dickson | UNT students struggle to find and register for RSO events, so CampusConnect gives leaders a place to post events and students a way to sign up, with nine testable Must-dos. |
| 2. Process choice and Definition of Done (Ch 2, 3) | Aeshwa Kachhadiya | We deliver in three incremental sprints, tackling the riskiest workflow first, and no feature is done until it is reviewed, tested, role-checked, and accessible. |
| 3. Context model and one more model (Ch 5) | Emmanuel Dickson | Our context model shows students, leaders, and an admin using one Flask app backed by SQLite, and our ER model shows the links between users, RSOs, events, registrations, and attendance. |
| 4. One architecture decision: chosen, rejected, which requirement forced it (Ch 6) | Jacob Tandoh | Capacity and duplicates are enforced by a database transaction instead of Python code alone, since R6 requires that two students can never both claim the last seat. |
| 5. Three most important tests, and how we know they can fail (Ch 8) | Kavya Balaji Singh | Our key tests are the last-seat race, denying access to the wrong roles, and cancel-then-reregister, and we prove each can fail by removing the rule it guards. |
| 6. Likely change, Run Brief, cost plan (Ch 9, 4) | Darshil Amit Soni | Our most likely change is hosting plus UNT login, which touches only the auth and config modules, and section 9 shows the cost of our three se-agent runs on gpt-6-luna. |
