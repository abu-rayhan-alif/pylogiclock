# Phase 2 — Formal Verification Foundation

**Branch:** `feature/verification-foundation`  
**Goal:** Move from metadata-only rule alignment toward explicit contracts and honest verification outcomes, without claiming properties that were never checked.

**Product north star:** A developer-focused logic analysis and verification toolkit — where reports explain *what* failed, *why*, and *how to fix*, and never label a property **verified** unless it was actually checked.

---

## Architecture (target)

```mermaid
flowchart LR
  SRC[Source — Python first]
  FE[Language frontend — AST / semantics]
  ILR[Intermediate Logic Representation]
  VE[Verification engine — static / symbolic / SMT]
  OUT[Diagnostics — proof / counterexample / unknown / not_attempted]
  SRC --> FE --> ILR --> VE --> OUT
```

**Channels** (separate result streams in reports):

| Channel   | Meaning                                      |
|-----------|----------------------------------------------|
| metadata  | Decorator vs rule JSON / registry            |
| static    | AST structure vs declared conditions         |
| symbolic  | Path conditions + SMT (e.g. Z3)              |
| test      | Generated scenarios (`autotest`)             |

---

## Scope for this branch (first merge)

| Ticket   | In first merge |
|----------|----------------|
| LFL-101  | Yes            |
| LFL-102  | Yes            |
| LFL-103  | Yes            |
| LFL-104  | If time        |
| LFL-201  | Yes            |
| LFL-202  | Yes            |
| LFL-203  | Yes            |
| LFL-204  | Yes            |
| LFL-205  | Yes            |
| LFL-104  | Done           |
| LFL-206  | Done           |
| LFL-207  | Done (skeleton) |
| LFL-208  | Done (skeleton) |
| LFL-209  | Done (skeleton) |
| LFL-401  | Done            |
| LFL-402  | Done            |

---

## Epic A — Phase 1.5 hardening (trust before proofs)

### LFL-101 — Fix `conditions` omit semantics in `validate`

**Problem:** `validate` always passes `conditions_declared=list(site.conditions_declared)`. Omitted decorator `conditions` becomes `[]`, so subset checks run and all schema conditions look **missing** — contradicting `ImplementationSpec` (“`None` = skip”).

**Acceptance:**

- Omitted `conditions` on `@logic_lock` → `conditions_declared is None` in validate path; no missing-condition warnings for that site.
- Explicit `conditions=[]` → subset check runs; schema conditions reported missing (if any).
- Tests cover omit vs empty list vs populated list.

**Files (expected):** `rule_usage.py`, `cli.py` (validate), tests.

---

### LFL-102 — Unify condition normalization in advanced conflicts

**Problem:** `detect_overlapping_predicate_conflicts` uses `.strip().lower()` set intersection; `match_conditions` uses AST normalization. Equivalent predicates (`balance > 100` vs `100 < balance`) may disagree between commands.

**Acceptance:**

- Overlap detection uses `normalize_condition_expression` (or shared helper) for each declared condition.
- Existing overlap tests still pass; add test for equivalent-but-different-string predicates **not** double-counted as disjoint incorrectly.

**Files (expected):** `rule_conflicts.py`, tests.

---

### LFL-103 — Repo-wide sites for `conflicts`

**Problem:** `logiclock conflicts` only sees `iter_rule_usage_sites()` in the current process. Fresh CLI → false “none detected” unless modules were imported in that process.

**Acceptance:**

- New AST/static collector: walk repo (reuse scan excludes/cache patterns), extract `logic_lock` rule id, `result`, `conditions` from decorator calls without requiring prior import — **or** documented import-all entrypoint with `--root`.
- `conflicts` uses collector by default (`--root .`); in-memory registry remains for tests.
- CLI test: conflicts detected from fixture files without decorating in test process (if static path).

**Files (expected):** new `core/rule_discovery.py` (or extend scanner), `cli.py`, tests.

---

### LFL-104 — Cleanup dead stubs

**Problem:** Empty modules suggest unfinished frontends: `ast_analyze/*`, `core/validator.py`, `core/conflicts.py`, `core/models.py`, `core/reporter.py`, `plugins/django_.py`, `plugins/drf.py`, empty `tests/test_validator.py`.

**Acceptance:**

- Remove empty files **or** replace with minimal `__all__` re-exports + one-line module doc pointing to canonical modules (`rule_conflicts`, `rule_validator`, `ast_parser`).
- No broken public imports; `pytest` green.

---

## Epic B — Phase 2 foundation (IR + contracts)

### LFL-201 — ILR and verification result model

**Acceptance:**

- Dataclasses/enums: `VerificationOutcome` = `proved` | `refuted` | `unknown` | `not_attempted`.
- `VerificationFinding`: property id, channel, outcome, message, optional counterexample/model, location.
- `Report` / formatting can aggregate without implying global “verified”.
- Unit tests for sorting and “never upgrade not_attempted to proved”.

**Files (expected):** `core/verification_model.py` (or `core/models.py` filled in), `reporting/report_model.py` extensions.

---

### LFL-202 — Extend `@logic_lock` with contracts (MVP)

**Acceptance:**

- Optional kwargs: `requires: list[str] | None`, `ensures: list[str] | None`.
- Stored in `LOGICLOCK_META_ATTR`, registry, `get_rule_metadata`.
- Backward compatible: existing decorators unchanged.
- Tests for metadata round-trip.

**Files (expected):** `decorators/logic_lock.py`, `rule_usage.py`, tests.

---

### LFL-203 — Expression subset → Z3 bridge

**Acceptance:**

- Optional dependency: `pyproject.toml` extra `verification = ["z3-solver>=4.12"]`.
- Parse restricted expressions (comparisons, and/or/not, names, numeric constants) to Z3; clear error for unsupported syntax → `unknown`.
- Tests skipped if Z3 not installed; CI installs extra on verification job (when added).

**Files (expected):** `core/smt_bridge.py`, tests.

---

### LFL-204 — Contract check on function body (MVP)

**Acceptance:**

- For simple `return <expr>` bodies, check: assuming `requires` conjunct, does `ensures` hold on return value?
- Counterexample when refuted (model printed in finding).
- Fixture: `withdraw(balance, amount)` with `requires=["amount > 0", "balance >= amount"]`, `ensures=["result >= 0"]`.

**Files (expected):** `core/contract_verify.py`, `tests/fixtures/verification/`, tests.

---

### LFL-205 — `logiclock verify` CLI

**Acceptance:**

- Command: `logiclock verify --module path.py --function name [--trusted-code] [--format text|json]`.
- Emits per-property outcomes from LFL-204; does not print blanket “OK/verified” if any property is `not_attempted` or `unknown` without labeling.
- Exit code 1 on `refuted` or configured strict unknown policy (default: fail on `refuted` only).

**Files (expected):** `cli.py`, tests.

---

### LFL-206 — Static: decorator `conditions` vs AST decision points

**Acceptance:**

- For decorated functions, compare decorator `conditions` to `parse_module_logic` `condition_source` via `match_conditions`.
- Findings channel `static`; severity WARNING by default.
- Deferred if LFL-103 collector shares AST walk (implement in follow-up PR).

---

## Epic C — Phase 2 backlog (planned, not this merge)

| Ticket  | Title                         | Notes                          |
|---------|-------------------------------|--------------------------------|
| LFL-207 | Loop invariants               | Annotation + check skeleton    |
| LFL-208 | Symbolic execution (capped)   | Branch depth limit             |
| LFL-209 | Assertion verification        | `assert` nodes in ILR          |

---

## Epic D — Developer ecosystem (later)

| Ticket  | Title                                      | Priority |
|---------|--------------------------------------------|----------|
| LFL-401 | HTML reports for `verify` / `validate`     | P3       |
| LFL-402 | CI template: scan + repo-wide `conflicts`  | P2       |

---

## Dependency order

```mermaid
flowchart TD
  L101[LFL-101]
  L102[LFL-102]
  L103[LFL-103]
  L201[LFL-201]
  L202[LFL-202]
  L203[LFL-203]
  L204[LFL-204]
  L205[LFL-205]
  L101 --> L205
  L102 --> L103
  L201 --> L202
  L202 --> L203
  L203 --> L204
  L204 --> L205
  L201 --> L206[LFL-206]
```

---

## Vertical slice reference

```python
@logic_lock(
    "withdraw",
    requires=["amount > 0", "balance >= amount"],
    ensures=["result >= 0"],
)
def withdraw(balance, amount):
    return balance - amount
```

| Check              | Expected outcome (when engine runs)        |
|--------------------|--------------------------------------------|
| Pre violated       | `refuted` + counterexample                 |
| Pre held, post ok  | `proved` for ensures                       |
| Unsupported syntax | `unknown` or `not_attempted` (documented)  |

---

## Ticket index (16)

| ID       | Epic | Title                                      |
|----------|------|--------------------------------------------|
| LFL-101  | A    | Fix conditions omit semantics              |
| LFL-102  | A    | Unify conflict normalization               |
| LFL-103  | A    | Repo-wide conflicts                        |
| LFL-104  | A    | Cleanup dead stubs                         |
| LFL-201  | B    | ILR + verification result model            |
| LFL-202  | B    | requires / ensures on decorator            |
| LFL-203  | B    | Z3 bridge                                  |
| LFL-204  | B    | Body contract check MVP                    |
| LFL-205  | B    | `logiclock verify` CLI                     |
| LFL-206  | B    | AST conditions vs metadata                 |
| LFL-207  | C    | Loop invariants                            |
| LFL-208  | C    | Symbolic execution                         |
| LFL-209  | C    | Assertion verification                     |
| LFL-401  | D    | HTML reports                               |
| LFL-402  | D    | CI recipe update                           |

---

## GitHub issues

Issues can be created from this table with labels `epic:verification`, `priority:P0|P1|P2|P3`. Link issue URLs below when created:

| ID      | Issue |
|---------|-------|
| LFL-101 | _TBD_ |
| LFL-102 | _TBD_ |
| …       |       |