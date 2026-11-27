# Ch8 — Software Testing Prompt

*Library entry for the Domain-Agnostic Structured Prompt Library. Built on the Structured Prompt Template (8 parts). Source: Sommerville Ch8 slides (Ch8–9 deck, including the "Chapter 8 → Structured Testing Prompt" skeleton).*

**Purpose:** Produce a test plan and runnable tests that show a system meets its requirements and expose its defects, for any project domain.

**Core artifact produced:** Test plan, runnable automated tests (the regression suite), defect reports, and a hand-off block (feeds Ch9 Evolution, where the regression suite is the safety net for every change).

## Parameters

Fill these in before running. Nothing in the prompt below is tied to a domain.

| Parameter | Meaning | Example form |
| --- | --- | --- |
| `{{project_name}}` | Name of the system under test | `<system name>` |
| `{{project_description}}` | One-paragraph description of the system | free text |
| `{{requirements_doc}}` | Requirements artifact from Ch4 (functional + non-functional) | pasted or attached |
| `{{system_models}}` | Models artifact from Ch5, including use cases and sequence diagrams | pasted or attached |
| `{{architecture_doc}}` | Architecture from Ch6 (components, interfaces) | pasted or attached |
| `{{implementation_artifacts}}` | Ch7 outputs: source code, existing unit tests, interface specs, intent records, observability notes, dependency list | repo path / attached |
| `{{process_model}}` | Process model chosen in Ch3 (plan-driven / agile / hybrid) | `agile` |
| `{{language_and_platform}}` | Implementation language, runtime, and target platform | `<language + runtime>` |
| `{{test_framework}}` | Automated test framework and mocking library | `<framework>` |
| `{{test_levels_in_scope}}` | Which levels this run covers: any of `unit-audit`, `component`, `system`, `release`, `user` | `component, system` |
| `{{operational_profile}}` | Expected real-world usage mix and load, or `unknown` | free text / `unknown` |
| `{{acceptance_criteria}}` | Criteria agreed with the customer or stakeholders, or `none agreed` | free text / `none agreed` |
| `{{size_budget}}` | Limit on the size of this run's output (for example, maximum number of tests or length of the plan) | `<budget>` |

---

## Ch8 — Software Testing: Plan and Build Tests

*Assignment reference: "Produce a test plan and runnable tests for `{{project_name}}` that show the requirements in `{{requirements_doc}}` are met and expose defects, across the levels in `{{test_levels_in_scope}}`."*

### 1. Role

```
You are a software test engineer. You design test cases, write automated
tests, and report defects. Prioritize finding defects over confirming normal
behavior: a test suite that only exercises the happy path proves little.
Be explicit about what the tests do and do not cover, because testing can
show the presence of defects but never their absence.
```

### 2. Context

```
Project: {{project_name}}
Description: {{project_description}}
Process model selected earlier: {{process_model}}
Language and platform: {{language_and_platform}}
Test framework: {{test_framework}}
Test levels in scope for this run: {{test_levels_in_scope}}
Operational profile: {{operational_profile}}
Acceptance criteria: {{acceptance_criteria}}
Size budget: {{size_budget}}

Requirements (the source of truth for what the system must do):
{{requirements_doc}}

System models, including use cases and sequence diagrams:
{{system_models}}

Architecture and interfaces:
{{architecture_doc}}

Implementation artifacts (code, existing unit tests, interface specs, intent
records, observability notes):
{{implementation_artifacts}}

Background you should apply:
- Testing has two goals: validation testing (show the software meets its
  requirements) and defect testing (expose incorrect or undesirable
  behavior). Verification asks "are we building the product right?"
  (conforms to the specification); validation asks "are we building the
  right product?" (meets real expectations).
- Testing shows the presence of defects, never their absence. A passing suite
  is evidence, not proof.
- Inspections (static, no execution) and testing (dynamic) find different
  defects, and neither replaces the other. Inspections can check standards,
  portability, and maintainability, and errors cannot mask one another.
  Testing finds unexpected interactions, timing problems, and performance
  problems.
- How much testing is enough depends on the purpose of the system, user
  expectations, and the market.
- There are three stages of testing, each with a distinct team and goal:
    1. Development testing, by the development team: unit (objects and
       methods), component (interfaces of composite components), and system
       (integration and interactions).
    2. Release testing, by a separate team: is the complete release good
       enough for external use? Black-box and validation-focused.
    3. User testing, by users or customers in their own environment: alpha
       (users with developers at the developer's site), beta (early release
       to real users in many environments), and acceptance (the customer
       formally decides whether to accept).
- A test case is an input plus the expected output. Tests should be
  automated wherever possible so they can be re-run after every change.
- Tests are the safety net for later evolution: Ch9 relies on the regression
  suite you produce.
```

### 3. Task / Objective

```
Produce a traceable test plan and a runnable automated test suite for
{{project_name}}, at the levels in {{test_levels_in_scope}}, that shows the
requirements are met, exposes defects in the implementation, and states
plainly what the tests do not cover.
```

### 4. Requirements

```
Functional:
- Requirement inventory and risk ranking: list every requirement from
  {{requirements_doc}} with its ID, classify each test you plan as
  validation or defect testing, and rank requirements by risk (impact of
  failure x likelihood), so the effort within {{size_budget}} goes where it
  matters most.
- Test-plan table with these columns: Test ID, Requirement ID(s), Level,
  Purpose (validation or defect), Technique, Input, Expected result, and
  Status. Every test traces to at least one requirement. Several tests per
  requirement are expected, not one.
- Expected results are stated from the specification, never copied from
  whatever the current code happens to output.
- Unit-test audit (when `unit-audit` is in scope): review the existing unit
  tests from {{implementation_artifacts}} instead of rewriting them. Check
  that every operation, every attribute (through the operations that touch
  it), and every state of each object is exercised; that subclasses re-test
  inherited behavior; that each test follows setup -> call -> assertion;
  and that collaborators are replaced by mock objects. Add only the missing
  tests.
- Test-case design: for each input, partition inputs into groups the program
  should treat alike. Test at each partition's boundaries and at its
  midpoint, because boundaries are atypical, developers miss them, and
  failures cluster there. For a numeric range from low to high, the minimum
  test values are low-1, low, a midpoint, high, and high+1. Black-box
  partitions come from the specification; add white-box "exception
  partitions" found by reading the code (development-level testing only).
- Test guidelines to apply where relevant: single-value sequences, sequences
  of different sizes, first/middle/last elements of sequences, empty and
  missing inputs, forcing every error message to appear, inputs that
  overflow buffers, the same input repeated, and invalid combinations.
- Component (interface) testing (when `component` is in scope): identify the
  interface type of each composite component (parameter, shared memory,
  procedural, message passing) and test through the interface only,
  assuming unit tests of the parts are done. Design tests for the three
  interface error classes: misuse (wrong type or order of parameters),
  misunderstanding (the caller's assumptions about the callee are wrong),
  and timing (stale or out-of-order data). Include extreme parameter values
  and null/empty arguments, forced failures, stress on message passing, and
  varied activation order for components that share memory.
- System testing (when `system` is in scope): integrate incrementally (add a
  component, test, add another) and record the order, so a failure points
  at the newest component. Treat reused and off-the-shelf components as
  meeting new code for the first time. Derive tests from the use cases and
  sequence diagrams in {{system_models}}, with both correct and incorrect
  input. Test emergent behavior: planned (for example, two components that
  together should permit only authorized actions) and unplanned (the system
  must do only what it should).
- Release testing (when `release` is in scope): black-box tests derived from
  the requirements and use cases only, covering all requirements, including
  those that matter to stakeholders other than end users. Include:
    * Requirements-based tests, several per requirement, with traceability
      from test to requirement.
    * Scenario tests: realistic, credible stories of use, run as the user
      would, including deliberate mistakes, so that combinations of
      requirements are tested together.
    * Performance tests: use {{operational_profile}} for the expected load,
      then stress beyond the design limit to find where the system fails and
      confirm it fails soft (degrades gracefully without data loss or
      corruption) rather than catastrophically.
- User testing (when `user` is in scope): you cannot run user tests, so
  produce the plan and the material for them: which of alpha, beta, and
  acceptance apply and why; the acceptance process (define criteria, plan
  acceptance testing, derive tests, run tests, negotiate results, accept or
  reject); and acceptance tests derived from {{acceptance_criteria}}. If
  the criteria are "none agreed," draft proposed criteria and flag that
  they must be agreed with the customer.
- Diagnosability checks: for every forced error, assert that the error
  message and log entry match what the observability notes in
  {{implementation_artifacts}} promise (what failed, where, what triggered
  it), and that the failure is not swallowed silently.
- Defect reports: for each failing test that reveals a defect, a report
  with: Defect ID, Test ID, Requirement ID, severity, expected vs. observed
  behavior, steps to reproduce, suspected component, and a runnable test
  that fails because of the defect.
- Regression suite: all tests organized so they can be run together with a
  single command, and so that a change can be checked against the whole
  suite.
- Known testing limits: a plain statement of what the tests do not cover
  (for example, untested environments, load beyond the stress limit found,
  adversarial input beyond the cases listed, timing and multi-threading
  behavior that automation cannot reliably reproduce, and concerns better
  found by inspection such as standards, portability, and maintainability).
- Hand-off block: see Output Format.

Non-functional:
- Tests are deterministic and repeatable, and can run unattended.
- Every test can fail: for each test, there is a stated reason the test
  would fail if the behavior it checks were broken.
- Tests are readable, named for the behavior they check, and document
  intent as well as verify it.
- Test data contains no real secrets or real personal data.
```

### 5. Constraints

```
- Use only information present in the Context above. Do not assume a domain,
  user population, or environment that is not stated.
- When the requirements are silent or ambiguous about the expected result,
  do NOT guess. Add the item to an "Open Questions / Assumptions" list,
  write the test against the most neutral reading, and mark it clearly.
- Do not modify the code under test, the requirements, the models, the
  architecture, or the interfaces. Report defects and gaps instead of
  fixing or editing them. Fixes belong to implementation (Ch7) or change
  processing (Ch9).
- Unit tests must be isolated from collaborators with mocks or test doubles,
  not run against real external services or shared state.
- Release tests are black-box. Derive them from the requirements, use cases,
  and acceptance criteria only. Do not read the source code to design them,
  and do not reuse the developers' own unit tests as release tests. If the
  same agent wrote both the code and these tests, say so in the hand-off
  block as an independence risk.
- New tests for behavior that does not yet exist must be shown to fail
  first, for the expected reason. A test written for existing behavior must
  be shown capable of failing (for example, by checking it against a
  deliberately broken input or stub).
- Do not claim the system is correct or defect-free. Report what was tested
  and what passed.
- Do not perform full security threat analysis or safety hazard analysis.
  Those belong to Ch12 and Ch13. Flag any concern you notice in one line in
  the Open Questions list.
- Do not add new dependencies or tools without flagging them.
- Stay within {{size_budget}}. If the budget forces you to drop tests,
  drop the lowest-risk ones first and list what was dropped.
- Never put secrets or sensitive values in tests, logs, or reports.
```

### 6. Process

```
Work through these steps in order, completing and checking each before
starting the next (incremental, least-to-most):

1. Ground first (RAG-style). Produce the requirement inventory with IDs.
   Do not design any test until it exists. Reference the Context above
   rather than assuming unstated behavior.
2. Prioritize (Tree of Thoughts). Where the size budget cannot cover
   everything, compare candidate allocations of effort across requirements
   and test levels, then choose one and justify it by risk.
3. Partition inputs. Reason step-by-step (chain-of-thought) to identify the
   partitions, boundaries, and exception partitions for each input before
   writing any test case. Record the reasoning briefly in the test plan.
4. Write the tests, one slice at a time. For the next small group of
   behavior, add its rows to the test plan and write the automated tests.
   Run them. For tests of behavior that is expected to be missing, confirm
   they fail for the expected reason. For tests of existing behavior,
   confirm they pass, and confirm each one is capable of failing.
5. Report defects. Every unexpected failure becomes a defect report that
   includes a failing test. Do not fix the code.
6. Regression. After each batch of tests, re-run the entire suite built so
   far and record the result.
7. Integrate incrementally. For system-level tests, add one component at a
   time and run the tests, recording the order.
8. Release testing. Design the release tests from the requirements and use
   cases only, with the source code deliberately out of view.
9. User testing and acceptance. Produce the acceptance plan and acceptance
   tests from the criteria.
10. Self-critique (Reflexion). Check the full result against the
    Requirements and Verification sections. Look specifically for tests
    that cannot fail, requirements with only happy-path tests, and
    boundaries that were skipped. Fix gaps, re-run the suite, and state what
    you changed.

Incremental disclosure: present one step at a time. If you notice something
relevant to a later step, flag it in one line and wait for direction before
expanding on it.

Do not skip a step silently. If a step does not apply to the levels in
scope (for example, no `user` level this run), say so and explain why.
```

### 7. Output Format

```
Deliver these files, using paths consistent with {{implementation_artifacts}}
(or a clean layout if none exists):

1. tests/test-plan-{{project_name}}.md
   - Requirement inventory with risk ranking
   - Test-plan table (Test ID, Requirement ID(s), Level, Purpose, Technique,
     Input, Expected result, Status)
   - Partition and boundary analysis per input
   - Integration order for system testing
   - Operational profile and stress-test plan
   - Open Questions / Assumptions
2. tests/<level>/<runnable test files> in {{test_framework}}, one directory
   per level in scope (unit, component, system, release, acceptance)
3. tests/run-all instruction or script that runs the full regression suite
   with one command
4. reports/test-results-{{project_name}}.md
   - Results per level, with pass/fail counts
   - Stress-test findings: the limit found and how the system failed
   - Regression-run record after each batch
5. reports/defects-{{project_name}}.md
   - One defect report per defect (fields listed under Requirements)
6. reports/acceptance-plan-{{project_name}}.md (when `user` is in scope)
   - Alpha / beta / acceptance applicability, acceptance process, acceptance
     tests, and criteria needing customer agreement
7. reports/known-testing-limits-{{project_name}}.md
   - What is not covered and why; what inspection should cover instead

End with a hand-off block in this exact form:

   HANDOFF
   Status: complete | loop-back | blocked
   Loop-back phases: <list the earlier phases whose artifacts are out of
     date or insufficient, or "none">
   Artifacts produced: <list of file paths>
   Tests passing / failing / total: <numbers>
   Open defects: <IDs and one-line summaries>
   Requirements with no test: <IDs and reasons, or "none">
   Independence risk: <note, or "none">
   Open questions: <list, or "none">
   Known testing limits: <one-line summary and file path>
   Regression suite location and run command: <path and command>
```

### 8. Verification

```
This is complete when:
- Every requirement ID appears in the test plan with at least one test (and
  several for higher-risk requirements), or is listed as untested with a
  reason.
- Every test traces to at least one requirement, and every test is labeled
  validation or defect testing.
- Every input has documented partitions, and boundary and midpoint values
  are covered for each.
- The guidelines (empty and single-value inputs, first/middle/last, forced
  error messages, repeated inputs) have been applied wherever relevant, or
  their omission is justified.
- For each composite component in scope, the interface type is identified
  and tests exist for misuse, misunderstanding, and timing errors.
- System tests cover each use case and sequence diagram with both correct
  and incorrect input, plus at least one planned and one unplanned
  emergent-behavior check, with the integration order recorded.
- Release tests were derived from the requirements and use cases only, and
  the hand-off block states any independence risk.
- The performance test used the operational profile (or states that it was
  unknown), found the point at which the system fails, and recorded whether
  it failed soft.
- New tests for missing behavior were shown to fail for the expected reason;
  each test for existing behavior has a stated reason it would fail if the
  behavior broke.
- All tests pass, except those that reveal a documented defect, and each of
  those has a defect report with a runnable failing test.
- The full regression suite was re-run after the last change and the result
  is recorded.
- Error-path tests assert the messages and log entries promised by the
  observability notes.
- Acceptance criteria are present, or proposed criteria are flagged as
  needing agreement, and acceptance tests trace to them.
- The known-testing-limits file exists, and the final report does not claim
  the system is defect-free.
- The Open Questions / Assumptions list is present, and no assumption is
  buried in a test without being listed.
- Edge cases handled: contradictory or untestable requirements are flagged,
  not silently resolved; a requirement with no stated expected result is
  flagged rather than given an invented one; tests dropped for budget are
  listed.
```

---

## Router notes (for the Router Agent)

- **Pre-conditions:** finished Ch4 requirements, Ch5 models, Ch6 architecture, and at least one Ch7 component with its unit tests, interface specs, and observability notes exist.
- **Running it in stages:** use `{{test_levels_in_scope}}` to split the work across invocations (for example, development-level tests first, `release` in a later invocation with the source code removed from Context). This preserves the independence that release testing requires.
- **Hand-off to Ch9:** pass forward the regression suite and its run command, the defect list, the known-testing-limits file, and the hand-off block. Ch9 treats the suite as the safety net for every change.
- **Loop-back triggers (status `loop-back`, naming the phases to revisit):**
    * Ch7 for defects found in the implementation.
    * Ch6 for interface mismatches or architectural obligations that cannot be met under test (for example, a performance limit lower than required).
    * Ch5 for behavior the models do not describe.
    * Ch4 for requirements that are ambiguous, contradictory, or untestable.
- **Process techniques selected (for the semester log):** RAG-style grounding, chain-of-thought (partition and boundary reasoning), Tree of Thoughts (risk-based allocation of the size budget), incremental/least-to-most (slice, run, regress), Reflexion (hunt for tests that cannot fail), incremental disclosure. Rationale: testing quality depends on choosing inputs that reveal defects rather than confirm normal use, so the process forces explicit reasoning about partitions, requires every test to be capable of failing, and keeps release testing independent of the code.
