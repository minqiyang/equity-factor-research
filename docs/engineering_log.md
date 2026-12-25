# Engineering Log

This is a living engineering log for review notes, correctness audits, bug fixes, and implementation decisions that are useful for future PR summaries, interviews, retrospectives, and performance-review material.

## How To Update This Log

- Add a new dated entry at the top of the log, newest first, after meaningful engineering work, especially after correctness reviews, bug fixes, test design changes, architecture decisions, or non-obvious tradeoffs.
- Do not use this log to claim profitability or investment performance.
- Separate observed facts from assumptions. Use `Assumption:` or `Needs follow-up:` when evidence is incomplete.
- Prefer specific engineering reasoning over generic status updates.
- Link or name the relevant files, functions, tests, and checks when possible.

---

## 2026-12-24 - CI run time

- Profile of the heaviest tests at `490d49d`: 460 s of the 684 s of the M5.5 long chain were in
  `run_long_only_backtest`, and 262 s of these captured and checked the source provenance of frames that had not
  changed. The capitalization-weighted book of every signal set of a segment is the same book.
- `tests/slow_module_support.py` and `tests/m55_chain_support.py` hold the helpers. Reuse keys are the content of
  the arguments. Local times: the long chain 308 s to 31 s, the runner v3 module 192 s to 70 s, and the M4.7 rerun
  133 s to 40 s.
- Same results: the digests of the seven stage files of the long chain, and the result JSON, the trial JSONL, the
  report, and the 326 logged engine calls of the runner v3 run, are equal with and without the helpers.
- `test_m55_confirm`, `test_m55_driver`, `test_m5_step4`, `test_m5_step4b`, and `test_m4_7_sp500_pit_rerun` no
  longer keep all their tests on one worker, and slow tests start first.
- GitHub assigns different CPUs to `ubuntu-latest` (`lscpu` output is now part of the CI evidence). The unchanged
  multifactor and hardening tests took 288 s of CPU on one runner and 668 s on another. The full run took 31 minutes
  on PR #315 and 19 minutes on the push of PR #316 with the same tests.
- A sampling probe on the runners showed that the book trials of one runner v3 run take 103 to 194 s of CPU there and
  46 s on an Apple M5 Mac, because label operations on the string columns of pandas 3 are slow on x86. T-SEG-7 needs
  two such runs on one machine, so it now runs in two halves. A leak of one price that changes by 0.1% on the pre side
  fails both halves.
- With nine lanes, four runs took 3 min 49 s, 4 min 10 s, 5 min 58 s, and 6 min 0 s; the two slow runs had the runner
  v3 lane on the slowest CPU. With eleven
  lanes, two runs took 4 min 11 s and 4 min 31 s, each with one or more lanes on a slow CPU.
- Tried and dropped: `ubuntu-24.04-arm` runners. The long serial runs were slower, and
  `test_valid_rank_one_covariance_with_hedged_factor_exposure` got 6.8e-22 where it requires 0.0.

## 2026-12-19 - Upper bound on pandas

- `pyproject.toml` now requires `pandas>=2.1,<3.1`. `uv pip compile pyproject.toml --extra dev --python-version 3.11`
  resolves pandas 3.0.6 with the bound and pandas 3.1.2 without it.
- The last green CI run on main (38174965427, `e02c66d`) installed pandas 3.0.6. Under pandas 3.1.2 with Python
  3.11 and numpy 2.4.6, 13 core-lane tests and 1 diagnostics test fail: nine `test_baseline_ic_stress` cases,
  `test_public_baseline_parity[date_time_extension]`, two oscillating self-correlation alpha tests, and the official
  report tables of the alphas and multifactor diagnostics. They pass under pandas 3.0.6 with no other package
  changed. CI run 48627778170 installed pandas 3.1.2 and failed on the same 14 tests.
- Cause, shown in the two alpha tests: pandas 3.1 gives a rolling correlation of `[1.0, 0.5, 1.0, 0.5, ...]` with
  itself as exactly 1.0, where pandas 3.0 gives 0.9999999999999984 and 1.0000000000000004. The ties in the next
  cross-sectional rank then change order, and the golden values move.
- No golden value or report changes. A move to pandas 3.1 changes numbers in the legacy diagnostic reports and is a
  separate change.

## 2026-10-11 - Docs-only CI scope and `-n auto`

- `scripts/ci_change_scope.py` reads changed paths and prints `docs-only` or `full`. A change set is docs-only only
  when it is not empty and every path matches `^(README\.md|CHANGELOG\.md|CITATION\.cff|LICENSE|assets/.*|docs/.*\.md)$`
  outside `docs/preregistrations/`.
- In `ci.yml`, a new step runs the script on `git diff --name-only --no-renames HEAD^1 HEAD`, only for a
  `pull_request` event. `--no-renames` lists both paths of a rename. Any listing error gives `full`. In docs-only
  mode the core lane adds `-m "not slow"`, and the runner-v3, m4-pipelines, and diagnostics lanes print one line
  and do not run pytest. Each lane now runs `-n auto` in place of `-n 2`.
- Nine modules carry `pytest.mark.slow` at module level: `test_m55_confirm`, `test_m4_8_runner_v3`,
  `test_m4_7_sp500_pit_rerun`, `test_multifactor_diagnostic_mvp`, `test_m55_driver`, `test_m4_8_integration_v3`,
  `test_m5_step4b`, `test_m3_10_hardening`, and `test_m5_step4`. In a local `--durations` run at `7a91950`, their
  largest single setup or call was 322 s down to 18 s, and no other module reached 30 s.
- With docs-only mode, 3,683 of the 4,146 tests run. A run with no `-m` still collects all 4,146.
- Read check: an audit hook logged each open and directory listing under the repository root during a `-m slow`
  run. Under `docs/`, the slow modules opened only `docs/preregistrations/*.json` files. No slow module opened a
  path that the docs-only pattern matches.
- pytest-xdist resolves `-n auto` from `os.sched_getaffinity` because the dev extras do not install psutil. On a
  runner this is every vCPU.
- `tests/test_ci_workflow.py` adds a classifier table test, a run of the classify step with a stub `git`, a run of
  the docs-only lane exit with a stub `python` that fails if called, and a check that every module outside the core
  lane has the module-level slow mark.

## 2026-10-11 - README and method page redesign

- The README and `docs/research_method.md` now lead with the research question, the method design, and the result
  of the last trial. All images are redrawn.
- Removed the seven old SVG files, their PlantUML sources, `visual-system.json`, and the two unused files in
  `docs/assets/`. Twelve new images, each in a light and a dark SVG, are drawn by Python scripts in
  `assets/readme/source/` (`python build.py`). The scripts outline Berkeley Mono glyphs with fontTools, so the SVG
  files hold no font file.
- Every number in an image or in the text comes from `reports/m55_screen_v1.md`, `reports/m55_confirm_v1.md`, the
  trial file, or the decision log. Two critic rounds checked the images against those sources. They found and fixed
  four errors before commit: the exit tree implied many -100% settlements (the confirm run had 1); the blank-month
  positions; the first EODHD date; and a screen period claim that ignored the 1961 to 1963 look-back rows.
- Two fact-check rounds then checked each claim of the text against the repository, with two independent checks per
  finding. The confirmed findings are fixed. The chain image now says "uses no value after 1992".
- `docs/repo_map.md` is regenerated (docs file count 159 to 157). `CITATION.cff` names the current repository URL.

---

## 2026-10-10 - Public report of the M5.5 confirm and check stages (run 4)

- The coordinator ran `python -m research.m55_confirm_report` on a read-only copy of the run 4 folder at main
  `6b00b8d` (PR #307). It wrote the three `reports/m55_confirm_v1*` files. A second build gave the same bytes.
- Checks before commit: the stage hashes equal the run log; the run log has 0 refused and 0 error lines; the
  report has no private path and no identifier key; each held exit-gap weight sum is withheld and listed under
  `missing` (held events 1, 0, and 0 by segment).
- Run times: confirm about 5.7 hours and check about 5.3 hours, one process each.
- The amendment 4 Consequences item in the decision log now says that the report reads run 4.

---

## 2026-10-09 - The public M5.5 confirm report reads run 4

- Card m55-report4. `research/m55_confirm_report.py` pins run 4: the code of main `e5ac840` (PR #304, amendment 4)
  and its code digest, with the merged trial file, both tracked manifests, the trial's code pins, and the run 2
  freeze digest. A run 3 folder refuses: it has no confirm or check file, and its context names the trial file
  with amendments 1 to 3 and the code of `b1b0517`.
- R9: the attempts file has a reference line for run 3 after the lines of run 1 and run 2. It gives the code
  commit, the outcome of each stage, the refusal reason `unresolved_disappearance`, the SHA-256 of the run 3 log,
  and a pointer to the amendment 4 entry of the decision log. The facts come from the coordinator's record. No
  refusal detail text is published.
- Amendment 4: each segment and loader run gives the `exit_gap_events` counts. The held CW-PIT weight sum is given
  only under the public weight rule. The held events are CW-PIT R4 events of cause unknown, so the rule also
  compares the sum with each R4 weight sum that the report gives for the segment. A confirm or check file without
  the key refuses (`exit_gap_events_missing`).
- Decision log: the amendment 4 entry gets the coordinator QA counts before run 4, and says that the last_close run
  is the R4 sensitivity for a held position whose closes come back.
- Tests: `tests/test_m55_confirm_report.py` (synthetic run 4 and run 3 folders, the run 3 line, the exit gap table
  in both loader runs, the weight rule) and the long-world report test in `tests/test_m55_confirm.py`. This change
  writes no report file. The coordinator writes the report files from the run 4 output.

---

## 2026-10-09 - Three tiers of an R1–R12 finding in AGENTS.md

- Owner decision (2026-10-09): the owner process constraints in `AGENTS.md` now state the three tiers of an
  R1–R12 finding (executed, latent, R11 and R12). Decision log: the entry of the same date.
- The handoff moves to PR #305 for both changes of this branch.
- Tests: `tests/test_governance_constitution.py` pins the three tiers.

---

## 2026-10-09 - Repository rules point at the Claude-herdr standard

- `AGENTS.md` and `docs/codex_long_running_controller.md` named `Codex/Standards/coordination-standard/` and
  `routing_table.json`, which are no longer on the main branch of the standards repository. They now name the
  Claude-herdr card. The seat rules keep the owner's report rules and point at the card for how seats start.
  Decision log: the entry of the same date.
- Owner decision (2026-10-09): the two-round cap per card is removed from `AGENTS.md` and the controller. Review
  rounds and escalation follow the failure limit in section 5 of the card.
- Tests: `tests/test_project_structure.py` pins the new text and rejects `routing_table.json` in the controller
  and the old folder path in `AGENTS.md`.

---

## 2026-10-09 - Remove home paths from the six pinned reports (R11)

- Card r11-paths, attempt a3, with the owner's permission of 2026-10-09. The 2026-10-06 R11 entry left six attempt
  reports unchanged because `reports/dividend_comparison_release_manifest.json` pins their SHA-256 values:
  `reports/dividend_design_attempt.md`, `reports/m3_07_attempt.md`, `reports/m3_08_attempt.md`,
  `reports/pr221_precision_fix_attempt.md`, `reports/pr221_runner_decision_attempt.md`, and
  `reports/split_proof_attempt.md`. Their home paths are now `<home>/...`, by the same placeholder rules. Only path
  text changes. If you replace each `<home>` with the owner's home directory, you get the old bytes again.
- The manifest keeps every hash. A new field, `redaction_note`, says that the six hashes are of the bytes at commit
  `28abd4c`, that the R11 fix replaced their home paths on 2026-10-09, and that Git history keeps the old bytes. No
  test or code reads these hashes.
- `test_tracked_text_names_no_private_path` has no pinned-file exemption now. This change deletes
  `PRIVATE_PATH_PINNED_FILES` and its skip. The allow list holds only the two guard patterns.

---

## 2026-10-09 - Milestone 5.5 amendment 4: R4 settlement of an index exit on a row without a close

- Card m55-endgap. Attempt a1 added the rule text, the driver, the tests, and the records. Review finding M55-EG-01
  (MATERIAL, R1) failed its trigger. Attempt a2 replaces the trigger and edits amendment 4 in place, in new commits
  on the same branch. Decision log: the amendment 4 entry of the same date. The producers read no real data. The
  coordinator QA of each attempt counts the added events on real data as aggregates (dates and counts only), with
  no engine run and no return read.
- Cause: the run 3 confirm stage refused (H-5, `unresolved_disappearance`, 2014-03-31). A held position had no
  close from the row after its last close to the confirm end row, and its D6 event falls after that row, so
  `tilt_frames` gave no event and the engine held the position halt-locked to the end row.
- The a1 defect: `end_gap_events` gave the event at W + 1 only when no close came back from W + 1 to the end row. A
  close after W + 1 removed the event and changed the W + 1 returns and the later holdings, with equal inputs
  through W + 1. The segment-end cut protected only the outer boundary.
- Driver (`research/m55_driver.py`): `exit_gap_events` finds, for each column, the first row W + 1 after the
  segment anchor and on or before the end row with a close and eligibility on W and neither on W + 1, unless a D6
  event of the column has `known_at` on or before W + 1. It reads no row after W + 1 and returns one event per
  column at W + 1 (`effective_date` = `known_at`, cause `unknown`, `delisting_return` NaN in the primary run and 0.0
  in the last_close run). `exit_gap_frames` adds these events to the D6 table and takes out a later D6 event of the
  same column. `segment_frames`, which only the confirm and check segments call, applies it after `cut_frames`, so
  the census, the engine calls, `path_break_positions`, and `r4_counts` of the segment all see the events.
  `path_break_positions` now treats a position as settled when its event is effective on or before W + 1.
  `exit_gap_report` gives the R4 report per segment and loader run. `check_trial` binds the parts of
  `books.disappearance_r4.exit_gap` that the code applies (`EXIT_GAP_RULE`), and `TRIAL_SHA256` follows the
  amended file. The screen frames (`frames_for`), the engine, the runner, and the loader do not change, so no code
  pin changes.
- Design check before the code: four read-only review lenses (R1, engine, rule form, bias) on synthetic data. None
  refuted the R1 argument. A random future-perturbation check over 18,600 history pairs found 0 differences for
  this rule and 159 for the a1 rule. Advisories adopted: `held_priced_again` in the report, the D4 and D6 premises
  in the rule text, and the statement that a held position settles also when its closes come back.
- Tests, synthetic only:
  - `tests/test_m55_confirm.py`: the long world gains member 900026, a synthetic index exit on a row without a
    close inside the confirm segment, with its own dates (index exit 2004-05-17; closes again from 2016-11 to
    2018-02 and from 2021 to its delisting row in 2022). Its rows come from its own random generator, so the rows of
    the other members do not change. It is a member from 1994, so the screen stages do not change, and the test against the driver
    of `8590b2e` still finds the same results from coverage to the freeze. Small frames test each condition of the
    rule on 14 columns, R1 for every row t of the segment under four kinds of change after t, the path-break months
    with and without the events, and `path_gap_at_period_end` for a held gap without an exit. The long chain tests
    the R4 report and counts and the engine settlement at W + 1 (-1.0 and 0.0), and the confirm stage with the rule
    switched off refuses `unresolved_disappearance` as run 3 did.
  - `tests/test_m55_exit_gap.py` (new, 14 tests): the small world of the driver tests with five exits
    (on a rebalance row, mid-month, on the end row, with closes and a new spell later, and with closes and a cash
    merger later), through the loader and the engine in both loader runs. It checks the B2 exclusion, the
    settlement values and reference rows, the held counts of both books, zero holdings after the event, the
    report, and that a settled column that joins the index again is never held again. Three engine-level R1 pairs
    compare events, targets, rebalance records, and the trades, holdings, and daily returns of both books through
    t. Two held gaps that the rule does not cover still refuse at H-5.
  - `tests/test_m55_driver.py`: ten edits of the rule text, one for each phrase that `check_trial` binds, and
    the removal of the field; `check_trial` refuses each.
  - Mutation checks (not committed): the a1 trigger fails the R1 tests, and the old `path_break_positions`
    condition fails the path-break test.
- Changed test values: none. The run report key set adds `exit_gap_events`, and the PERMNO guard of the public
  report test names 900026. The public report module keeps its run 3 pin; the coordinator updates it in a later
  card.

---

## 2026-10-08 - Milestone 5.5 public confirm report

- Card m55-conrep: `research/m55_confirm_report.py` reads the run 3 folder of `research/m55_driver.py` (seven stage
  files and the run log), checks it, and writes `reports/m55_confirm_v1.{md,json}` and
  `reports/m55_confirm_v1_attempts.jsonl`. Decision log: the report rules entry of the same date. No real data was
  read, and no real report file was written.
- Shared code: the report calls the checks (`check_run`, `check_freeze`), the aggregates (`aggregate`, `path_break`,
  `look_r4`), the table helpers, and the guard sets of `research/m55_screen_report.py`. The only change there
  moves the `keys` function out of `check_output` to module level. A test builds the screen report with the module
  at `b1b0517` and with the current module and compares the bytes.
- Tests, synthetic only. `tests/test_m55_confirm_report.py` (37 tests, about 3 s) writes a run 3 folder from
  hand-made stage results with valid digests and a valid chain. It covers the full run (three files, the same bytes
  on a second run), each damaged file and each context refusal, the run 2 digest, an open test B, each output
  guard, an attempt line with its detail, the weight rule on nested groups, the path-break rule at 0 to 3
  positions apart, the half-spread shares and band, the claim words, and the run 3 code digest from a
  `git archive` of `b1b0517`. `tests/test_m55_confirm.py` adds one test that runs the report on the stage files of
  its long-world chain, so the report reads the real driver shapes (about 300 s, most of it the chain).
- Size: on the long synthetic chain the JSON file is about 1.15 MB, half of it the half-spread tables, because the
  synthetic quotes put invalid cells in each year. The first version gave 2.9 MB. Three cuts made it smaller: the
  CW-PIT record once per segment, counts only for the TILT R4 groups, and the decision cell only for the half-spread
  tables of S1 to S8 and the Family A baseline.
- Changed test values: none.
- Review A5 (R10): the Markdown header lists each `prior_exposures` item of the trial word for word, with a test.

## 2026-10-08 - Milestone 5.5 confirm and check stages with the half-spread override

- Card m55-confirm: amendment 3 rule text (commit `56f556a`), then the runner, engine, driver, and tests (commit
  `e186c63`), then the pins of amendment 3 and the driver `TRIAL_SHA256` (commit `528ac75`), then the logs, the
  screen report change, and the review round 1 fixes below. Decision log: the amendment 3 entry of the same date. No
  real data was read.
- Runner (`src/backtest/portfolio.py`): `run_long_only_backtest` takes an optional panel `asset_slippage_bps` (bp,
  rows by assets) beside `dated_costs`. A trade pays the row rate plus its own rate above the row rate, so equal
  rates add exactly 0.0, and on a halt-locked row H-3c applies to the full row cost. A bad panel refuses
  (`asset_slippage_invalid`). Without the panel every output has the bytes of main `8590b2e`.
- Engine (`research/m55_index_tilt.py`): `half_spreads` gives the half-spread in bp and the first invalid reason of
  each quote cell; `spread_rates` gives scale x max(schedule spread at r, half-spread at r - 1). `run_index_tilt`
  takes a half-spread panel, and the book summary returns the trades and the spread cost of each rebalance row.
  Without the panel every output has the bytes of `8590b2e`.
- Driver (`research/m55_driver.py`): stages `confirm` and `check` after `freeze`, with the same gates. Each stage
  checks the quote copy (`quote_files`: the manifest, the file hashes, and the Parquet row counts, no value) against
  the tracked quote manifest, and its digest enters `data_files_sha256`. Only the confirm and check stages parse
  quote values (`read_quotes`), after the earlier stage files and the frozen digest gate (`open_gate`) pass. Then
  `quote_table` checks the keys of the whole quote copy (seal window, repeat, match with the first pull), rows after
  the segment end too, and the three segments from cash, with dates from the calendar, cut every input at the
  segment end. So a bad key in a check-period row stops the confirm stage, but no value after the confirm end
  reaches a confirm result. The helpers that cut and check the screen window now take the period and its last
  month; the screen path calls them with the old values.
- Tests, synthetic only. The byte tests build the runner, the engine, and the driver from the bytes at `8590b2e`
  (`tests/m55_bytes_support.py`; CI checks out the full history). The new file `tests/test_m55_confirm.py` has its
  own xdist group, so CI runs it beside the driver group. Its long world (the coverage-stop world on a calendar to
  2025-12-31 with the seal rows out, SPY, events after 1992, Compustat quarters from 2010, a listing after the seal,
  and synthetic quotes with each invalid case) runs from coverage to check in about 400 s on this machine.
- Changed test values: none. In `tests/test_m55_driver.py` the small-world chain, `copy_until`, and the real-size
  loop name the five stages up to the freeze (`SCREEN_STAGES`), because `STAGES` now has seven, and each call
  passes an empty quote copy, because `run_stage` now needs one. No assertion changed.
- Run time: the confirm stage makes 22 engine calls (10 signal sets and the Family A screen baseline, two loader
  runs each) and the check stage 40, against 18 in the look and the screen. Each call reads frames from the first
  row of its seal segment (1961 before the seal), and in a profile the runner's input snapshots took about a fifth
  of the confirm time.
- Screen report (`research/m55_screen_report.py`, PR #301; coordinator scope grant). It checked run 2 against the
  digest of the current trial file and took `STAGES` as the run 2 stages, so after amendment 3 its 8 tests failed
  and the report could not be built again from the run 2 files. Now `RUN_FACTS[1]` holds the run 2 trial digest
  (`4f9cf222...f88a03`, amendments 1 and 2) and the five stages up to the freeze, and the report checks the run 2
  context against them. The provenance digest is still the run 2 digest, so the report bytes stay the same. The
  tests write run 2 with these facts; no assertion changed.
- Review round 1 (AUDIT FAIL, MATERIAL 1; AUDIT_2 PASS). M-1 (R9): `main` parsed every quote file before the
  tracked quote manifest, the stage chain, and the frozen digest gate. Now `main` gives `run_stage` the quote root,
  `quote_files` reads no value, and `read_quotes` runs only in the confirm and check stages after `open_gate`.
  Spy tests on `pq.read_table` and `read_quotes` prove that a missing or other tracked quote manifest, a missing
  chain, or another freeze digest refuses with no quote value parsed, through `main` and `run_stage`. The quote copy
  checks now run inside the logged block of `run_stage`, so each refusal reaches `run_log.jsonl`, and a missing
  `MANIFEST_local.json` refuses as `quote_copy_manifest_missing`. The first-pull load logs as before. The trial text
  now limits "no return after 1992-12-31" to WRDS data in the runs of this trial file, and
  `periods.confirm.segments` says that the quote key checks cover the whole copy; `TRIAL_SHA256` and the decision
  log carry the new digest. Changed test inputs, no assertion: the `quotes` fixture of the long world is now a copy on
  disk, so the chain parses its values through `read_quotes`, and the quote file tests call `quote_files` without
  the old `read` argument.
- Second pull: `reports/wrds_quotes_manifest_2025.json` (SHA-256 `cedf4cb3...8288`, 36 parts, 6,556,591 rows,
  vintage 2025-12-31), built and verified by the coordinator; amendment 3 now states the pull (trial SHA-256
  `f9122696...48e4c8`).
- Checks: the full suite and `ruff check .` run on a CI-shaped merge ref of the final commit
  (`git commit-tree HEAD^{tree} -p origin/main -p HEAD`), and both pass.

## 2026-10-08 - Milestone 5.5 public screen report of trial family v1

- Card m55-screen (prod-m55screen-3): `research/m55_screen_report.py`, `tests/test_m55_screen_report.py`, and the
  report files `reports/m55_screen_v1.md`, `reports/m55_screen_v1.json`, and `reports/m55_screen_v1_attempts.jsonl`.
  No driver, criteria, engine, loader, or trial file changed, and no test of them. Decision log: the entry of the
  same date.
- The script takes the run 1 and run 2 stage folders as arguments. It reads their stage files, the trial file, and
  the tracked manifest, and nothing else. It refuses with exit code 1 and writes no file when a `.sha256` file does
  not match its stage file, when the stage files of a run do not share one context or one chain
  (`m55_driver.read_stage` and the `previous` check), when run 2 was not made from the frozen trial file, when a
  run was not made from the tracked manifest's data (`m55_driver.check_data`), when a later stage's test B record
  differs from `m55_driver.record_test_b`, or when the shortlist digest that `m55_criteria.freeze_shortlist`
  recomputes from the screen records differs from the freeze file or `shortlist_digest.txt`. It adds no statistic.
  The only values it derives are counts, sums, and the min, median, and max of the path-break spans.
- Privacy (O-22, R11). The stage files hold per-position rows: path-break positions, blanked level windows, and B2
  rows, each with a date or a weight. The script drops them and keeps their aggregates. An output guard refuses
  when a per-position key or a private path reaches an output. The report names the stage folders only as
  `m55_screen_v1` and `m55_screen_v2`. It publishes the path-break weight sum as one total, not by exit class,
  because one class holds a single position.
- Review fix M-1 (Codex review round 1, MATERIAL, R11 under O-22). The look CW-PIT group and the S7 CW-PIT group
  held 17 and 16 failures, and both published their weight sums, so the difference gave one held event's weight.
  The fix applies the public weight rule of decision-log Ruling 4. `look_r4` gives the look R4 weights as totals
  over causes: `weight_rule` accepts two groups when their count differences, summed over causes, are 3 or more,
  or when they are cost cases of one loader run with equal counts. Equal counts in two loader runs fail, because
  the stage files hold no event identity. The candidate R4 and path-break groups keep counts only. The aggregate
  step drops `incoming_weight_max` and B2 `max_cw_share` everywhere. The output guard also refuses a single
  maximum weight anywhere and a weight key in a candidate group. The report lists each withheld value under
  `missing`. Every value that the report still gives is unchanged.
- Real run: `PYTHONPATH=src:. python -m research.m55_screen_report <run 1 folder> <run 2 folder>` wrote the three
  files, and a second run into another folder gave the same bytes. Every aggregate agrees with the run 2 producer
  report. SHA-256 after the M-1 fix: Markdown `4c6804e9...15936c`, JSON `e2a45728...e8f9c7`, attempts
  `2d75b3b1...2e666` (unchanged).
- Tests, synthetic only (stage files written with `m55_driver.write_stage`): the report from two small runs holds
  no per-position key and no private path, and a second run gives the same bytes; five damaged-file cases refuse
  with their reasons and write nothing; runs from another trial file or other data refuse; two nested R4 groups
  one event apart give no candidate weight, and the guard refuses a weight put back into a candidate group.
  `tests/test_m55_screen_report.py`: 8 passed in about 5 seconds. Full suite on a CI-shaped ref of the candidate
  (`git commit-tree HEAD^{tree} -p origin/main -p HEAD`): `3933 passed, 3 skipped, 69 warnings`, exit 0;
  `ruff check .` passed. On the plain branch ref the handoff lag test fails, as it must, because it reads `HEAD~1`.

## 2026-10-08 - Milestone 5.5 trial amendment 2 and the driver gate after the coverage stop

- Card m55-screen: amendment 2 to `docs/preregistrations/m55_trial_family_v1.json` with its decision-log entry
  (commit `5b75559`), then the driver, test, and docs change in the next commit. Decision log: the entry of the same
  date. No pinned module changes.
- Run 1 (2026-10-07, code `ebc9705`, real data) ran the coverage and calibration stages, and the gate refused the
  look after the calibration decision `ratio_coverage_low` (undefined share 0.1808 against the 0.10 limit). No
  return of any kind was computed. The owner chose option A on 2026-10-08.
- Trial file: five fields changed and two were added (`declaration_timing.amendment_2`,
  `primary_family.test_B.after_coverage_stop`). The file round-trips through `json.dumps(indent=2)` byte for byte,
  so a script made the edit, and a leaf-by-leaf check against `ebc9705` found no other changed leaf. The SHA-256 is
  now `4f9cf222...f88a03`.
- Driver: `TRIAL_SHA256` binds the amended file, and `GO_ON` is `("chosen", "ratio_coverage_low")`. `check_trial`
  also checks the go-on sentence of `order_after_freeze` and the test B stop sentence (label `stopped_coverage`,
  p_B = 1.0, Holm family of size 2). `run_stage` adds a `test_b` record to the look, screen, and freeze stage files:
  `stopped`, `label`, `p_b`, the calibration decision, and the SHA-256 of the calibration stage file. After `chosen`
  the record is open (`stopped` false, `label` and `p_b` null). The digest of `screen_and_shortlist.freeze` and
  `shortlist_digest.txt` do not change.
- The look and the screen call `run_index_tilt` with no g, and the engine adds the low-risk book only when g is
  given. A test now checks this on a world whose real calibration gives `ratio_coverage_low`.
- Tests, synthetic only. The world with the 1970 listing (37 of 354 rebalances without a ratio) now runs to the
  freeze with the shortlist `["S7"]`: 4 engine calls (the look and S7, two loader runs each), each with no g, no
  low-risk weight or calibration after the calibration stage, and test B stopped in each later stage file. Changed
  values: the gate case `ratio_coverage_low` now goes on, and the stop loop of the look, the screen, and the freeze
  holds the other three decisions. New checks: the `chosen` chain records test B as open; a freeze after a rechained
  `ratio_coverage_low` keeps the chain's frozen record and digest; `check_trial` refuses a changed go-on sentence or
  p_B. `tests/test_m55_driver.py`: 49 passed and 1 skipped (48 and 1 before). Full suite on the candidate tree:
  `3925 passed, 3 skipped, 69 warnings`; `ruff check .` passed.
- The stage context holds the trial and code digests, so the run 1 stage files do not chain to the amended driver.
  Run 2 starts at the coverage stage. No real data was read in this card.

## 2026-10-07 - Milestone 5.5 driver from coverage counts to the shortlist freeze

- Card m55-driver: `research/m55_driver.py` and `tests/test_m55_driver.py` (commits `0807473`, `b525e55`,
  `e7e5986`, and the gate change `693d49b`). No accepted module changed. Decision log: the entry of the same date.
- The driver runs the frozen trial family `docs/preregistrations/m55_trial_family_v1.json` on the WRDS working copy
  in five stages, one process each: `coverage` (signal validity counts and real starts, ME coverage, the
  missingness census, and R6 reason shares by later exit class; no return), `calibration` (the low-risk `g`, once,
  on the primary panel; no book return), `look` (CW-PIT against `vwretd`, the only look before a tilt return, and
  the `path_break_held` blank set of each loader run), `screen` (each candidate alone as a 2 percent TE tilt against
  the CW-PIT of the same run, both cost cases, and the R4 rerun as a second engine call on the `last_close` run),
  and `freeze` (`freeze_shortlist` and `shortlist_digest.txt`).
- Gates (R9): each stage writes `<stage>.json` and `<stage>.sha256` to a folder outside every Git checkout and never
  overwrites them. A stage refuses unless each earlier stage file exists, matches its digest, was made from the same
  trial file, code, and data, and names the digests of the stages before it. The trial file must have the frozen
  SHA-256 (`ab3b4ab0...16f4fe`), and the data manifest must match `reports/wrds_manifest_2025.json`. The look, the
  screen, and the freeze refuse unless the calibration decision is `chosen`. The freeze parses no data table.
  `run_log.jsonl` gets each `screen_record`, `check_paired`, `undefined_record`, and `freeze_shortlist` output with
  its declaration (the `tilt_stats` values stay in the screen stage file), each written stage digest, and each refusal
  or error raised after the output-folder, trial, code, and data checks. Refusal and error text masks each 5- or
  6-digit integer.
- Period: the driver cuts the signal tables, the engine frames, and `vwretd` at 1992-12-31 right after the load. No
  row, event, or spell start dated after 1992-12-31 reaches the engine, the criteria, or the signal builder, and
  each call refuses one. The one exception is the first 1993 row of the engine frames, kept as a date with every
  value blank because the engine input check needs a row after the window end. An end date after 1992-12-31 on a
  spell or link that starts on or before that date stays, and reads as open on every row up to 1992-12-31.
- Review, round 1: AUDIT (Codex) FAIL, MATERIAL 2 (rows after 1992-12-31 reached the engine and the freeze loaded
  raw data; the look and the screen ran after a calibration stop), ADVISORY 4. AUDIT_2 (Opus) PASS, MATERIAL 0,
  ADVISORY 7. Repairs `b525e55` and `e7e5986`. Round 2: AUDIT PASS, MATERIAL 0, ADVISORY 0; AUDIT_2 PASS, MATERIAL
  0, ADVISORY 2. Both seats ran the five stages on one synthetic world with each of the three commits. The frozen
  record digest `b7412549...`, the decision `shortlist_frozen`, and the shortlist `["S7"]` stayed the same.
- Gate change (card m55-drivergate, `693d49b`). At PR time the coordinator found that the frozen calibration rules
  (`choice` and `window_diagnostic`) name every calibration outcome other than `chosen` a stop or an owner decision
  (`window_diagnostic` calls `ratio_coverage_low` "the coverage stop"). `GO_ON` is now `("chosen",)`, so the look, the
  screen, and the freeze also refuse after `ratio_coverage_low`. The small test world gave `ratio_coverage_low` (37 of
  354 rebalances without a ratio, because of the 1970 listing), and with that fixed it gave `no_g_reaches_target`,
  because its names had no common risk. It now has a market factor (daily volatility 0.012; betas 1.8 and 0.3 by
  PERMNO parity), and 900013 lists in 1968 and joins the index in 1970 (18 of 354 without a ratio). Its real
  calibration chooses g = 1.0 (g = 0.5 fails), and the chain reaches the freeze with the shortlist `["S7"]`; the
  freeze record digest is now `20ed48ee...`. A world with the old 1970 listing gives `ratio_coverage_low` and stops
  before the look. The opt-in real-size world gets the same betas: without them its calibration gives
  `no_g_reaches_target`, so it already stopped at the look under the round 1 gate. Review: QA, then one round with
  both seats; the result is not in this entry.
- Tests: at `693d49b`, `tests/test_m55_driver.py` has 48 passed and 1 skipped (the opt-in real-size world), and
  the opt-in run (`M55_DRIVER_REAL_SIZE=1`) gives `1 passed in 1277.70s`. Full suite at `e7e5986`:
  `3923 passed, 3 skipped, 69 warnings`; `ruff check .` passed. The merge with main (`0be2be3`) changes docs only.
- Run time (macOS, 18 cores, one process): at `0807473` the real-size synthetic world (8,089 rows, 740 PERMNO
  columns) took 21.6 minutes for the five stages, with a peak resident memory of 12.7 GB. That run was not repeated
  after the round 1 and round 2 repairs. At `693d49b` (this card's world, with the market factor) the opt-in test
  took 21.3 minutes (look 618 s, screen 628 s), with a peak resident set of 11.4 GB. Estimate for the real run
  (about 1,100 columns): 450 to 500 s per engine call and up to 18 calls (the look and 8 candidates), about 2.5
  hours. Memory at 1,100 columns is not measured.
- No real data was read. No real return, signal, coverage, or calibration output exists.

## 2026-10-06 - Milestone 5.5 trial family v1 committed

- `docs/preregistrations/m55_trial_family_v1.json` is the reviewed draft (SHA-256 `bbc21fde...0281dc`) with four
  fields changed: `status`, `declared_on`, `code_pins`, and the loader commit in `declaration_timing` (`17e86ff` to
  `0c60805`). A script check confirmed that every other field equals the draft.
- File hashes were computed from `git show <commit>:<path>`. The manifest `reports/wrds_manifest_2025.json` has the
  same bytes at `4717a56`, `17e86ff`, and `0c60805` (SHA-256 `6dc96e69...`). The pull script hash differs from the
  manifest field `script_code_sha256` because that field also hashes the library version string.
- `m55_signals.py`, `m55_wrds_loader.py`, and the manifest are pinned at `0c60805`, which is not yet on main. If a
  pinned file changes before a run, an amendment comes first.
- No real data was read. No return, signal, coverage, or calibration output exists.
- Amendment 1 (sweep repairs V1 to V6) changed 21 fields and five pin entries, listed in the decision log (engine
  `cebb487`, criteria `1a70eb7`, signals and loader `312d284`; manifest bytes unchanged); a leaf-by-leaf script check
  against `e2d4ca2` found no other changed field. Three read-only review workflows found two material text defects
  (a missing low-risk fragility flag, blank months outside a comparison's span), both fixed. No real data was read.
- Round 1 corrections to amendment 1 changed five fields, `calibration.order`, and `status`, listed in the decision
  log; a leaf-by-leaf script check against `8959d74` found no other changed field. The S2 tolerance and the S7
  anchor months were checked against `research/m55_signals.py` at `312d284` (`np.isclose`, `anchors`, `s7`). No
  review workflow ran for this change. No real data was read.

## 2026-10-06 - WRDS loader and S2: unknown share bases are typed missing (Milestone 5.5)

- Card m55-loader-r6 on `0c60805` (sweep findings audit A-2 and O2-A2). Decision log: the entry of the same date.
- `market_equity` adds the column `basis_unseen` (`data_start`, `seal`, or none). With no factor row before
  `shrstartdt`, a fact dated before the first calendar row, or dated before the seal end with its basis row after
  the seal, makes the share count and ME `unmapped`. `intake_report` adds `share_basis_unseen`: the rows of the
  daily signal table that only this rule blanks, by case and year, with the last date, for all rows and for
  member-days; the Markdown report has a new section for it.
- `s2` reads `cfacshr` at each used quarter's `rdq` as well as at its basis date. A difference gives the new reason
  `split_in_basis_window`; a failed read at `rdq` gives that read's own reason. `_Signals.factor` returns
  `no_market_data` for a read on or after the seal start from a row before it.
- New tests: case A (a listing in the seal with a split after its fact, and a fact dated before the seal), case B
  (a fact dated before the first calendar row, until an observed fact is in use), the round 1 control (a prior
  factor row), the intake counter by case and year, and S2 split ex-dates inside and outside (rdq, known date] for
  q, q - 4, and a prior quarter, with a stale and an absent factor at `rdq` and a small stock dividend; a factor
  read across the seal (real dates, then S2 end to end with the seal moved into the fixture by `monkeypatch`).
- Producer self-review (five lenses, two refuters per finding, synthetic probes only): one material defect, the
  first month of the seal under the one-month as-of read, now fixed. Advisory fixes: the counter now holds only the
  rows this rule blanks and splits out member-days; an empty calendar no longer fails; a Case A test on a calendar
  that keeps 2020-07-31 (the real pull seals that row, so it is a test of the rule only). Of the 17 review mutants,
  14 failed the two test files; the added tests catch two of the other three, and the last (no prior-factor guard
  on the data-start line) is equivalent on the production path. Five mutants of the fixes all fail. A differential
  run against `0c60805` (400 seeds, before the fixes) changed ME and share counts only on `basis_unseen` rows and
  S2 only where a quarter's factor at `rdq` differs or cannot be read; S1 and S3 to S8 were identical.
- Changed old tests (each asserted the old behavior on input that is now a typed case): the loader world's share
  facts start at the first calendar row (were 1985-01-01, before it); `me_case` puts its first row on the fact
  date 1985-01-01 (was 1985-01-02); the D5 share-count test's rows start on 1985-01-01 (were 1990-11-01); in
  `test_sparse_first_eps_after_split_must_keep_sue`, a split on 1999-07-01 between the quarter's `rdq` and its July
  EPS row now gives `split_in_basis_window` (was the no-split value).

## 2026-10-06 - WRDS loader: round 1 review fixes (Milestone 5.5)

- Card m55-loader-fix-r1 on candidate `17e86ff` (GPT-M1 to M3, Opus M-1, trial GPT-R1-03, OI-11, OI-12, and the
  addendum item 7). Decision log: the loader entry, items 1 to 7.
- `market_equity` takes the PERMNO's full daily rows (`history`) and the calendar. A second `merge_asof`
  (backward, exact match excluded) finds the factor before `shrstartdt`; a gap between `shrstartdt` and the basis
  row with a factor change makes ME and the new `share_count` NaN (`unmapped`). `member_market_equity` caches the
  member-row result for the intake and the signal table, whose `shrout` is now the D5 count.
- `_fiscal_conflicts` keeps the first-known record per fiscal key and per `datadate` (a loop over the few gvkeys
  with a clash). The GPT probe test shows that a later second FY record leaves S4 unchanged. URQ conflicts are
  resolved per table: `fund_quarterly` on its known date, `announcements` on `rdq`.
- A producer self-review (six lenses, two refuters per finding, synthetic probes only) found one defect, the
  announcement clock, and six test gaps where a mutant of a fix survived. After the fixes, all ten named mutants
  fail the loader tests (36 tests).
- `disappearances(data, run)` sets the effective row to the later of the row after the last valued row and the
  `Y` row, and flags `reference_valued`. `daily` adds a second path with the `Y` returns removed for the
  `last_close` run. The engine's H-8 check needs a close on the row before the effective row, so `tilt_frames`
  refuses an event after rows without a value; there are none in the real files.
- Real rerun (about 22 s): every intake check passes; the tracked manifest is unchanged.

## 2026-10-06 - Gap members leave the low-risk ratio (Milestone 5.5, card m55-ratio-gap)

- Base `e50e8d6`. `whole_book_ratio` takes an optional per-member `short` flag (no valid return before the window,
  from `rebalance_members`); `lowrisk_weights` forwards it; `rebalance_targets` and `calibrate_lowrisk` pass it for
  the traded set. A NaN after a member's first-ever return is a gap: the member is left out of both books in the
  ratio and counted (`ratio_gap_members`, `ratio_gap_cw_share`, both added to `RATIO_FIELDS`). Leading NaNs still
  remove rows. `short=None` means that no member has a return before the window (a direct call on a bare window).
- The kept columns are selected with `window.loc[complete, kept]`. This keeps the column-major array of the old
  `window[complete]` path. `np.ix_` gave a row-major array and changed the last bit of the volatilities; T9
  (`test_no_pin_ratio_is_the_round_one_value_on_the_fixture`) caught it.
- New tests (synthetic only): (a) `test_gap_member_with_history_is_left_out_and_counted`; (b)
  `test_window_that_starts_inside_a_gap_is_a_gap_not_leading` on the build and calibration paths; (c)
  `test_new_listing_stays_leading_and_a_later_gap_leaves_it_out`; (d)
  `test_no_defined_partial_value_depends_on_a_gap_row` and `test_gap_rows_move_nothing_on_the_production_path`;
  R1 `test_gaps_and_first_returns_at_or_after_r_change_nothing_at_r` (gaps and a first close at rows >= r).
- Changed existing tests: the gap-case assertions of the GPT-R1-01 and GPT-R2-01 fixture tests, T3 (regime), and
  T4 (missing price at r - 2), which encoded the old rule. Six spies got a forwarding `short=None` parameter; the T10
  stub record also got the two new keys.
- Mutation checks: eight mutants killed (flag ignored, no exclusion, build path without the flag, calibration path
  without the flag, flag inverted, kept weights renormalized, gap rows counted as leading, flag set from whether the
  member ever returns).
- Internal review workflow (five lenses, two skeptics per finding): MATERIAL 0, ADVISORY 13. Open items for the
  coordinator: no bound or grid aggregate on `ratio_gap_cw_share` (the grid's `max_pinned_cw_share_defined` is an
  upper bound), and the R6 exit-class split needs the gap members' IDs.
- Full suite: 3701 passed, 2 skipped, exit code 0; `ruff check` clean.

## 2026-10-06 - Declared blank months in the criteria (Milestone 5.5, card m55-critmask)

- `research/m55_criteria.py`: `BLANK_REASONS`, `check_blank`, and `blank_record` are new. `check_series` and
  `check_paired` take `blank_months`: a declared month has no row, the period rules use the rows and the declared
  months together, and the result holds the months with values. `screen_record`, `screen` (a candidate key),
  `composite_test`, `composite_means`, `low_risk_test`, `low_risk_check`, `primary_decision` (one confirm and one
  check declaration), and `secondary_family` pass the declaration on and add the blank keys to their records. The
  statistic functions did not change; their docstrings state how a blank month is treated.
- Tests: 12 new tests (53 in the file). A declared month is left out and each statistic equals the one on the
  joined series (screen record against the same values on months with no gap; HAC t, bootstrap, drawdowns, and the
  confirm means against direct calls); the minimum-month rules count the months with values; an undeclared gap, a
  declared month with a row (value, NaN, or infinite), and books that blank different months refuse; the period
  rules and the check gap still hold; the digest changes when the blank set or its counts change. The 41 earlier
  tests pass unchanged.
- Identity: a scratch script ran the `e8135bc` module and this module on 528 calls with no declared month (46 of
  them refusals). The canonical JSON of every output and the text of every refusal were the same. In the suite, the
  equality test pins the `e8135bc` record keys and values at 1e-12, not a digest: the HAC t uses `np.dot`, and its
  last bit can differ between BLAS builds.
- Self-check before review (Opus subagents): 48 mutation probes on the new paths. 44 were killed at first; of the 4
  survivors, 3 are equivalent, and the fourth (no `blank_month_has_row` case in the check period) now has a test.
- Backlog (ADVISORY): no floor on the months with values in the confirm and check periods after blank months (only
  the bootstrap 12-month minimum); no ceiling on declared months, so a declaration can stand for the tail of a
  short confirm series or extend the check end. The record lists every declared month.

## 2026-10-06 - Check gap covers the post-seal warm-up (Milestone 5.5)

- `research/m55_criteria.py`: `CHECK_GAP_MONTHS` (2019-07 to 2021-08) replaces `SEAL_MONTHS` (2019-07 to 2020-07)
  in `check_series`; the docstrings and the `seal_month` refusal text name the check gap. No other logic change.
- Tests: the constant (26 months); a check series with a 2019-07, 2020-07, 2020-08, or 2021-08 row refuses; the
  series that skips exactly 2019-07 to 2021-08 passes; the old seal-only gap (rows for 2020-08 to 2021-08) refuses;
  a missing 2021-09 refuses with `month_missing`. The shared synthetic `CHECK` index now resumes at 2021-09.
- Observed: the old seal-only series refuses with `seal_month`, not `month_missing`, because the gap-month check
  runs before the contiguity check; the card expected `month_missing`. The order is unchanged (no logic change).
- Mutation: with the old range restored, 13 of 41 criteria tests fail.

## 2026-10-06 - Remove private and home paths from tracked files (R11)

- The repository is public, and R11 keeps private paths private. Tracked docs, coordination cards, and reports
  named the private data root and the owner's home directory. They now use `<private_data_root>/...`,
  `<repo>/...` (this repository root only), and `<home>/...` (other home paths, such as older checkouts). The
  rest of each line is unchanged.
- `research/eodhd_factor_diagnostics_dry_run.py`, `eodhd_factor_diagnostics_experiment_log.py`,
  `eodhd_factor_diagnostics_readiness_review.py`, `eodhd_limited_factor_diagnostics_brief.py`, and
  `eodhd_limited_factor_diagnostics_review.py` had a default bundle under the private data root. Their config path
  fields have no default now, and `main` takes the bundle path as a required argument. In
  `research/real_data_multifactor_diagnostic.py`, `default_data_dir` and `default_inventory_path` read
  `EFR_EODHD_DATA_DIR` and `EFR_EODHD_INVENTORY_PATH` and refuse when they are not set; the parent walk for a
  `private_data` directory is gone. An explicit path gives the same behavior as before.
- `test_tracked_text_names_no_private_path` scans the content of `git ls-files` for `/Users/<name>`,
  `/home/<name>`, and the `private_data` name with a slash. The allow list holds two guard patterns and six
  attempt reports whose SHA-256 values `reports/dividend_comparison_release_manifest.json` pins; those six still
  hold home paths.
- Git history keeps the old paths (owner decision: no history rewrite).

## 2026-10-05 - WRDS loader: coordinator decisions P-9 and IBES currency (Milestone 5.5)

- Card m55-loader-p9 on candidate `4717a56`. P-9 option (a): `signal_tables` no longer reads URQ `ajexq` and
  supplies 1.0 on every `fund_quarterly` row; `ajexq_check` and its refusal are replaced by
  `urq_ajexq_aggregate`, which no longer reads the current-vintage `comp_fundq.ajexq`. S2 in
  `research/m55_signals.py` is unchanged.
- New test: A's quarters reported before its 2-for-1 split carry pre-split EPS and a current-vintage URQ `ajexq`
  of 2; S2 at a rebalance after the split equals S2 of the same firm with no split (bit-identical), and the URQ
  factor would move it. A second test shows that a URQ `ajexq` of 2 changes no supplied row.
- IBES: FY1 rows with a currency other than USD (a missing currency counts as other) are dropped in
  `signal_tables` and counted by year. The intake check compares the FY1 rows of the inputs with the keyed USD FY1
  rows of the file.
- Real rerun (about 14 s): every intake check passes, the 695 rows drop, and the tracked manifest is unchanged.

## 2026-10-05 - WRDS loader for the engine and signal inputs (Milestone 5.5)

- New module `research/m55_wrds_loader.py` and `tests/test_m55_wrds_loader.py` (card m55-loader, branch
  `claude/m55-wrds-loader` from `claude/m55-signals` at `5cf5c84`). The tests use synthetic tables only.
- `load` checks each main file's SHA-256 and row count against `MANIFEST_local.json` and refuses a mismatch, a
  missing file, an unexpected file, or a sealed path. A test patches `pyarrow.parquet.read_table` and `Path.open`
  and shows that no sealed path is opened; `write_manifest` hashes only the bytes of the sealed files.
- `price_path` is vectorized: a grouped cumulative product of (1 + `dlyret`) from each segment's first priced row.
  The real run found 82 member rows where CIZ's `dlyprevdt` points at a row with a price and no return. That
  return is not in the path; `tilt_frames` exposes the next row as `path_break` so the driver blanks level windows
  that hold it (decision log P-1).
- `market_equity` uses two `merge_asof` joins: the share row at t - 136 days, then the first factor row on or after
  its start. The reason order is no close at t, no share row, stale share row, no basis factor.
- Mutation check (before the `ajexq` check): 13 hand mutants (the 136-day boundary, the inclusive end, the stale comparison, the basis
  direction, the delisting return, the cash-merger rule, the terminal row, the engine end date, the URQ known date,
  the effective date, the seal window, the exact-split share, the chain flag). One survived (the exact-split share);
  a new test case kills it.
- `ajexq_check` joins URQ quarters to CRSP 2-for-1 splits through the CCM link valid at `rdq`. On the real files
  it fails: URQ `ajexq` equals the current `comp_fundq` value on every matched row, so `signal_inputs` refuses
  (decision log P-9). The loader note expected the check to catch exactly this case.
- Real run on the main files: about 26 s for the intake and two windows. D2, SPY, D7, FY1, and `check_inputs`
  pass; the URQ `ajexq` check fails. Aggregates are in the m55_loader intake report.

## 2026-10-05 - Point-in-time signals S1 to S8 on synthetic fixtures (Milestone 5.5)

- New module `research/m55_signals.py` and `tests/test_m55_signals.py`. Card chain on base `8420e28`: `ac3530e`
  (first build), `dd8a15b` (coordinator revision), `051d071` (repair round 1), `3a93573` (round 2 coordinator
  decisions), then a records commit with one test. No real data was read.
- Review round 1 on `dd8a15b`: GPT FAIL, MATERIAL 5; Opus FAIL, MATERIAL 2, ADVISORY 7. Main findings: later
  revisions replaced first-reported values, the IBES link resolved at t and not at each `statpers`, a quarter was
  read before its report date, and absent price anchors were filled.
- Review round 2 on `051d071`: GPT FAIL, MATERIAL 2, ADVISORY 2; Opus FAIL, MATERIAL 1, ADVISORY 8. Main findings:
  an IBES row not usable at t could change the selected month, and `epspxq` and `ajexq` could come from different
  rows.
- Coordinator decisions C-5 to C-9 (one S2 pair row, `cfacshr` basis with no read at t, the usable cut before the
  monthly grouping, the declared CRSP-history sample rule, the reason order) are in `docs/decision_log.md`. Round 2
  mutation run: 13 of 13 mutants killed.
- Narrow verification of `3a93573`: GPT PASS, MATERIAL 0, ADVISORY 0; Opus PASS, MATERIAL 0, ADVISORY 3.
  O3-A1: `test_max_age_ibes` now keeps the 2000-08-15 row (after t); the mutant that takes the stale age from the
  last row of all dates survives the old test and fails the new one. O3-A3 is fixed in the card report. O3-A2
  goes to the backlog.
- Full suite on the records commit: exit code 0; 3679 passed, 2 skipped (platform `longdouble`), 0 failed,
  69 warnings, in 361 s.

## 2026-10-05 - Declared signal set for the index tilt (Milestone 5.5, card m55-signal-sets)

- Base `6395511`, commit `e50e8d6`. `TiltInputs` gets `signal_ids` and `min_valid` (defaults `SIGNAL_IDS` and
  `MIN_VALID_SIGNALS`, which is 4). `check_inputs` refuses with `signal_set_invalid` when `signal_ids` is not a
  non-empty tuple of unique strings, when the signal keys do not equal `signal_ids`, or when `min_valid` is not an
  integer (bool refused) from 1 to `len(signal_ids)`. `composite_scores` and `rebalance_targets` use the declared
  set. `half_rule(n) = ceil(n / 2)` gives the O-21 screen rule; the driver passes it, and the engine does not call
  it. Each signal value must already carry its declared sign. Synthetic fixtures only; no real data was read.
- Bit identity with defaults: a scratch script ran the `6395511` module next to the new module and compared every
  output of `build_targets`, `run_index_tilt`, and `calibrate_lowrisk` exactly (1,348 objects, all identical). All
  167 existing tests in `tests/test_m55_index_tilt.py` pass unchanged.
- New tests (18 cases): the defaults and `half_rule` for n = 1 to 8; the default set in another order; one signal
  (hand values and end to end); three signals with `min_valid` 2; the S-style set `("S1", "S4")` end to end; 11
  refusals; and the default set with a missing Family A frame.
- Mutation checks: three mutants killed (`min_valid` ignored, 4 failed; composite loop over `SIGNAL_IDS`, 4
  failed; rebalance loop over `SIGNAL_IDS`, 2 failed).
- Review round 1: AUDIT (GPT) PASS, MATERIAL 0, ADVISORY 0; AUDIT_2 (Opus) PASS, MATERIAL 0, ADVISORY 3. Each seat
  compared the default outputs with the base on its own (GPT 1,129 objects; Opus 3,005 objects in 16 cases) and ran
  a future-perturbation probe on a declared set. The Opus seat killed ten more mutants (M3 to M12). Advisories: A-1,
  a 127-character docstring line at `research/m55_index_tilt.py:253` (style only, still open); A-2, the cap loop
  refuses with `tilt_loop_not_converged` for a one-signal set on the 12-name fixture (fails closed; a note for
  driver fixtures); A-3, the trial file must state `min_valid` for the Family A baseline.
- Full suite on `e50e8d6`: 3694 passed, 2 skipped, exit code 0; `ruff check` clean on the changed files.

## 2026-10-05 - Low-risk book and its calibration on synthetic fixtures (Milestone 5.5, O-20)

- Card chain on base `8420e28`: `667ff00` adds the `lowrisk` book (`budget_weights`, `lowrisk_weights`,
  `calibrate_lowrisk`) with TILT bit-identical to the base; `ba71a67` (repair round 1) makes the ratio undefined
  above a pinned-share limit, adds the 10 percent coverage stop, and records late-grid refusals; `a7eb43b` (repair
  round 2, expert decision) measures the ratio on the whole book on complete-case rows with a two-sided median
  bracket and retires `LOWRISK_PINNED_MAX`; `f64e816` (follow-up, tests only) tests the ratio rows on the
  production path and the bracket and window-diagnostic boundaries. Synthetic fixtures only; no real data was read.
- Review round 1: AUDIT (GPT) FAIL, MATERIAL 1 (GPT-R1-01: the free sub-book ratio drops pinned holdings);
  AUDIT_2 (Opus) PASS, MATERIAL 0, ADVISORY 6. Review round 2: AUDIT FAIL, MATERIAL 1 (GPT-R2-01: the 2 percent
  pinned-share limit does not bound missing risk); AUDIT_2 PASS, MATERIAL 0, ADVISORY 1 (ADV-R2-01, untagged rows of
  a `g` refused later; fixed with `g_status`).
- Expert step (two rounds used): a workflow with three critiques and one judge. The coordinator adopted the judge
  rules R-a to R-j and tests T1 to T12 without change, plus one addendum on the window diagnostic. The rules are in
  `docs/decision_log.md` (low-risk calibration entry). Mutation checks on `a7eb43b` killed all eight mutants
  (suffix rows, defined-only median, floor 125, coverage stop in the diagnostic, constant `g_status`, free-only
  ratio, `names` window in the row mask, no ambiguous stop).
- Verification of the expert step: AUDIT (GPT) PASS, MATERIAL 0, ADVISORY 1 (GPT-R3-A01, T6 did not run the
  calibration caller); AUDIT_2 (Opus) PASS, MATERIAL 0, ADVISORY 4. The follow-up `f64e816` closes GPT-R3-A01 and
  Opus ADV-R3-01 to ADV-R3-04 with tests and report text only; the coordinator checked that its diff touches tests
  only.
- Carried to the real-data driver card: the 1963-1992 missingness census before the freeze, the daily data span and
  first full 252-row anchor, the R6 exit-class split, the bid/ask-midpoint day rule, and Opus ADV-05. Open question
  for the real run: cap-loop convergence at high `g` (`lowrisk_loop_not_converged` fails closed).
- Full suite on `f64e816`: 3676 passed, 2 skipped, exit code 0.

## 2026-10-04 - Signal-screen criteria module (Milestone 5.5)

- `research/m55_criteria.py` adds the period guards, the screen record and shortlist with a frozen digest, test A
  (intersection-union against SPY and CW-PIT), test B (non-inferiority and the bootstrap volatility ratio), Holm over
  the primary family, the stop rules, BY for the secondary family, drawdown episodes, and the dated screen cost
  schedule (30 + 30 bp before 1975-05, 10 + 30 bp to 1992-12, then the engine schedule). Synthetic series only.
- Review round 1 on `22f46a7`: AUDIT (GPT) FAIL, MATERIAL 2 (the confirm gate checked only the record's own digest;
  complex and nullable boolean values passed the input check); AUDIT_2 (Opus) FAIL, MATERIAL 3 (the secondary family
  had no gate; six wiring mutations and three bootstrap mutations passed the tests). Repair `3e57783` fixed all five
  and six coordinator ADVISORY decisions; 18 of 18 producer mutations fail at least one test.
- Review round 2 on `3e57783`: AUDIT (GPT) PASS, MATERIAL 0, ADVISORY 0; AUDIT_2 (Opus) PASS, MATERIAL 0,
  ADVISORY 6. The Opus seat caught 60 of 64 mutation probes; the survivors are equivalent or nearly so.
- For the run-script card: check months from 2020-08 still read seal-window prices through their 252-day or
  12-month lookbacks (OPUS-R2-A1; decide where the post-seal check segment starts); tie the composite series to the
  frozen shortlist and store the freeze record as plain JSON (R2-A5); `freeze_shortlist` should check record months
  and refuse a `None` IR (R2-A4).
- Backlog: OPUS-CRIT-A03, A05, and R2-A6 go to the trial file text; R2-A2 and R2-A3 (two small tests).

## 2026-10-03 - Delisting-at-rebalance execution rule (Milestone 5.5 B2)

- `rebalance_targets` no longer refuses when a target member settles at r on an event first known at r. The name
  leaves the traded set at r; its held position settles under R4 in both books through the unchanged engine path.
  Scores, ranks, the covariance window, and b stay at r - 1, and the ranks keep the excluded names. CW-PIT
  renormalizes over the traded set; TILT runs the same tilt, cap, and TE step on it. Each rebalance records the
  count and the r - 1 cap-weight share of these names.
- Reviewed candidate `e13317f` on base `44caf32`; after PR #290 merged it was rebased onto `ddfb032` as `30d7c59`
  with the same diff. Review round 1: AUDIT (GPT) PASS, MATERIAL 0, ADVISORY 0; AUDIT_2 (Opus)
  PASS, MATERIAL 0, ADVISORY 4. The Opus seat ran mutation probes (ranks over the traded set only, a wrong share
  denominator, a constant share); each was caught by at least two tests.
- Backlog: OPUS-B2-A1 (refuse when an excluded name has a close at r; the input contract already rules this out),
  A2 (no B2 test row where the TE scale binds), A3 (hand values for the four-stock unknown case).
- The engine branch also fixed a ruff E721 line in `check_inputs` (eligibility dtype) and added a dtype test; PR #290
  CI had failed on it.
- Full suite on the candidate: 3602 passed, 2 skipped.

## 2026-10-02 - Index-tilt engine on synthetic fixtures (Milestone 5.5)

- New module `research/m55_index_tilt.py` builds a CW-PIT book and a TILT book per monthly rebalance and runs both
  through the existing book engine. `src/backtest/portfolio.py` gains a `proportional` weighting scheme and a dated
  cost schedule; no existing result path changes. Synthetic fixtures only; no real-data return was computed.
- Review round 1: AUDIT (GPT) FAIL with 4 MATERIAL; AUDIT_2 (Opus) PASS with 9 ADVISORY. The MATERIAL findings were
  event availability before the cutoff (`known_at`), members with c = 0 drifting under renormalization, the first
  rebalance cost outside the first measured month, and non-finite inputs. All four were fixed with tests.
- Review round 2: AUDIT FAIL with 1 MATERIAL (a one-rebalance window reported a month after `end`); AUDIT_2 PASS
  with 3 ADVISORY (B1 inexact natural zeros, B2 delisting at the rebalance row, B3 test gaps). Per the two-round
  limit the expert step fixed GPT-R2-01, B1, and B3, and checked the fix with a mutation run (9 of 9 caught), an
  adversarial review, and a boundary probe of 728 random windows. The adversarial review found one more MATERIAL
  case (a calendar month with no rows), fixed with `calendar_month_missing`.
- B2 is decided as an execution rule for the next card (`docs/decision_log.md`, engine defaults entry).
- Backlog, unchanged: Opus A1 (cap-loop stress; the loop refuses when one member holds about 47 to 87 percent of the
  cap weight, which cannot occur on S&P 500 weights), A5, A6, and A9. For the freeze card: a held member with no
  close on the `end` row stops the run (`halt_gap_return_v1`).
- Full suite after the expert commit: 3584 passed, 2 skipped.

## 2026-10-02 - Index tilt chosen as the next line of work (O-17, O-18)

- Three design notes (untracked, `coord/reports/m6_prep/`) each got one adversarial critique and one revision. The
  tilt note's critique found eight MATERIAL issues, including an overstated power estimate and a missing rule for
  members without market equity. The CRSP note's critique found seven, including the link path for unpriced members
  and the share-count lag (R1). All were fixed before the owner saw the notes.
- The controller gains the owner-confirmed process-failure row for private-data cards (O-18).

## 2026-10-02 - Milestone 5 owner report corrected (O-16)

- A workflow traced the Milestone 5 conclusion through every step report, trial file, and review record. A second
  agent checked each extracted claim, and a critic tested the conclusion. The coordinator read the key numbers
  again from `reports/m5_step4.json`.
- `reports/m5_owner_report.md` gains the O-16 headline and its limits, and it closes GPT-S6-R1-A1 to A3. Every added
  number is quoted from a committed file.
- Correction found by the next-milestone inventory: the exit class `index_removal_still_trading` means "still
  trading at the data end" and includes current members (`research/m4_7_universe_build.py`, `exit_class`). The
  report and the OPUS-S4C-A5 backlog row no longer say that these unpriced members are later index removals that
  likely lift the levels; the direction is not known.

## 2026-10-02 - Incident: an inventory script opened seal-listed private files

- What happened: the coordinator dispatched an untracked inventory of the step 4 unpriced members. Its prompt named
  the quarantine folders as places to look and did not list the seal's never-opened files. A scratch script then
  opened files that both seal records in `src/data/holdout_partition.py` list under
  `holdout_value_files_never_opened_downstream`: `raw/**` (`real_v1`), `raw/eod/*.json` (`real_v2`),
  `quarantine/**`, and one older raw acquisition snapshot. Some of these hold rows from the seal window.
- Scope: the script kept date columns only and printed counts within the two segment spans. A scan of every agent
  transcript of that workflow found no seal-window date next to a price or return value. No model saw a seal-window
  value. Every count in the inventory was rerun from `read_discovery` partitions only.
- Cause: the dispatch prompt, not the agent. Proposed rule for the owner to confirm: a card that lets an agent read
  private data lists the seal's never-opened paths, and any script reads bars only through `read_discovery`.
- Owner rulings needed: whether the seal stays usable as is, and whether a later part 2 diagnostic may open
  `quarantine/**`. The coordinator recommends yes and no.

## 2026-10-02 - Simplified Technical English writing target (O-15)

- `AGENTS.md` gains one Writing Style line: write at about 80% of ASD-STE100. No test enforces it.
- The O-14 decision entry now separates relocated instructions from habits dropped as unneeded (advisory O14-R1-A2).

## 2026-10-01 - AGENTS.md simplified and the ablation rule removed (O-14)

- `AGENTS.md` 200 to 136 lines; R1–R12 and Owner Process Constraints verified unchanged by diff. The controller gains
  the same-PR lifecycle authorization, Review Priorities, and the process-failure procedure, and loses its Ablation
  section. `docs/ablation_round2.md` is deleted.
- The governance tests that pinned moved text now read it from the controller. The ablation section test is replaced
  by a test that the retirement rule exists and that no Ablation section remains.
- The auto-mode classifier blocked the coordinator's direct rewrite of `AGENTS.md`; the owner copied the
  coordinator's draft into the worktree.

## 2026-10-01 - Ablation rule changed to triggered, budget-capped passes (O-13)

- The ablation evaluation measured production-line deletions by path class from git history and token use from
  session transcripts, deduplicated by message ID. A second agent recomputed the 195.6 million token total and
  the PR #259 diff (+187/-36,713) independently. The report and its scratch evidence stay out of Git.
- AGENTS.md "Ablation" and its governance test now describe the triggered, budget-capped rule. Docs and one
  governance test; no code, data, or result changes.

## 2026-09-30 - Process failure rule: no merge of a commit added after the last review round

- The owner confirmed the PR #281 incident (the incident entry of the same date) as a P1 process failure. The controller's Process Failures
  table gains the row "Merging a PR whose head includes a commit pushed after the last required review round that
  the required seats have not reviewed", and Protected Merge Eligibility now states that reviews must cover the
  merge head: a later commit, a CI fix included, makes the PR ineligible until the required seats review it.
- Docs only; no code, data, or result changes.

## 2026-09-30 - Milestone 5 owner report and O-12 record

- Docs only: `reports/m5_owner_report.md`, the O-12 entry in `docs/decision_log.md`, and the step 6 status in
  `docs/current_roadmap.md`. Every number in the report is quoted from a committed report or record named beside it;
  no code, data, or result changed.
- Coordinator verification of `b6464da` checked 88 claims: `MATERIAL: 0` and 8 ADVISORY findings (V6-01 to V6-08:
  wording, period labels, the census attribution, and missing citations; no wrong number). All 8 are fixed in the
  report. V6-05 traced the VP-2 exposure figure to the M4.7 coverage census on `real_v1`, not the M4.8 census; the
  upstream mislabel in committed files is a roadmap backlog row, and those files are unchanged.

## 2026-09-30 - Milestone 5 step 5 deferral record (O-11)

- Records only: the O-11 entry in `docs/decision_log.md` and the step 5 status in `docs/current_roadmap.md`. No code,
  data, or result changed; no step 5 trial amendment, signal, or return exists.
- The step 6 design note is untracked (`coord/reports/m5_step6/design_note.md`). Its checks were schema, coverage,
  and file-count checks only; the seal-window files were counted, not opened.

## 2026-09-30 - Incident: PR #281 merged a commit no review seat had seen; live step 4 report check restored

- Incident (identified by the coordinator): PR #281 was squash-merged as `03e06b5`. Its last commit, `7d24903`
  (the fix for two CI failures that depend on the platform), changed `research/m5_step4b.py` and
  `tests/test_m5_step4b.py` after the last formal review round, and no formal seat reviewed it before the merge.
  That code is on the real-data path, so the merge lacked its required review.
- Retrospective review: one GPT seat reviewed the exact merged commit `03e06b5` (tree equal to `7d24903^{tree}`).
  Result `MATERIAL: 0`, one ADVISORY (RETRO-GPT-01). The `cache_files` refusal leaves every valid record on the old
  path; the new golden is the pre-change summary byte for byte (`8868e017...`); `reports/` is unchanged.
- RETRO-GPT-01: `7d24903` replaced the byte pin on the report rendered from the recomputed summary (`c915eab5...`)
  with a pin on the report rendered from the stored, key-sorted golden. Summary comparison ignores dictionary
  order, so a change to the order of report rows passed every check: reversing the sleeve table's segment order
  moved 24 report lines and no test failed.
- Fix (`tests/test_m5_step4b.py`, new `tests/fixtures/m5_step4_synthetic_report.md`, the pre-change live report,
  SHA-256 `c915eab5...`):
  - `test_step4_live_report_matches_the_pre_change_report` renders the report from the recomputed in-memory summary
    and compares it with that file line for line. Text outside decimal numbers must match exactly, in order; each
    decimal number must keep its printed places and may differ by one unit in its last place, because a last-bit
    difference can move a value across a rounding boundary.
  - `test_step4_live_report_check_catches_an_order_change` reverses the sleeve segment order: the summary comparison
    passes, the report check fails on lines inside the sleeve table only. It also shows that the comparator accepts
    one unit in a last place and rejects two.
  - The summary comparison and the stored-golden render pin stay. Their docstrings now state that the float bound
    (1e-9 relative plus 1e-12 absolute) also accepts deterministic changes smaller than it.
- Evidence: the same mutation in the source (`describe` in `research/m5_step4.py`, reverted) passes the merged
  test and fails the new one. Moving every other synthetic price by 1 ulp, up or down, changes the summary SHA-256
  but changes no report byte, so the one-unit allowance is a margin, not a measured need. No Linux run was made.
- No committed output or result changes.

## 2026-09-30 - Milestone 5 step 4b runner and real_v2 run (DIAGNOSTIC_ONLY)

- Authority: amendment 5 revision 2 (`e4d73ce`, SHA-256 `a712188c...0c75c`), O-5 and O-9 as extended to step 4b, and
  O-10 (offline cache reads only). The run made 0 SEC requests and wrote nothing inside the snapshot, the SEC cache,
  or the local CIK-map directory; an audit hook guarded all three.
- Code: `research/m5_sec_signals.py` (the as-filed rule and BM_AF, EP_AF, GP_AT_AF) and `research/m5_step4b.py`
  (pins, offline SEC reads, member-day statuses, R0_9 against R0_6, S4b.ADD, coverage tilt, report). Commits
  `3744acc`, `e88cea8`, `4200cf1`.
  - `research/m5_step4.py` gained default-preserving parameters only: `run_books` signal IDs, `class_layer` and
    `rule_weights` without R2, `class_returns` and `load_public` sleeve and theme sets, and the split-only close
    kept in `SegmentInputs`. The step 4 synthetic JSON and report keep their SHA-256 values (`8868e017...`,
    `c915eab5...`), and the real run recomputed the step 4 results equal to `reports/m5_step4.json` apart from run
    metadata (a new refusal, `step4_regeneration_mismatch`, guards this).
  - A second new refusal, `sec_rebalance_rows_mismatch`, checks that the engine's scheduled rebalances equal the
    evaluation resets, because the SEC panels hold values only at signal rows r - 1.
- Tests: `tests/test_m5_step4b.py` (33) with synthetic companyfacts in `tests/m5_step4b_support.py`; they cover the
  23 amendment 5 required tests and the three round 2 rulings (same-day 10-K and 10-K/A, stale before
  `concept_missing`, a retained halt whose status and holding stay distinct). Step 4, reused-module, and structure
  tests passed (377) before the code commit.
- Pre-run counts on the SEC cache (counts only): 0 first-filed keys with distinct values inside one accession, and 0
  fiscal-year-end instants whose status depends on which same-day accession is used, so neither edge binds.
- Run (`reports/m5_step4b_attempts.jsonl`, two attempts):
  - Attempt 1 refused `sec_identity_pool_mismatch` after 24 seconds, before any sleeve. The check read warm-up rows
    before row d0 - 1, where 23 assets outside the pinned map (16 pre, 7 post) appear before any ranking set or
    member-day. Fixed in `4200cf1` to rows [d0 - 1, last book row], with a synthetic test.
  - Attempt 2 completed in 2,059 seconds.
- Outcome: `not_join`. R0_9 meets 2 of 8 conditions against R0_6: both post Sharpe conditions hold, and every
  pre condition and both post drawdown conditions fail. S4b.ADD mean 0.00051 a month over 99 months, HAC p 0.418,
  BY q 1.0 (family 481). Not fragile, not coverage-tilted, last-close outcome `not_join` (2 of 8). Outputs
  `reports/m5_step4b.md` and `reports/m5_step4b.json` (`0b53cea`).
- Code review round 1 at `27133b9`: `MATERIAL: 0` from both seats (GPT 1 advisory, Opus 4). Each seat reran `run`
  in full and matched `reports/m5_step4b.json` exactly apart from `run_utc` and `git`; Opus also rebuilt the
  as-filed rule from the amendment text and matched every status and value.
  - The report fix (`8ebd853`) adds a method, cost, and provenance section built from the JSON and module constants
    (GPT-S4BC-R1-A1), notes on the `unknown` exit-class days on row m_in - 1 (OPUS-S4BC-A1), the GP_AT_AF COGS
    restriction (A2), and the NCI-inclusive and `ProfitLoss` tagging causes (A3), and a step 4b VP-2 line (A4).
  - `reports/m5_step4b.md` was re-rendered from the committed JSON, whose SHA-256 is unchanged
    (`6d4e9762...fbfdd`); every table row is unchanged, and the segment and run order is now fixed. A test checks
    that the committed report equals `render_report` of the committed JSON.
  - Open in the backlog: a future amendment on the COGS chain and the NCI-inclusive concepts, and the side
    loader's temporary inventory write, which a write-blocking review harness must virtualize.

## 2026-09-30 - Milestone 5 step 4b SEC data build: CIK map and company facts (DIAGNOSTIC_ONLY)

- Authority: O-10 (SEC EDGAR download, User-Agent from `EFR_SEC_USER_AGENT`, never recorded; publication terms),
  and O-5 and O-9 as extended to step 4b (local `real_v2` reads, aggregates only). No signal, sleeve, return, or
  rule result was computed.
- Code: `src/data/sec_edgar.py` (the only SEC network path: `www.sec.gov` and `data.sec.gov` over HTTPS, at most
  4 requests a second, retry on 429 and 5xx, typed 404 absences, offline mode refusing on a hash mismatch),
  `research/m5_sec_identity.py` (fail-closed rule F, R3), and `research/m5_step4b_data.py` (driver). Tests
  `tests/test_sec_edgar.py` and `tests/test_m5_sec_identity.py` (29) use synthetic fixtures and a fake opener only.
  Commits `8682902`, `9a52090`, `ccca775`.
- Data access: the driver bound `real_v2` through `m5_step4.bind_step4` (amendment 4 pins) and built the pool
  from the interval results, the security master, and the inventory.
  - Binding also read the manifest, calendar, seal carry, and build manifest, and it hashed every inventoried
    panel file's bytes as an integrity check; no panel value was used (GPT-S4BD-A4).
  - An audit hook refused writes inside the snapshot and any open under `terminal/` or `quarantine/`.
- Run (`reports/m5_step4b_data_attempts.jsonl`, four attempts):
  - Attempt 1 refused before any SEC request: the security-master join check also saw repeated blank-ID rows of
    unresolved intervals. Fixed in `9a52090` with a synthetic fixture.
  - Attempt 2 completed in 17 minutes: 2,427 requests, no retries, 2.45 GB cached.
  - Attempt 3 regenerated the report from the cache (0 requests) after the renderer printed counts in place of
    two general phrases.
  - Attempt 4, offline, rebuilt the CIK map and the hash list from the cache and matched the manifest.
- Outcome: rule F maps 563 of 632 eligible IDs to one CIK. 7 ambiguous, 54 unmapped, and 8 multi-class IDs (4
  shared CIKs, overlapping windows) are typed missing. Company facts exist for all 563 mapped CIKs. The committed
  outputs are `reports/m5_step4b_sec_manifest.json` and `reports/m5_step4b_data.md` (`78659bd`); the CIK map and
  per-file hashes stay local beside the snapshot (R11).
- The scouting downloads, which had no retrieval records, were moved to the gitignored
  `data/public_cache/sec_scout_20260930/`. The build downloaded a fresh cache.
- `tests/test_project_structure.py` T-STRUCT-1 now lists `src/data/sec_edgar.py` as the third network-capable
  module and pins its imports to `urllib.request` and `urllib.error`. Commit `8682902` failed that test until then,
  because only the new tests were run before it. `docs/repo_map.md` was regenerated. The full suite passed (3,454).

## 2026-09-29 - Milestone 5 step 4 freeze, review, runner, and real_v2 run (DIAGNOSTIC_ONLY)

- Freeze: `docs/preregistrations/m5_trial_family_v1_amendment_4.json` was committed alone before any step 4 code or
  result.
  - Revision 1: `f2539c6` (SHA-256 `fe27d0be…`), records `ee65aae`.
  - Revision 2: `bddbf02` (SHA-256 `c2b1f8de…c617`) after review round 1, records `73ff73a`.
- Review: two seats from different model families, two rounds.
  - GPT (`gpt-6-astra`, high, Codex): round 1 MATERIAL 0 and ADVISORY 3; round 2 MATERIAL 0 and ADVISORY 3.
  - Opus (`claude-opus-5-5`, high): round 1 MATERIAL 2 and ADVISORY 7; round 2 MATERIAL 0 and ADVISORY 4.
  - Round 1 MATERIAL, both fixed in revision 2: the long-only Sharpe omitted the risk-free rate; rule R1 on the
    sleeves used active risk under step 2's name, and now uses each sleeve's own volatility.
  - The seven round 2 advisories are implementation edges; the implementation resolved each without loosening a
    rule (below). The reports are in the main checkout under `coord/reports/m5_step4/`, untracked.
- Runner: `research/m5_step4.py` (`ff02458`, report fix `d0f05db`), tests `tests/test_m5_step4.py` (37 tests) with
  the synthetic fixtures in `tests/m5_step4_support.py`.
  - Reuse: `research/m4_7_sp500_pit_rerun.py` gains `segment_support` (the per-segment support before labels) and
    `load_side_runs` (the per-side loader with caller-supplied events). `prepare_segment` and `load_segment_runs`
    call them, and their outputs are unchanged; the reused-module tests passed (315).
  - `bind_step4` keeps every pre-load check of `bind_snapshot_v3` against the amendment's eight pins and adds the
    declared `d0_pre`; nothing under the snapshot's `terminal/` directory is read.
- Run on `real_v2` under O-5 (`reports/m5_step4.md`, `.json`, `_attempts.jsonl`, committed `6478502`); each
  completed attempt took about 12 minutes.
  - Attempt 1 refused before any load: the snapshot directory argument was empty because the data-root variable
    was unset in the shell.
  - Attempt 2 completed, but its Markdown tables split at book labels containing a pipe.
  - Attempt 3 is the recorded rerun after the renderer fix. Its JSON equals attempt 2 apart from the run time and
    commit.
- Result, `DIAGNOSTIC_ONLY`:
  - Rule R1 meets 4 of 8 conditions against R0 on point-in-time books (6 of 8 on the public books over the same
    months), so R0 is the point-in-time baseline.
  - R2 meets 6 of 8 against rule R1 and 3 of 8 against R0, so the timing line closes.
  - Fragile: three R2 Sharpe margins change sign in the last-close rerun; no decision outcome changes.
  - S4.R1 has HAC p 0.193 and S4.R2 has HAC p 0.352, both with BY q 1.000 in the family of 480.
  - Unpriced member-day share: 27.83 percent pre and 15.72 percent post.
  - Residual held stops settled at -100 percent: 30 pre and 27 post.
- Edge readings (round 2 advisories):
  - An undated `entry_missing_field` interval is counted by interval, beside an upper-bound share that charges it
    the whole span.
  - A member-day is a row in the build's [m_in, m_out).
  - The additive switch cost is kept.
  - Step 4 computes no labels and no Family B, and a Family A failure refuses.
  - Rule-level affected events cover class-layer months; sleeve counts show the rest.
  - The amendment is the only specification.
- Needs follow-up:
  - the two-seat code review of the runner (real-data path);
  - the `docs/current_handoff.md` refresh before a PR.

## 2026-09-29 - Milestone 5 step 4 private-data authorization (O-5)

- The owner explicitly authorized Milestone 5 step 4 to read the local S&P 500 point-in-time snapshots `real_v1`
  and `real_v2` (asked and answered in the coordinator session, 2026-09-29).
- Scope: local reads for the step 4 bridge runs only, under the written terms in
  `docs/stage1_accepted_public_record_v1.json`.
  - The repository and reports carry aggregates and hashed manifests only.
  - No raw provider rows, provider-derived membership lists, security codes, or private paths (R11).
  - The M4.8 seal window stays unaccessed.
- The step 4 trial amendment must be committed before any step 4 result.

## 2026-09-28 - Milestone 5 step 3 runner and real-data run (DIAGNOSTIC_ONLY)

`research/m5_step3.py` (`343003d`, report fix `f522a23`) implements amendment 3 revision 2 and the step 3 reporting conventions on `jkp_factors_153`: state labels (`market_trend_labels`, `market_volatility_labels`, `credit_spread_labels`), class returns as R1 within each JKP cluster (`class_returns`), the label span (`label_span_start`), R2 (`r2_tilt`, `r2_weights`), R3 (`trailing_return`, `r3_weights`), R4 (`r4_design`, `r4_fit` with `sklearn` `Ridge`, `r4_weights`), the S3 tests with the 95% HAC interval (`rule_test`, `state_effect_statistic`, `s3_adjust`), the random-date null (`null_offsets`, `null_draw`), the episode rule, the closure rule, and the R2 timing claim; it reuses the step 2 loaders, `membership`, `rule_weights`, `portfolio`, `performance`, `period_bounds`, and `post_publication` unchanged, never calls `features/ml_combination.py`, refuses unless v1 and amendments 1 to 3 match HEAD and their pins, and adds `french_ff3_daily` and the pinned jkp-data `aux_functions.py` to `reports/m5_public_data_manifest.json`. `tests/test_m5_step3.py` has 47 synthetic-fixture tests covering the 17 amendment 3 required tests and the decision-log additions; the 33 step 2 tests pass unchanged. The real-data run takes about 6.5 seconds with 999 null draws; attempt `20260929T062523224474Z` (`232bd3b`) and attempt `20260929T062817683096Z` (`4711941`, rerun after a report-formatting fix, numbers unchanged) are both in `reports/m5_step3_attempts.jsonl`. Results at DIAGNOSTIC_ONLY: R2 meets all 8 closure conditions against R1, so the return-timing line stays open and R2 goes to step 4 labeled "no evidence of state timing"; the timing claim fails conditions 2 to 6 (S3.R2 mean -0.23 bp per month, 95% interval -0.76 to +0.29 bp, HAC p 0.379, BY q 1, random-date p 0.318; post-publication R2-sub loses on drawdown at 20 bp and on Sharpe and drawdown at 50 bp; market_trend has 9 down episodes in 2000-2025); S3.R3 and S3.R4 have BY q 1 and meet 4 and 1 of the 8 conditions; no state-effect cell survives.

Code review round 1 at `1775e42` ran GPT (`gpt-6-astra`, high, Codex in its own Herdr tab) and Opus
(`claude-opus-5-5`, high, Claude Code in its own Herdr tab). GPT reported `MATERIAL: 0 / ADVISORY: 1` and Opus
`MATERIAL: 0 / ADVISORY: 5`. Each seat rebuilt the headline numbers from the raw cache with its own code:
- GPT solved the 48 ridge fits by normal equations; the largest coefficient difference was 1.2e-18.
- Opus matched every value to 1e-14 and all 40 random-date p-values exactly.
The six advisories are in the roadmap backlog row "Milestone 5 step 3 runner advisories".

## 2026-09-28 - Milestone 5 step 3 freeze review, and the review-seat visibility incident

- Freeze: `docs/preregistrations/m5_trial_family_v1_amendment_3.json` was committed alone before any step 3 code
  or result. The first version was `cd1d578`; revision 2, `f9c1152` (SHA-256 `c59f69c8…`), follows review round 1.
  The records commits are `7654c32` and `df8265d`.
- Review: two seats from different model families, at most two rounds.
  - GPT (`gpt-6-astra`, high): round 1 found MATERIAL 1 and ADVISORY 3; round 2 found MATERIAL 0 and ADVISORY 2.
  - Opus (`claude-opus-5-5`): round 1 found MATERIAL 0 and ADVISORY 9; round 2 found MATERIAL 0 and ADVISORY 6.
  - The round 1 MATERIAL finding: R2's timing-claim gate did not require the post-publication comparison to hold.
    Revision 2 adds that condition and a predicate test.
  - The reports are in the main checkout under `coord/reports/m5_step3/`, untracked.
- Incident (owner correction, 2026-09-28): both seats ran inside a Claude Code workflow.
  - The GPT seat was an Opus workflow agent that ran `codex exec -m gpt-6-astra`. The review itself was GPT's: the
    Codex logs name the model, and GPT wrote its own report files.
  - The progress view still showed the seat as "Opus 5.5". The owner could not see or check which model reviewed,
    and the wrapper could have filtered GPT's output.
  - The owner accepted this round and set the rule: every formal review seat runs as its bound model and writes
    its own report. A GPT seat is Codex in its own labeled Herdr tab, never launched or relayed by a Claude agent.
    In a follow-up the owner let Claude work run through Claude Code's own agents and workflows, or in a Herdr tab
    when a long task should be watched. The coordinator monitors Claude work through Claude Code background
    tasks, because a Claude pane in Herdr can switch to showing the coordinator's session.
  - The rule is in `docs/codex_long_running_controller.md` (review bullets and process-failure table).

## 2026-09-28 - CI wall time: four disjoint test lanes and a once-per-session runner v3 fixture

- Scope: owner request to shorten PR CI. Branch `claude/ci-speed` from `main` at `edbd34c`. CI and test files
  only; no file under `src/` or `research/` changed, so no research output can change.
- Cause (CI run 36502489178): the core lane took 28m38s. `tests/test_m4_8_runner_v3.py` took 2,192 s because
  `--dist worksteal` spread it over both workers, so its clean-run fixture `e2e` (one `run_segments` call,
  about 550 s on CI) ran three times beside the poisoned run. The m4_7 rerun module (460 s) and the M4.8
  integration module (200 s) ran in the same lane.
- `8c2820a`: `.github/workflows/ci.yml` runs lanes `runner-v3`, `m4-pipelines`, `core`, and `diagnostics` in
  parallel, each with `-n 2 --dist loadgroup`. `xdist_group` marks keep the m4_7 rerun module, the integration
  module, and the ten `e2e`-only runner v3 tests (`v3_clean`) each on one worker; T-SEG-7 is `v3_poisoned`.
  `cpus.txt` records `nproc --all`; plain `nproc` printed 1 under `OMP_NUM_THREADS=1`. A new test in
  `tests/test_ci_workflow.py` checks that each `tests/test_*.py` file runs in exactly one lane. Three existing
  pins in that file (dist mode, lane list, `max-parallel`) now match the new configuration; the `8c2820a`
  message says no assertion changed, which is wrong for those three pins.
- `4873162`: `e2e` is computed once per xdist session (`_once_per_session`: an fcntl lock and a pickle in the
  session's shared temporary root; direct computation without xdist workers). T-SEG-7 requests `poisoned`
  first. No assertion changed. The helper detects an xdist worker by `config.workerinput`, which only workers
  carry, so a leaked `PYTEST_XDIST_WORKER` variable cannot share a pickle across sessions (review advisory).
  A leaf-by-leaf exact comparison of one clean run against its pickle round trip
  (frames with `check_exact`, index frequency, attrs, NaN positions) found no difference.
- Local timings, paired before and after runs under the same load:

| Selection | Before | After |
|---|---|---|
| runner-v3 lane, -n 2 | 346.8 s wall, 523 s CPU (worksteal, three runs) | 182.3 s, 355 s CPU (two runs) |
| m4-pipelines lane, -n 2 | 188.6 s, 312 s CPU (worksteal) | 144.2 s, 197 s CPU |
| diagnostics lane, -n 2 | 105.2 s (worksteal) | 104.9 s |
| new core lane selection, -n 2 | 62.4 s (worksteal) | 68.1 s |
| runner v3 module, serial | 353.8 s | 353.6 s |
| full suite, -n auto | 367.9 s | 357.6 s (201 s with `--dist loadgroup`) |

- CI projection from the CI-measured test durations: runner-v3 about 560 s, m4-pipelines about 460 s,
  diagnostics about 360 s, core about 200 s plus lint and build; about 11 minutes per PR with setup, against
  about 30. Needs follow-up: confirm on this branch's first CI run.
- Ablation, one removal at a time (five runs in parallel, so a run took about 190 s instead of 177 s):
  - Simplification attempts, all restored: without the runner v3 group marks, 370 s wall (one worker waited on
    the lock); without the shared fixture, 368 s and 560 s CPU; with T-SEG-7's original parameter order, 368 s;
    without the two module marks, 199.7 s and 361 s CPU.
  - Guards: removing the direct path without xdist fails the helper test (a later serial session would load an
    earlier pickle); dropping a core `--ignore`, or a file from a named lane, fails the partition test.
  - Not done: sharing the two identical short diagnostic runs (CPU only; that lane is off the critical path),
    and the provenance-snapshot and interval-overlap source speedups (about 7% and 5% of one run, on the
    real-data path, needing two formal reviewers).
- Limitations: fcntl is POSIX only. The two runner v3 groups reach different workers because `v3_poisoned` is
  the first single-test scope after `v3_clean`; if an edit breaks that order, the lane runs both runs on one
  worker, slower and still correct.
- QA: full suite 3,341 passed and 2 skipped (two new tests); `ruff check .` clean.

---

## 2026-09-28 - Milestone 5 steps 1-2 remediation: review round 1 findings (task m5-s12-fix, attempt 1)

- Scope: the two MATERIAL findings of review round 1 on `58f398c` (AUDIT seat A1-M5-01, AUDIT_2 seat A2-M1) and
  the cheap in-scope advisories. Branch `claude/m5-baseline`. Evidence ceiling `DIAGNOSTIC_ONLY`.
- Authorship record: commits `2679c28`, `5fd15ee`, `fd8789b`, and the rerun in `58f398c` were written by the
  coordinator session, not by a producer session. This remediation was written by a producer session.
- Commit order: `261d84f` adds amendment 2 alone (SHA-256 `59461b15...72f1`) before any result under it;
  `272109f` implements it; `c0ce46d` records the rerun; a records commit follows.
- A1-M5-01 (execution at the signal's own close): `membership()` in `research/m5_factor_baseline.py` now reads
  months t-37 to t-2 for return month t (`SIGNAL_LAG_MONTHS = 2`); the target executes at the month t-1 close and
  first earns month t. The month-t and month t-1 returns are never read for the target. The result JSON and report
  carry the event order (`TIMING`).
- A1-M5-02 and A2-A4 (month-t availability): the month-t return condition is removed from the set, so a missing
  held return refuses in `portfolio()` with a count and first month instead of reallocating.
- A1-M5-03 (bad data in a lookback): a `blank_field` or `provider_missing_code` cell in the 36-month window
  excludes the factor for that month and is counted (`excluded_bad_data_in_lookback`); an `absent` month counts
  only against the 24-return rule.
- A2-M1 (`years_since_publication`): new `years_since_publication()` uses the signal month's year and returns NaN
  until the difference is positive; `post_publication()` now takes its subset from that trait.
- A1-M5-04 and A2-A1: `docs/decision_log.md` records amendments 1 and 2. A2-A3: the experiment log cites the
  2000-2025 post-publication result as the hindsight check and labels 1974-1999 as a thin set. A2-A2 is carried to
  the step 3 v2 amendment (roadmap backlog), since it concerns the step 3 BY family.
- Tests (`tests/test_m5_factor_baseline.py`): perturbing any return in months t-1 and later, including finite to
  missing and missing to finite, leaves month t's set, sigma, and weights unchanged (R0 and R1); a month t-2 change
  moves R1 weights while a month t-1 change does not; a missing holding-month return keeps the set and refuses;
  the same gap typed `provider_missing_code` excludes while typed `absent` does not; moving a publication year
  between two years at or after year(t-2) leaves the trait for month t and earlier unchanged. Setting
  `SIGNAL_LAG_MONTHS` back to 1 fails 8 tests. `docs/repo_map.md` regenerated for the new amendment file.
- Rerun: attempt `20260929T003920038139Z` at `272109f`, clean tree. Decision R1, 8 of 8. jkp_factors_153 R1
  full-window Sharpe 1.056 (was 1.060) and maximum drawdown -7.27% (was -7.23%) at 20 bp, equal to the AUDIT
  seat's sensitivity; french_7 R1 drawdown -17.05% (was -16.58%). S2 BY q 0.324, 0.324, 0.836. 0 bad-data
  exclusions and 0 held missing returns in every universe.
- QA: full suite 3,338 passed and 2 skipped (platform longdouble); `ruff check .` clean; English-only guard passes.
- Ablation: the repair deleted the month-t availability condition, its count, and the inline publication frame in
  `post_publication()`. One further removal was tried in isolation, the `excluded_both_conditions` count; only its
  own assertion failed, but it is retained because without it the two exclusion counts do not reconcile with the
  set size when a factor-month fails both rules.

---

## 2026-09-28 - Milestone 5 step 2: public factor loaders and the R0 versus R1 baseline run

- Scope: step 2 of `docs/preregistrations/m5_trial_family_v1.json` (SHA-256 `a99a862c...417a`, committed alone
  in `bdad7fd` before any repository result; commit hashes in this entry are after the rebase onto `main` at PR
  #276). Branch `claude/m5-baseline`. Evidence ceiling `DIAGNOSTIC_ONLY`.
- Code (`46d4347`, `291d6c8`): `src/data/public_factors.py` downloads once into the gitignored
  `data/public_cache/` with a URL, UTC time, and SHA-256 sidecar, refuses a cached file whose bytes or URL
  disagree, parses the JKP long files and the Ken French monthly blocks with typed missing values (`absent`,
  `blank_field`, `provider_missing_code`), loads FRED CSVs for step 3, reads the JKP `factor_details.xlsx` with the
  standard library (openpyxl is not installed), and writes the manifest. `research/m5_factor_baseline.py`
  refuses a trial file that differs from HEAD or from its pinned SHA-256, forms R0 and R1 month by month from
  returns through t-1, charges 20 and 50 bp on weight turnover, and writes the report, the aggregate JSON, the
  manifest, and one start and one end record per attempt.
- Guard change: `NETWORK_ALLOWLIST` in `tests/test_project_structure.py` adds `src/data/public_factors.py`, and a new
  assertion pins its network imports to exactly `urllib.request` (R11 authorizes these public downloads).
  `scripts/repo_map.py` names the second network-capable module; `docs/repo_map.md` is regenerated.
- Tests: `tests/test_m5_factor_baseline.py` adds 31 synthetic tests (future perturbation for R0 and R1, a
  non-vacuity check, inverse-volatility weights on a known example, the 24-of-36 boundary, typed missing counts,
  refusals, switch-cost arithmetic with entry and exit, drawdown and worst 12 months on known paths, halves,
  volatility-forecast counts, S2 BY adjustment, the decision rule, the post-publication refusal, parsers, the
  cache, the manifest, and the trial-file refusal in a temporary git repository).
- Attempts (`reports/m5_factor_baseline_attempts.jsonl`): two, both completed. Attempt `20260928T233911Z` at
  `a27b6b4`; attempt `20260928T234058Z` at `2fd16a8` changed only report formatting (lookback typed-missing counts,
  the S2 difference in bp) and reproduced every number. No failed attempt.
- Independent cross-check: a separate rolling-window script on the cached files reproduced the jkp_factors_153
  half-period Sharpe and maximum drawdown for R0 and R1 at both cost levels, the french_7 full-window values, and
  the jkp_factors_153 volatility-forecast Spearman (0.6073, 97,373 pairs) to six decimals.
- Result: decision outcome `R1` (8 of 8 conditions on jkp_factors_153). R1 Sharpe 1.659 vs 1.224 (1972-1999) and
  0.735 vs 0.610 (2000-2025) at 20 bp; maximum drawdown -3.67% vs -8.57% and -7.23% vs -9.27%. S2 BY q-values
  0.294 (jkp_factors_153), 0.294 (jkp_themes_13), 0.720 (french_7); every S2 mean difference is negative (R1 earns
  a lower mean with lower volatility). french_7 favors R0 in 1972-1999 (Sharpe 1.343 vs 1.467), descriptive only.
- Trial-file gap and coordinator default: the declared post-publication split refused, because no factor has a
  publication year before 1974 (earliest 1973), so 1972-01 to 1973-12 had an empty subset. Amendment 1
  (`f77b4ed`, committed alone before any post-publication metric) starts the split at its first non-empty month
  (1974-01); `2679c28` implements it and still refuses a later empty month. The v1 file is unchanged.
- Run-record fix (`fd8789b`): the runner read the tree state after appending to the tracked attempt log, so a run
  on a clean tree recorded tracked changes. It now uses the state taken before the append. One attempt's outputs
  were discarded for this fix and its records re-added by hand; one invocation failed at import before reading
  data. The committed outputs come from attempt 4 at `fd8789b`, with R0, R1, S2, and the decision unchanged.
- Catalog test fix (`5fd15ee`): `tests/test_factor_catalog.py` wrote its CJK pattern with literal Chinese
  characters, which the English-only guard rejects; the pattern now uses escape sequences.
- Not retrieved in step 2: `french_ff3_daily` and `jkp_accounting_characteristics_list` (step 3 consumers).
- Needs follow-up: the two cross-family review seats for the step 2 real-data code and the trial-family freeze
  have not run; the step 2 results were produced before those reviews.

## 2026-09-28 - Milestone 5 step 1: factor catalog seeded with 1,160 rows

- `research/factor_catalog.csv` has 1,160 rows with columns id, source, formula_or_ref, inputs, horizon, status.
  Rows by source: Open Source Asset Pricing 326 (212 predictors and 114 placebos; the 5 `Drop` rows are left out),
  Hou-Xue-Zhang 206 (201 testing-portfolio anomalies and 5 q5 factors), Guotai Junan 191, Qlib Alpha158 158,
  JKP 153, WorldQuant 101 101, Ken French 8, AQR 7, Repository Family A 6, Stambaugh 4.
- Rows by inputs: ohlcv 450, accounting 335, return_series 176, price 101, analyst 28, trading 23, other 22,
  options 9, holdings_13f 8, event 8. By horizon: monthly 522, daily 450, annual 179, quarterly 9. By status:
  cataloged 1,102, implemented 58 (the 52 `def alpha_` functions in `src/features/alphas.py` and the 6 Family A
  factors in `research/m4_7_family_a.py`, added as `repo.*` rows that name their nearest OSAP and JKP rows).
- Sources, retrieved 2026-09-28 UTC, with the SHA-256 of each file read:
  - OSAP `SignalDoc.csv`, `OpenSourceAP/CrossSection` master at `8db89244`:
    `f6c055120bad7afe97c16e23e0f49bce0982269026605a955e8064bd661cf415`.
  - JKP `GlobalFactors/Cluster Labels.csv`, `bkelly-lab/ReplicationCrisis` master at `67174c7f`:
    `22c7fdd214218d1210ab9922efed59bf607538098cc06b6f2c5f326d2e6cf64b`; citations come from the same
    repository's `Factor Details.xlsx`.
  - global-q.org `testingportfolios.html` (release 2026-07-30):
    `227ef76d074085ad69b035dd5c6eecd24e1bf2395fb59bca3e06de1c6cd6ad13`; q5 names from `factors.html`.
  - Qlib `qlib/contrib/data/loader.py`, `microsoft/qlib` main at `be725493`:
    `814b7f7ab3d418ae3c87ce352220080b239eba2670eac9e38376b794be4075cb`, read as text; the 158 names follow the
    `Alpha158DL` default handler config.
  - Ken French Data Library, AQR Data Sets, and Robert Stambaugh's data page supply series titles. WorldQuant 101
    and Guotai Junan 191 rows carry IDs and references only. Every source was reachable; no raw data rows are
    committed.
- Mapping rules: OSAP inputs follow `Cat.Data`; OSAP horizon follows `Portfolio Period` (1 monthly, 3 and 6
  quarterly, 12 and 36 annual; the 6, 36, and unstated periods are named in the row). JKP, French, AQR, q5, and
  Stambaugh traded series use `return_series`, and each JKP row records its theme and a name-based underlying-data
  tag. HXZ horizon is monthly for a holding-period suffix or a monthly-by-construction anomaly (srev,
  seasonality) and annual otherwise.
- Attribution: JKP data, Jensen, Kelly, and Pedersen, jkpfactors.com (CC BY-NC 4.0); Ken French data, Copyright
  Eugene F. Fama and Kenneth R. French; Qlib Alpha158 expressions, Microsoft Corporation (MIT).
- `tests/test_factor_catalog.py` checks the column list, row-count band, unique ASCII ids, allowed values, the
  exact WorldQuant and Family A implemented sets, and the absence of Chinese characters. `.gitignore` gains
  `data/public_cache/` for raw public downloads; `docs/repo_map.md` is regenerated for the new file counts.
- Limitations: WorldQuant rows do not flag industry-neutralized or market-cap inputs; the `aqr.UMD` reference names
  the series without a paper; catalog status says nothing about data availability or screening results.

## 2026-09-28 - Owner-identified process failure: PR text full of process jargon; controller review rules updated

- Incident (owner, 2026-09-28): the PR #263 body carried a "Lane" section and an "Out of scope" section and cited a
  coordination-standard version (V8.5) that the standard has since replaced. The owner asked for PR text that is
  short, plain, and readable by an ordinary engineer.
- Fix: the controller GitHub Review Lifecycle states the rule (what changed, why, how it was tested; no lane
  labels, standard version numbers, or out-of-scope remarks), and the PR #263 body was rewritten to match.
- Same change: the controller review rules now follow the live standard. The two-review P1/P2 stop, the
  review-loop analysis role, and the fixer route are removed; findings are `MATERIAL` or `ADVISORY`; review
  rounds follow the owner's limit of two per card; merge needs `MATERIAL: 0` or an explicit disposition;
  "Herdr+Pi" becomes "Herdr" in the controller and in the `scripts/repo_map.py` description of `AGENTS.md`.
- Tests: two existing controller pins now check the new merge wording; the new
  `test_controller_review_rules_follow_materiality_and_owner_round_limit` checks the current rules, the PR
  writing rule, and the absence of the retired ones.
- Publishing slip (coordinator, 2026-09-29 UTC): renaming the PR #263 head branch through the GitHub API to drop
  "v85" from its name closed the PR, because GitHub deletes the old head ref. The branch was restored under its
  original name and the PR reopened 14 seconds later at the same head. Lesson: never rename a PR's head branch.

---

## 2026-09-28 - Owner-identified process failure: Chinese text in a PR body; English-only rule and guard test

- Incident (owner, 2026-09-28): the PR #276 body carried a Chinese summary section, and the draft `AGENTS.md`
  Writing section allowed owner-facing summaries in the owner's language. The owner ruled that everything written
  to the repository, to GitHub, and to any report is English only, with Chinese characters prohibited.
- Fix: the PR #276 body was rewritten in English; `AGENTS.md` Writing Style And Syntax states the rule; the
  controller Process Failures table gains the row; `test_tracked_text_is_english_only` fails on any Chinese
  character in a tracked text file, with `test_cjk_guard_detects_chinese_and_ignores_english` covering the guard.
- Repository scan before the fix: 5 lines in 3 tracked files. Two historical owner quotes in `docs/decision_log.md`
  and two in `docs/engineering_log.md` now carry English translations; one report title in
  `coord/reports/north_star_speed_audit_opus.md` is translated. Commit messages on the branch held no Chinese.
- Follow-up incident (owner, 2026-09-28): asked to drop AI attribution, the coordinator over-read the scope and
  began rewriting all AI wording in 411 old PR texts; 27 PR titles and bodies were changed before the owner narrowed
  the rule to attribution lines only. The process was stopped, the 27 PRs were restored from the backup, and only the
  "Generated with" line was removed from 9 PR bodies. A live comparison against the backup shows every PR equal to
  its original minus that line and all 834 comments and reviews unchanged. The PR #276 branch commits dropped their
  AI co-author trailers; merged history on `main` is unchanged.

## 2026-09-28 - Owner-identified process failure: rigor ceremony over results; North Star v2 and process constraints

- Incident (owner, 2026-09-28): progress too slow; rules and data perfectionism block work; the North Star did not
  state the owner's intent (collect many factors; learn which factor works in which conditions).
- Measured causes (`coord/reports/north_star_speed_audit_opus.md` §4): Track A used 117 of 131 calendar days and
  203 PRs with zero real-data results; 39 of 72 post-pivot PRs built synthetic-only capability; the M4.7 plan took
  10 dual-seat rounds and reached 4,018 lines; M4.8 produced about 134,000 words of plan and review prose against
  about 4,000 runtime lines; Stage C attempts c2–c4 reproduced the c1 gate result; the 0.02 MDE kill criterion
  cannot pass on S&P 500 monthly data (286 to 2,508 IC months needed), so every null routed to `extend_first`.
- Counter-evidence kept: the light-review sprint #224–#255 passed 16 MATERIAL defects later caught by post-merge
  audits, so cross-family dual review stays for real-data inference code.
- Rule updates in their owning documents: `docs/north_star.md` (v2), `AGENTS.md` (R1, R4, R6, R7, R8, R9, R10,
  R11, R12; Owner Process Constraints; Writing; milestone admission; milestone ablation),
  `docs/current_roadmap.md` (six milestones, M4.8 paused, Milestone 5 active, backlog rows),
  `docs/codex_long_running_controller.md` (startup reading, seat pointer, stop conditions, new Process Failures
  row), `PROJECT_SPEC.md` (objective, factor intake), `README.md`, `scripts/repo_map.py` and `docs/repo_map.md`.
- Test change: `test_north_star_states_edge_objective_and_kill_criteria` is replaced by its v2 counterpart
  `test_north_star_states_core_question_objective_and_decision_rule`, because the owner replaced those sections.
- PR #275 merged as `9dee2df` under the owner's explicit instruction; M4.8 paused after Stage D.
- Vision assessment (`coord/reports/north_star_vision_assessment_opus.md`): four explorers and a judge on the owner's
  revised idea. Public JKP probe (diagnostic, long-short, before costs): factor risk is predictable and stable
  (risk-rank persistence +0.75 / +0.73 across halves); conditional returns are not (none of 612 factor-by-state
  tests survives correction; walk-forward state models lose to equal weight after 2000); inverse-volatility
  weighting across 153 factors gave Sharpe 0.94 vs 0.72 with worst loss −7.8% vs −14.0%. The owner chose the
  factor-class allocator North Star.
- Defect found for Milestone 5: `src/features/ml_combination.py:136` z-scores features across the cross-section by
  default, so a market-state value shared by every factor becomes NaN, and the row filter at `:179` drops those rows
  without a typed count (R6). The pooled class model must fix or bypass it.

## 2026-09-28 - M4.8 Stage D: private snapshot real_v2, seal carry, rule v2 partition, universe build, terminal template

- Source: card `coord/v8_review_20260923/card_m4_8d_real_v2.md` (task `v8-stage-m48-d`, route `GENERAL_EXEC`, lane
  CRITICAL, structural). Plan Revision 4 (`816a3bea…bd74c`) section 7.3 Stage D, sections 2.2 and 2.7. Base
  `1c56939` (PR #274). Report: `coord/reports/m4_8d_real_v2_impl.md`.
- Build (offline, no network request): the private real_v1 transport adapter, copied with the snapshot id changed,
  serves the same local EODHD acquisitions. `components` 818 entries (components clock 2026-08-07); symbols 18,184
  listed and 32,555 delisted; calendar 8,438 rows; `splits`, `eod`, and `dividends` each 815 `retrieved` and 4
  `unavailable:missing_symbol`; `verify` reports `retrieval_complete = true`, no hash mismatch, no stale split
  evidence, and no token leak. The manifest declares `sealed_window_only_partition_v2`,
  `side_partitioned_discovery_v1`, and `pre_seal_volume_share_basis_v1`; its 10,615 authorized files match their
  recorded SHA-256. Every retrieved code's pre-side volume carries the SL-8 status `pre_seal_volume_share_basis_v1`
  (815 of 815; no `volume_basis_unverified:*`). Quarantines: 39 `discovery_pre` and 2 `discovery_post` EOD
  partitions (`unverified_split`, the carried scale check); no split or dividend partition.
- Seal carry (R1, T-SEAL3 on real data): `holdout_seal_v2.json` written by `data.holdout_partition.write_seal_carry`,
  which verified the docs seal v1 (`b7f9380f…f506`), confirmation v2 (`8e9e7b02…88ae`), and real_v1's prospective
  seal file (`93ce6e5a…9882`) before writing; `private_prospective_verified = true`; window
  `[2019-07-31, 2020-07-31)`; record SHA-256 `40471065…b741`.
- Membership: the four Stage C curated files, copied byte-identical (supplement `37a86476…27e5`, changes
  `3fe432cf…799a`, counts `bc78c556…b280`, discrepancies `5fa147b5…755d`). The membership census on real_v2
  reproduces the committed census byte for byte (`c40ad8aa…3f6e`), so G1 holds on real_v2.
- Identity (R3, A2-C-ADV-2): the Stage C share-exchange predecessor keeps its as-traded code under M-5a(c), but the
  successor's snapshot code files the predecessor's bars before 2017-04-03 with continuous bar dates, so no E1 or
  SL-5 rule separates them. New rule `curated_identity_boundary_v1`: a private `membership/identity_boundaries.csv`
  names a code and the first bar date of the later security; the universe build starts a new permanent ID there,
  refuses one interval across it (`identity_boundary_spanned`), and types a member piece that ends at it as a
  disappearance, which then needs terminal evidence (R4). An invalid row (date, source rule, a boundary outside
  the code's bars, a duplicate, or a code outside the request list) refuses the build (`identity_boundary_invalid`).
  The file's SHA-256 enters `discovery_inputs_sha256`, which the registration v3 runner recomputes. On real_v2 one
  boundary (2017-04-03, S&P DJI release of 2017-03-28) gives two permanent IDs: the predecessor piece ends
  2017-03-31 and holds no interval; the successor ID starts 2017-04-03 and holds the member interval.
- Universe build (`--d0-pre 2014-04-30`): segments pre `[2014-04-30, 2019-06-28]` with 62 IC months and post
  `[2021-08-31, 2026-08-07]` with 60. 848 intervals: 755 resolved, 23 identity refusals (18 E3, 4 E5, 1 reuse
  gap), 69 without a containing episode or bars, 1 `entry_missing_field`. 926 permanent IDs; 1,223 panels (595 pre
  side, 628 post side). Pre segment: 601 resolved member IDs, 468 with a pre-side panel. Post segment: 586 and 510.
  Episode panel refusals: 169 IDs (148 on the pre side, 83 on the post side, 62 on both). Segment anchor
  checks 675; pre-side split rows after an anchor 1; `seal_gap_identity_split` 158 (7 codes whose bar dates skip
  seal rows: 156 gaps of 1 to 14 rows and 2 over 20); `curated_identity_split` 1.
- Access (R1): the build manifest records 0 holdout-partition opens. A Python `open` audit hook over the build and
  the template recorded every path opened under real_v2: 0 opens of `raw/`, `quarantine/`, or any holdout
  partition; discovery opens only by side.
- Terminal template: 88 candidates: 68 in scope (`unresolved`), 5 `deferred_holdout`, 15
  `outside_discovery_holding_windows`.
- real_v1: all 8,830 files byte-identical before and after (SHA-256 file inventory).
- Code and tests: `research/m4_8_membership.py` (`read_identity_boundaries`, `identity_boundary_rows`);
  `research/m4_7_universe_build.py` (`identity_boundary_split`, `Episode.identity_segment`, the interval rule, the
  digest term, and the manifest counter and rule label); `tests/test_m4_8_universe_segments.py` T-ID-BND-1..3
  (9 cases).
- Ablation: one simplification kept (count applied boundaries, which drops the per-episode count and the tuple
  return); two simplifications rejected (joining pieces across a boundary as SL-5 siblings drops the R4 terminal
  obligation; deduplicating repeated rows drops a fail-closed refusal); five guards retained (code in the request
  list, boundary inside the bars, digest term, source rule, the split itself), each failing at least one test.
- Needs follow-up: 111 of 448 pre-segment members at `D0_pre` have no pre-side panel (EOD quarantine or in-span
  refusal); Stage F measures the coverage effect. E3 still evaluates E1 episodes, so a name change at a curated
  boundary on one code refuses that code (conservative). Stage E curates the 68 in-scope candidates.

## 2026-09-27 - M4.8 Stage C attempt c4 (EXPERT): plan Revision 4, rule M-9 vendor-endpoint reconciliation, gate G1 re-recorded (PR #274)

- Source: Round 3 review of `054ceaa`. Seat 1 (`MATERIAL: 1, ADVISORY: 4`; A2R2-M01 open) and Seat 2
  (`MATERIAL: 0, ADVISORY: 6`). Route `EXPERT` under Coordination Standard V8.9 §3.3 (review iteration limit);
  card `v8-expert-m48c-c4`. Report: `coord/reports/m4_8c_membership_impl.md` section 11.
- Plan Revision 4 (history §16, SHA-256 `816a3bea…bd74c`), authored on a route with `may_author_plan`: adopts A1
  (rule M-5a and the change-row source rule) word for word, rewords the `code` column as "the code rule M-5a
  assigns" (A2R3-ADV-1, A2R3-ADV-3(e)), and adds rule M-9. Under M-9 the change log holds the changes an
  independent public record establishes; the census classifies every in-span endpoint of a retained dated vendor
  entry as `change_matched`, `discrepancy` (an M-2 line), or `vendor_only`; vendor-only endpoints stay outside
  R3-2a and M-8, and R3-10 counts their entries (A2R3-ADV-2).
- A2R2-M01 (R2, R6, R9, R10): the seven events now have one disposition each. The 2019 spin-off addition has a
  source: the parent issuer's 2019-02-11 announcement states the 2019-03-01 distribution date with due-bill trading
  through its close, so with the S&P DJI release and the 2015-09-14 zero-price policy the addition is effective
  2019-03-04, 0 rows from the vendor date. The other six events (three entries: a 2016 distribution placeholder, a
  2017 spin-off placeholder, and a 2017 share-class stock-dividend placeholder) have no located source for their
  S&P 500 dates: S&P DJI press-site keyword searches found no release, and the located company documents state the
  corporate event without the ex-date or the index treatment. The census counts them as vendor-only (6 endpoints,
  3 entries). None is in the eligibility mask at a scheduled reset or its signal row.
- Code: `research/m4_8_membership.py` `vendor_endpoints` (M-9); `research/m4_7_coverage_census.py` public
  `vendor_endpoints` block (schema `m4_8_membership_census_v2`), the private per-endpoint detail, and the R3-10
  numerator term. Tests: `test_t_mem_11_every_vendor_endpoint_in_the_span_is_classified_once`,
  `test_t_mem_11_a_vendor_only_entry_is_counted_and_leaves_the_change_fraction_unchanged`,
  `test_t_cen3_r3_10_counts_vendor_only_entries_active_in_the_pre_segment`.
- Reconciliation on real_v1: 402 changes = 397 matched + 5 unresolved. The 397 matches name 396 endpoints (368
  vendor, 28 absent-member); one vendor start carries two list events, a line and the renamed line it continues.
  The 383 in-span vendor endpoints = 368 change-matched + 9 discrepancy + 6 vendor-only.
- Census: `coverage_start_pre` = `D0_pre` = 2014-04-30; `r_pre_last` 2019-05-31; `pre_ic_months` 62; R3-2a
  4 / 303 = 0.0132; R3-2c 5,738 / 650,629 = 0.0088; seven floor anchors (n_cur 495–504). **Gate G1: passed.** The
  Stage F R3-10 input is (10 + 3) / 638 = 0.0204 (cap 0.05). Public census JSON SHA-256
  `c40ad8aa6dad01fe026c8e491cfb93cfffad775eeacb2ff770b4829d544f3e6e`.
- Sensitivities (private, diagnostics; c4 inputs unless stated):
  - Vendor-only endpoints typed as sourceless change rows: R3-2a 10 / 309 at 2014-04-30; start 2018-11-30, 7
    months, blocked. Seat 1's Round 3 variant on the c3 inputs reproduces: 11 / 309; 2019-03-31, 3 months, blocked.
  - Renamed issuers as traded (no M-5a(a)): R3-2c 0.0104, blocked.
  - Bare codes in place of `_old`: start 2015-09-30, 45 months, passes.
  - Placeholders removed: same start, R3-2a 0.0153, passes; vendor-only endpoints rise from 6 to 48.
  - Modelled anchors: 2016-10-31, 32 months, blocked (the M-2 owner item).
- AUDIT1-M48C-R3-A01 and A2R3-ADV-3(a)–(d): the c3 counts were 4 / 302 and 21 entries for 41 events (20 with
  both dates, one deletion-only); the c3 entry below carries the correction. The c4 span holds 303 changes because
  the 2019 addition joined it.
- Ablation (plan history §16.3): two simplification attempts (drop the gate-span count; keep schema label v1) and
  three guard checks (the discrepancy class, the fill mapping, the R3-10 term); no removal.
- Validation: `ruff check . --exclude .venv` clean; full `pytest` 3288 passed, 2 skipped (pre-existing `longdouble` skips; three new cases).

## 2026-09-27 - M4.8 Stage C attempt c3: plan amendment A1, primary-sourced placeholders, gate G1 re-recorded (PR #274; superseded by c4)

- Source: Round 2 review of `548175b`. Seat 1 (`MATERIAL: 0, ADVISORY: 4`) and Seat 2 (`MATERIAL: 1, ADVISORY: 5`);
  card `m4_8c-membership-c3`. Report: `coord/reports/m4_8c_membership_impl.md` section 10.
- A2R2-M01 (R2, R10): c2 typed the 2015 spin-off placeholder events `change_invalid:corroboration_missing`. An S&P
  DJI release of 2015-11-02 states the one-day S&P 500 membership: added after the close of 2015-11-09 and dropped
  after the close of 2015-11-10. The rows now cite it (effective 2015-11-10 and 2015-11-11, both at 0 rows from the
  vendor interval). The c2 search used the wrong wording; the release was one query away.
- Route 2 of A2R2-M01: the other 24 short vendor entries were searched release by release. S&P DJI releases for 20
  state the spin completion and target-index timing; with the S&P DJI zero-price spin-off policy of 2015-09-14 as
  corroboration they give 41 add or delete events, all equal to the vendor dates (the builder asserts equality).
  (Corrected in c4: 21 entries give the 41 events, 20 with both dates and one deletion-only.)
  Two releases name a company other than the vendor's label. Seven events stay unreconstructed and counted (three
  entries without a located release, one addition whose date the release omits).
- Plan amendment A1 (history §15, SHA-256 `3a870bed…98f2707`): rule M-5a adds the code rule, and section 2.3 now
  states the change-row source rule (A2R2-ADV-3, A2R2-ADV-1 plan text). The three renamed issuers use the later
  snapshot code under M-5a(a); the share-exchange predecessor stays as traded and unpriced (M-5a(c)); the six `_old`
  codes follow M-5a(b). No research code changed.
- A2R2-ADV-1: `test_t_mem_9_a_change_row_without_a_valid_source_stays_unresolved_despite_an_exact_match` covers
  `change_invalid:corroboration_missing` and `change_invalid:source_missing` (blank locator, unknown kind) against an
  exact vendor match with a claimed `match_ref`, and their unresolved-fraction contribution.
- AUDIT1-M48C-R2-A01: the builder now writes `match = unresolved` and an empty `match_ref` for a source-invalid row;
  raw CSV and evaluated match counts agree (368 / 28 / 5). R2-A02: 38 fills and 15 absent members start 1996-01-02.
- A2-C-ADV-5: open. The controller states that a new process-failure entry needs owner confirmation, so the
  controller is unchanged; the incident stays recorded in the c2 entry.
- Census: `coverage_start_pre` = `D0_pre` = 2014-04-30; `r_pre_last` 2019-05-31; `pre_ic_months` 62; R3-2a
  4 / 302 = 0.0132; R3-2c 5,738 / 650,629 = 0.0088; seven floor anchors (n_cur 495–504). **Gate G1: passed.** 401
  changes (368 vendor, 28 supplement, 5 unresolved); 30 absent members (9 priced, 21 unpriced). Public census JSON
  SHA-256 `8b85763f36739f44f5469e0f0c2346d9eb91e6056902afdec971538381ed0f36`.
- Sensitivities (private, diagnostics):
  - Renamed issuers as traded (no M-5a(a)): R3-2c 0.0104, blocked.
  - Bare codes in place of `_old`: 3 `identity_refused`, start 2015-09-30, 45 months, passes.
  - Placeholders removed: same start, R3-2a 0.0153, passes.
  - Modelled anchors: 2016-10-31, 32 months, blocked (the M-2 owner item).
- Validation: `ruff check . --exclude .venv` clean; full `pytest` 3285 passed, 2 skipped (pre-existing `longdouble` skips; the new T-MEM-9 case adds one).

## 2026-09-27 - M4.8 Stage C attempt c2: plan-literal codes, every list change, gate G1 re-recorded (PR #274; superseded by c3)

- Source: Round 1 CRITICAL review of `c150136`. Seat 1 (`MATERIAL: 1, ADVISORY: 2`) and Seat 2
  (`MATERIAL: 0, ADVISORY: 6`); card `m4_8c-membership-c2`. Report: `coord/reports/m4_8c_membership_impl.md`
  section 9. No repository code changed; the private builder and curated files were regenerated.
- AUDIT1-M48C-M01 / A2-C-ADV-1 (R2, R10): the c1 pass used convention C-1, which the plan does not state. c2 keys
  every absent member by the ticker as traded in its interval (plan 2.3). `<ticker>_old` marks the six tickers whose
  snapshot code belongs to another permanent security, so those rows stay unpriced (R3 fail closed). The four renamed
  rows now carry their as-traded codes and are unpriced (6 priced, 24 unpriced absent members).
- AUDIT1-M48C-A02 (R2): the two single-source transient events (a 2015 spin-off placeholder) are in the change log,
  typed `change_invalid:corroboration_missing`. No second source was found in the downloaded S&P DJI documents,
  the October–December 2015 Wayback captures, or a web search (refuted in Round 2: an S&P DJI release of 2015-11-02
  states the membership; see the c3 entry). The other 24 vendor entries of at most 12 trading
  days (35 member-days) have no public-list event; they stay vendor entries, counted and unreconstructed.
- A2-C-ADV-2 (R3): the successor-code row now carries its as-traded code and is unpriced, so no curated row keys two
  permanent securities to one code. Stage D still needs an identity split at the 2017-04-03 share exchange for the
  vendor line that holds the predecessor's bars.
- A2-C-ADV-4: notes on 1996-01-02 starts now read "the latest possible addition date" (38 fills and 15 absent
  members; this entry first said 40 fills, corrected in c3).
- AUDIT1-M48C-A01: privacy attestations cover this candidate's diff and artifacts. The tracked tree holds 53
  inherited private-path occurrences in 17 files at both `f416af8` and the candidate; redacting them needs separate
  authorization.
- A2-C-ADV-5: the address the first Wikipedia request sent was the owner's account email. The session instruction
  restricts that address to identification, so sending it was a process failure; later requests used a generic user
  agent, and no tool stores a user agent. Owner confirmation requested.
- A2-C-ADV-6: the implementation report names no constituent.
- Census (plan-literal gate of record): `coverage_start_pre` = `D0_pre` = 2015-07-31; `r_pre_last` 2019-05-31;
  `pre_ic_months` 47; R3-2a 4 / 204 = 0.0196; R3-2c 3,882 / 493,963 = 0.0079; six required anchors on the floor
  (n_cur 496–504); band 496–506 with no exception. **Gate G1: passed.** 360 changes (325 vendor, 28 supplement,
  7 unresolved); 19 exclusions (11 ticker changes, 4 S&P DJI continuations, 4 source artifacts). Public census
  JSON SHA-256 `752f7053138a0ac961551232613ebb9feb97ab001847c485023a6c5021c28052`.
- Sensitivities (private, diagnostics):
  - C-1 codes: same start, R3-2c 0.0064, passes.
  - Bare codes in place of `_old`: 3 `identity_refused`, start 2016-01-31, 41 months, passes.
  - Transient events excluded (c1 treatment): start 2014-04-30, R3-2c 0.0104, blocked.
  - Modelled anchors: start 2016-10-31, 32 months, blocked (the M-2 owner item).
- Validation: `ruff check . --exclude .venv` clean; full `pytest` 3284 passed, 2 skipped (pre-existing `longdouble` skips).

## 2026-09-27 - M4.8 Stage C attempt c1: point-in-time membership curation on real_v1 and gate G1 (superseded by c2)

- Source: plan Revision 3 (`bd1bf587…bf3e`) sections 2.3, 2.4, 5.1, 7.3; card `m4_8c-membership-a1`; O48-1(a).
  Report: `coord/reports/m4_8c_membership_impl.md`. Base `f416af8` (PR #273). No repository code changed.
- Sources (retrieved 2026-09-27, stored privately with SHA-256 indexes): the Wikipedia changes table (revision
  1376064088) and constituents list (revision 1376729338); the fja05680/sp500 daily component file (commit
  `a2430f2`); 122 of 153 cited S&P DJI and news documents (27 returned 403, 4 returned 404); 100 archived S&P 500
  monthly factsheets. Every effective date comes from its S&P DJI announcement when one parse agrees with the lists
  within 7 rows (18 disagreements reviewed against the text, one parser error overridden). Wikipedia records
  announcement dates on some rows (checked for two 2012 rows).
- Curated files (private): 182 supplement rows (142 `start_date_fill` valid, 30 `absent_member_add` valid with 10
  priced and 20 unpriced and 0 `identity_refused`, 10 `date_correction` typed `correction_not_primary`); 358 changes
  (265 `sp_dji_announcement`, 93 `public_changes_list`; 325 vendor matches, 28 supplement matches, 5 unresolved); 21
  list events excluded with typed reasons (11 ticker changes, 4 S&P DJI continuations, 4 source artifacts, 2 spin-off
  placeholders); 17 factsheet line counts. Zero fatal schema or rule errors.
- Census (`membership-census --snapshot-id real_v1 --curated-dir <private>`): `n_cur` rises from 321 to 492 at
  2011-08-31 and from 467 to 504 at 2019-06-30. `coverage_start_pre` = `D0_pre` = 2014-04-30; `r_pre_last`
  2019-05-31; `pre_ic_months` 62; R3-2a 0.01544; R3-2c 5,336 / 650,629 = 0.00820; required anchors 7 of 7 on the
  floor; late undated entries 10 in the seal window and 10 in the warm-up. **Gate G1: passed.** Public output
  `reports/m4_8_membership_census.json` SHA-256 `1ef23a17a549263f3780a92911e9189d8c1a039ad4b2526fa41e79760d766cce`.
- Check: at all 17 published month-ends, published count = `n_cur` + active M-2 discrepancy lines (Δ −7 to −2).
- Decisive sensitivities (diagnostics): the literal as-traded code reading gives R3-2c 0.01044 (G1 blocked);
  modelled anchors equal to `n_cur` plus discrepancy lines give a 2016-10-31 start with 32 IC months (G1 blocked).
  Both are owner items in `docs/decision_log.md`.
- Ablation: simplification attempt (list dates in place of announcement dates) changes 31 dates and no census
  output; the announcement dates stay as the correct `known_at` dates. Guard check: bare codes in place of the six
  `_old` codes refuse 3 real members and price one member with another company's bars; the guard stays.
- Findings outside scope: one line absent from the vendor table spans 2015-07-02 to 2024-07-08, so the registration
  v2 post-holdout universe omitted it; one vendor entry acquired in 2020 has no end date. Plan gap: M-5 and M-7 see
  code reuse only on overlapping dates.
- Validation: `ruff check . --exclude .venv` clean; full `pytest` 3284 passed, 2 skipped (pre-existing `longdouble` skips).
- Process note: the first Wikipedia request sent a contact address in its user agent; later requests used a
  generic user agent.

## 2026-09-27 - M4.8 Stage B attempt b3: panel-root split discovery closed (PR #273)

- Source: Seat 1 AUDIT round 2 (`MATERIAL: 1, ADVISORY: 1`) and Seat 2 AUDIT_2 round 2 (`MATERIAL: 1, ADVISORY: 1`)
  on `ffc4c06`; card `v8-exec-m48b-b3`. Both seats confirmed M48B-A1-M01, M48B-A1-M02, and M48B-A1-A01 resolved.
- M48B-A1-M03 / A2-B2-M01 (R7, R9, R10): b2 moved the v3 loader call to `load_eod_cohort_panels(root / "panel", ...)`.
  That loader passes its own directory to `load_symbol_splits`, which searches a request ledger,
  `normalized/splits/`, `splits/`, and `<symbol>_splits.parquet` under it and overrides the panel `split_factor`.
  The C64 guard still checked `panel/<side>` only, so an unregistered split table at the panel root changed both
  segments' split basis (both seats measured 16 changed trial records and about 12 percent book equity) while the
  registration verified. `_refuse_split_sources` now calls `load_symbol_splits` on `panel/` and on `panel/<side>`
  for every inventory record, in `bind_snapshot_v3` and again before each segment load in `load_segment_runs`; a
  found table or a ledger error refuses `panel_split_table_present` before any panel load or output. The loader
  call, the per-side mapping, and the access-log derivation are unchanged.
- A2-B2-ADV-1: the `inventory_member_missing` check in `load_segment_runs` could not fire (the loader raises
  `FileNotFoundError` for an unmapped symbol and reindexes panels to the requested symbols); it is removed. The b2
  entry below describes it as written at b2; the M02 protection is the registered inventory digest.
- M48B-A1-A02: the implementation report checklist and the claims file now state the M01 repair by consideration
  type: cash and worthless completions and delayed payments after the calendar keep `terms_valid` with their
  timing failure; stock and mixed completions after the calendar return `acquirer_bar_missing` with
  `terms_invalid`. The frozen v1 validator keeps its A2-05 reading as a disclosed owner follow-up.
- Tests: 8 new in `tests/test_m4_8_integration_v3.py` (root `splits/`, root `<pid>_splits`, root
  `normalized/splits/`, side `splits/`, root ledger, root ledger with a missing file, a table planted after binding,
  and the unplanted control with its access logs). With the b3 test file on an archive of `ffc4c06`, the five root
  cases and the post-binding case fail; the side case and the control pass. Full suite 3284 passed, 2 skipped
  (pre-existing `longdouble` skips); ruff clean.
- Byte identity against `bfdca57`: 18 of 18 engine digests; the v2 synthetic rerun's label records,
  `census/asset_support.json`, `terminal/terminal_validation.json`, and `terminal/terminal_events_engine.csv`
  byte-identical; sidecar, 231 trials, and report equal after removing the `code_commit`-dependent digests.

## 2026-09-27 - M4.8 Stage B attempt b2: review remediation (PR #273)

- Source: Seat 1 AUDIT (`MATERIAL: 2, ADVISORY: 1`) and Seat 2 AUDIT_2 (`MATERIAL: 0, ADVISORY: 3`) on `8a2b453`;
  card `v8-exec-m48b-b2`.
- M48B-A1-M01 (R1, R4, R10): `calendar.searchsorted` returns `len(calendar)` for a date after the last observed
  row, and the schema v3 validator used that insertion point as a row. A delayed payment dated months after a settlement
  in the last three rows passed the three-row bound, projected an immediate settlement, and zeroed claim demand.
  `terminal_evidence.calendar_row` now returns no row for such a date. Under schema v3 a cash completion or a
  delayed payment after the calendar stays `terms_valid` with the timing failure
  (`settlement_lag_exceeds_3_rows` or `unresolved:payment_lag_exceeds_bound`), lag `None`, and the private detail
  `completion_date_after_calendar` or `payment_date_after_calendar`; projection excludes it and `claim_demand`
  counts it. A stock valuation date after the calendar stays `acquirer_bar_missing`.
- Frozen v1 validator: registration v2's carried `_validate_row` keeps its accepted reading of a completion
  after the last row (review A2-05; `tests/test_m4_7_terminal_evidence.py::test_valuation_row_is_never_indexed_past_the_calendar_end`
  pins `accepted` with lag 1). Its validation report is bound by hash in the frozen registration v2, and plan
  2.1 keeps M4.7 artifacts byte-identical, so b2 leaves it unchanged and records it as a disclosed defect of the
  frozen v2 validator. A trial fix refused that case and failed the carried test; it was reverted.
  Needs follow-up: an owner decision on whether the real_v1 validation report should be checked for accepted
  rows whose completion date follows the calendar end (private data, authorization required).
- M48B-A1-M02 (R2, R6, R9, R10): registration v3 now binds `inventory_sha256`
  (`panel/inventory_discovery.json`, which carries every panel digest) and `build_manifest_sha256`.
  `bind_snapshot_v3` parses the inventory from the verified bytes, and `load_segment_runs` opens exactly the files
  that inventory names (through a per-side mapping), refusing `inventory_member_missing` if a registered member is
  absent from the loaded panels. Removing one member entry or editing the build manifest now refuses
  `derived_artifact_stale:inventory` or `derived_artifact_stale:build_manifest` before any panel load.
- M48B-A1-A01 (R6): under `halt_gap_return_v1` only a missing close (NaN) is a halt. A present close that is not
  finite positive refuses `incoming_price_invalid` on a held cell and `execution_price_invalid` on a target cell,
  with date and asset, in both engines.
- A2-B-ADV-1: the runner access log is the set of side directories of the files the loader opened, and
  `segment_bars` returns the side directories it opened, which `write_support_files_v3` records as
  `panel_sides_opened`. A post record pointed at a pre-side file now appears in both logs, and the segment refuses
  `seal_bracket_computation_forbidden`.
- A2-B-ADV-3: SL-7 at the b2 head matches 24 (terminal evidence), 10 (common support), and 21 (runner) lines,
  55 in total, the same as `8a2b453`; b2 adds no matching line. The six integration-commit lines are the seal
  carry window comparison in `bind_snapshot_v3` (two lines, Seal rule and overlap guards), the
  `discovery_segments(... holdout_start, holdout_end ...)` call in `snapshot_segments` (Window derivation), and
  the rule v2 `holdout_start` dispatch in `write_template`, in `validate`, and one docstring line (Terminal
  scoping).
- Tests: 23 new (M01 8, A01 10, M02 3, ADV-1 2); the I-1 loader spy now records the mapped inventory files. All
  17 M01 and A01 witnesses fail on `8a2b453` and pass at b2. Full suite 3276 passed, 2 skipped (pre-existing `longdouble` skips); ruff clean.
- Byte identity against `bfdca57`: 18 of 18 engine digests; the v2 synthetic rerun's label records,
  `census/asset_support.json`, `terminal/terminal_validation.json`, and `terminal/terminal_events_engine.csv`
  byte-identical; sidecar, 231 trials, and report equal after removing the `code_commit`-dependent digests.

## 2026-09-27 - M4.8 Stage B integration on merged Stage A (seams I-1..I-4)

- Source: card `m4_8b-engine-integration`; `claude/m4_8b-engine` rebased onto `bfdca57` (PR #272). Only
  `docs/engineering_log.md` and `docs/repo_map.md` conflicted; code files rebased cleanly.
- I-1 (runner): `run_rerun` dispatches a registration v3 document to `run_segments`, which calls
  `bind_snapshot_v3` (rule v2 snapshot, snapshot ID, every bound file digest through `bound_paths_v3` and
  `verify_bound_hashes`, recomputed discovery inputs, current terminal projection, inventory and build
  manifest, panel hashes, no split table beside a side panel, seal carry window equal to the registration,
  calendar source) and `load_segment_runs` (per segment, only that side's panel directory, rows up to the last
  book row, events inside the segment). The sidecar records `segment_access_logs`, the census v3 R3-9 input.
  `discovery_inputs_sha256` is recomputed and never read from a file. The CLI resolves `--census-json` by
  registration version.
- I-2 (terminal): `snapshot_segments` derives `discovery_segments` from the build manifest's `d0_pre`;
  `write_template` and `validate` (and the CLI) run schema v3 on any rule v2 snapshot. Reads and
  corporate-action evidence checks name the segment's side (`Snapshot.read_discovery(table, code, side)`).
  Published reasons and lag buckets now use the approved public vocabulary of
  `research/m4_7_coverage_census.py`: the four v3 reasons carry the `unresolved:` prefix, unusable present
  values report the carried `evidence_incomplete` with a private `validation_detail`, and terms-availability
  lags use the buckets `0, 1, 2-5, 6-20, 21-60, >60`. `terminal_summary` builds the census v3 input.
- I-3 (support): `write_support_files` sends a rule v2 snapshot to `write_support_files_v3`, which reads each
  segment's side panels only, builds the causal schedule, `P_r` counts, and the residual, computes claim
  demand from the current schema v3 report, and writes the private `census/asset_support_v3.json` with the
  approved-schema `terminal_summary`. The rule v1 support file is byte-identical to the base.
- I-4: `_segment_calendar` refuses `seal_bracket_computation_forbidden` for a pre segment holding a post-side
  row and for a post segment holding a pre-side row (Stage A advisories A2-ADV-2, A2-ADV-3).
- Tests: `tests/test_m4_8_integration_v3.py` (13) drives Stage A's rule v2 harness through template, schema v3
  validation, projection, the membership census, the v3 support file, census v3, a bound registration v3, and
  `run_rerun`; the run completes with each segment opening its own side only. Updated: the v3 reason
  strings in `tests/test_m4_8_support_terminal.py`, and the CLI dispatch test in
  `tests/test_m4_8_runner_v3.py`. Full suite 3253 passed, 2 skipped (pre-existing `longdouble` skips); ruff
  clean.
- Byte identity against an archive of `bfdca57`: 18 of 18 engine digests; the registration v2 synthetic
  rerun's label records and `census/asset_support.json` byte-identical; sidecar, 231 trials, and report equal
  after removing the digests that depend on the fixture manifest's recorded `code_commit`.
- Ablation re-check: S1 (merged `_locked_target`) stays; removing the H-8 check, the seal-bracket guard (both
  directions), the residual stop, or the H-5 refusal each fails its oracle; removing the H-3g fast return
  breaks T-HALT-7b.
- Needs follow-up: census v3 reads `segment_access_logs` at Stage F, before the Stage H rerun produces them;
  the v3 support file's `panel_sides_opened` gives the Stage F value. CRITICAL review of this PR.

## 2026-09-27 - M4.8 Stage B: causal engine hardening, locked capital, terminal schema v3, segment runner

- Source: Milestone 4.8 Binding Implementation Plan Revision 3 (`bd1bf587…0bf3e`), §7.2 Stage B, card
  `m4_8b-engine-a1`, base `dcf7b86`. All work runs on synthetic fixtures; no real or private data was read.
- Engines (`src/backtest/portfolio.py`, `src/backtest/long_short.py`): `missing_price_policy="halt_gap_return_v1"`
  marks a held asset at its last observed close, returns 0 on each `unmarked_halt_row`, and realizes the gap at
  the next close (H-1, H-2). Scheduled rows with a locked held asset or an untradeable target use
  `self_financing_locked_capital_v1` (H-3): locked values stay exact, `phi_l = min(1, max(b_l − lam_l, 0) / W'_l)`,
  the long-short legs match at `v = min(A_long, A_short)`, and the free sleeve `1 − net(K_t)` pays the row cost.
  Long-short execution rows with a non-empty `K_t` type `locked_net_exposure` and `locked_gross_excess`. H-5
  (`unresolved_disappearance`), H-8 (`terminal_reference_bar_missing`), and H-9
  (`halt_policy_impact_model_unsupported`) refuse. Rows without a locked or untradeable cell take the `raise`
  path (H-3g). The ledger (`halt_ledger`) records unmarked rows, untradeable cells, `K_t`, `lam_l`, `phi_l`,
  intended and executable targets, and typed rows.
- Support and labels (`research/m4_7_common_support.py`): `causal_signal_eligibility_mask_v3` sets
  `E(r − 1) = S_mask(r − 1)`; `potentially_held` builds `P_r`; `residual_disappearances` implements
  `census_zero_residual_v2` parts 1–2; `claim_demand` counts residual candidates whose only failures are timing
  bounds; `residual_bound_events` builds the −100 percent case. `reset_to_reset_labels(typed=True)` types
  `missing_execution_bar:halt`, `missing_horizon_end_bar:halt`, and
  `missing_horizon_end_bar:unresolved_disappearance` and drops those pairs.
- Terminal evidence (`research/m4_7_terminal_evidence.py`): `event_scope` classifies each settlement row as
  in scope (`first_reset_row < s <= last_book_row`), `deferred_holdout` (seal window only), or
  `outside_discovery_holding_windows`. Schema v3 adds `source_accession`, `source_form`, `terms_known_at`,
  `payment_timing`, `payment_date`, `payment_source_accession`, and `second_check`. `validate_v3` runs the terms
  pass and the projection pass with the four timing bounds and writes `timing_failures`, a seeded second-check
  sample, and counts by reason, kind, consideration type, payment timing, segment, and scope. The engine
  `known_at` is `max(announcement_date, terms_known_at)`.
- Runner (`research/m4_7_sp500_pit_rerun.py`): `check_registration` refuses any non-v2 registration that binds
  `asset_level_holding_period_support_exclusion_v1` (`support_contract_retired`). `REGISTERED_V3` and
  `check_registration_v3` bind the v3 protocol with Family A and B canonical hashes equal to registration v2;
  `verify_bound_hashes` checks the bound snapshot files. `run_segments` executes each book and benchmark with one
  engine call per segment from its anchor row, fits Family B composites once per segment, concatenates the IC
  and daily net series with `segment_id`, tests Rank IC with `segment_aware_bartlett_hac_v1`
  (`src/features/diagnostics.py`), and reports per-segment descriptive statistics, prior-exposure overlap from
  the three seal v1 windows, the calendar-unexposed pre subsample (at 30 or more valid months), the look count,
  and the vacuous −100 percent case. `_segment_calendar` refuses `seal_bracket_computation_forbidden` for any
  input row on the other side or inside the seal. `run_rerun` refuses a v3 registration with
  `segment_side_loader_unavailable` until Stage A's per-side loaders build `SegmentRun` inputs.
- Consumer inventory (SL-7), command `rg -n -i '\bi_h\b|holdout_end|holdout_start|discovery_window|read_holdout_end|partition_of'`,
  counting matching lines: base `dcf7b86` terminal evidence 8, common support 10, runner 14 (32, as the plan
  states); HEAD 20, 10, 19. Dispositions by category:
  - Window derivation (`discovery_window` import and calls: terminal evidence `:37`, `:81`, `:83`; common
    support `:303`, `:313`, `:315`, `:330`; runner `:69`, `:466`): kept for rule v1 snapshots and registration v2
    (plan SL-7 row "Window derivation"); v3 rows come from `discovery_segments` through `SegmentRun` and
    `event_scope`.
  - Discovery value slices (common support `:316`; runner `:452`, `:453`): kept for the single-side v2 path; v3
    loads one side per segment and `_segment_calendar` enforces it.
  - Terminal scoping (terminal evidence `:91`, `:92`, `:101`, `:111`, `:131`): v1 deferral kept; v3 scope classes
    in `write_template(segments=...)` and `validate_v3`.
  - Seal rule and overlap guards (runner `:436`, `:437`, `:438`, `:861`, `:863`): kept in the v2 binder; v3 refuses
    `holdout_overlap_refused` in `check_registration_v3` and `seal_bracket_computation_forbidden` per segment.
  - Records and reports (common support `:239`, `:262`, `:329`, `:337`, `:364`; runner `:479`, `:845`, `:1079`,
    `:1081`, `:1085`): kept for the v2 support digest and report; v3 header and report carry segment fields.
  - Semantic consumers outside the pattern: `support_exclusions` (v2 only; T-CAUSAL-5), the untyped label guard
    and its Class I stop (v2 only), `MIN_IC_MONTHS` 32/16 (v3 60/30), the carried LRV (v3 segment-aware), and the
    single-file discovery reads (v3 side-aware seam).
  - Integration seams for the Stage A rebase: `SegmentRun` construction from `discovery_segments` and per-side
    loaders; `read_discovery(..., side=...)`; census v3 consumption of `P_r`, the residual, and claim demand; the
    terminal CLI v3 arguments.
- Plan tension resolved: T-LAB-1..4 lists `missing_horizon_end_bar:terminal_claim_pending`; §7 Stage E2 assigns
  claim labels to the conditional E2 candidate, and AGENTS.md admits no capability without a consumer. Stage B
  types the three labels reachable without `terminal_claim_v1`; the claim-pending label lands in E2 (T-CLAIM-8).
- Contract change applied to one carried test (plan §8.3): in `test_t_reg_1_departures_from_the_protocol_refuse`
  the v2 document relabeled `m4_7_sp500_pit_rerun_v1` now refuses `support_contract_retired` (T-RET3-2) in
  place of `registration_invalid`.
- Verification: 82 new tests (engine 28, support and terminal 16, runner 38). T-CAUSAL-1..3 run 200 seeded
  draws per book. Against an archive of `dcf7b86`, 18 of 18 engine digests (`raise`, `zero_return`,
  long-short) are byte-identical, and the registration v2 synthetic rerun gives byte-identical label records
  and equal sidecar, 231 trials, and report after removing the digests that depend on the fixture manifest's
  recorded `code_commit`. Full suite and ruff results: 3137 passed, 2 skipped (pre-existing `longdouble` skips) in 740.40 s; `ruff check . --exclude .venv` clean.
- Ablation: S1 (kept) merges the two locked-target wrappers into `portfolio._locked_target` (−24 lines, 97
  targeted tests green). Rejected with failing oracles: S2 always-typed labels, S3 cash-absorbs-cost, S4 no
  H-3g fast return, S5 no one-segment HAC branch (kept as a guard; 0 of 1176 stress cases differ on macOS
  arm64, and the branch makes the exact one-segment identity hold on every BLAS). Necessary guards: H-8 check,
  seal-bracket guard, residual stop before inference, H-5 refusal.
- Needs follow-up: Stage A rebase and wiring of the four seams; `docs/current_handoff.md` refresh at PR
  creation; CRITICAL gate review.

## 2026-09-27 - M4.8 Stage A attempt a3: approved public terminal schema (PR #272)

- Source: Seat 1 AUDIT round 2 (M48A-A1-M02 OPEN MATERIAL) and Seat 2 AUDIT_2 round 2 (A2-R2-ADV-1) on `143dede`;
  card `m4_8a-partition-a3`.
- Defect: the a2 projection classified terminal-summary fields by value type and key spelling. A flat integer record
  such as `raw_vendor_row` (OHLCV) or `terminal_row` (`cash_per_share`, `exchange_ratio`) and underscore-joined
  identifier keys such as `by_asset: {unp_us_e1: 1}` reached public census JSON.
- Fix: `aggregate_terminal_summary` now enforces an explicit approved schema in `research/m4_7_coverage_census.py`.
  - `TERMINAL_SCALAR_COUNTS` declares the scalar counts.
  - `TERMINAL_COUNT_MAPS` declares the count maps, each with a closed key vocabulary: statuses, the carried M4.7
    and registration v3 reason codes, event kinds, consideration types, payment timings, segments, valuation
    offsets, and day-lag buckets.
  - `TERMINAL_NESTED_MAPS` declares `settlement_lag_distribution`, keyed by consideration type then by settlement
    lag bucket.
  - Any other field, key, bucket, or value type refuses `terminal_summary_not_aggregate` before any public or
    private write. Stage E extends the declarations when it publishes a new count.
- The closed vocabulary made the code-token check on keys and the key regex redundant; both were removed. The
  leak scan (codes, curated-only codes, names, absolute paths) stays on every public payload.
- Tests: both Seat 1 reproductions refuse through the API and the CLI with no report or detail written. So do Seat
  2's four keys, an unknown reason or bucket inside an approved map, a non-count value, and a non-mapping summary.
  A full-schema test accepts every declared field. Ten of the new cases fail on the `143dede` projection.
- Ablation: G15b (projection bypass), G19 (declared scalars), G20 (map vocabularies), G21 (nested outer keys), and
  G22 (unknown fields refuse) each fail tests when removed; G10, G17, and G18 were rerun and still fail when
  removed. Kept simplification: dropping the key regex and code-token check. Evidence is frozen with SHA-256 in
  `coord/reports/v8_review_20260923/m48a/producer_evidence_a3/`. The rule v1 fixture pipeline and the registration
  v2 rerun stay byte-identical to `dcf7b86` (1,846 files).

## 2026-09-27 - M4.8 Stage A attempt a2: review remediation (PR #272)

- Source: Seat 1 AUDIT (`MATERIAL: 2, ADVISORY: 3`) and Seat 2 AUDIT_2 (`MATERIAL: 0, ADVISORY: 4`) on candidate
  `10286d0`; remediation card `m4_8a-partition-a2`.
- M48A-A1-M01 and A2-ADV-1 (R7): an anchored code with a pre-side split row dated in `(tau, holdout_start)` kept that
  split in served volume, because the partitioner divides out only splits on or after `holdout_start`, while the
  panel split factor dropped it. The pre-side panel split factor now carries the product of those ratios on every
  written row, so `close / split_factor * volume = close * raw_volume` holds. The adjusted-close check ratios still
  exclude them. New raw-basis oracles cover a forward 2:1 and a reverse 1:10 split in the interval with a seal-gap ID
  split, a post-side resume, and a composed seal split; dollar volume matches at 1e-12 and nonzero-return Amihud at
  1e-9. The oracles fail with the factor term removed.
- M48A-A1-M02 (R11): `run_census_v3` publishes `aggregate_terminal_summary(terminal_summary)`. A public field is a
  non-negative integer count or a flat map from a lowercase reason code or an integer bucket to such counts; any
  list, nested record, string, path, permanent ID, or key equal to a known code refuses
  `terminal_summary_not_aggregate` before any write. The leak scan now includes curated supplement codes and refuses
  any absolute path under a user, private, temporary, or volume root. Tests cover a curated-only absent member and
  an evidence path outside the snapshot through both the API and the CLI.
- M48A-A1-A01: census v3 reports the VP-1 volume half per segment (`volume_basis_split_diagnostic`), tested on a
  split-adjusted fixture (`consistent`, ell 0) and an unadjusted one (`contradicted`, ell 1).
- M48A-A1-A02 and A2-ADV-2: Stage A carries `seal_bracket_computation_forbidden` as a carry-record flag and isolates
  sides through per-side loaders, the access log, and the R3-9 check on segment logs. No Stage A code raises that
  refusal; the runtime refusal and T-SEAL-BR-3 belong to Stage B, whose review verifies a code path that raises it.
- A2-ADV-4: T-PART-4 also reruns census v3 before and after poisoning holdout files and compares its public and
  private outputs byte for byte. A2-ADV-3 (common support fails open on rule v2) stays Stage B scope.
- Ablation (A03): the a1 driver, results, and pre-ablation baseline, the a2 driver and results, and the fixture
  identity manifests are frozen with SHA-256 in the coordinator evidence folder
  `coord/reports/v8_review_20260923/m48a/producer_evidence_a2/`. The a2 run repeats S2, S3, and G1-G13 and adds
  G14-G18 and S5; every guard fails at least one test when removed. G10 (the public writer's refusal) first passed
  because the aggregate projection now stops the old injection route; a direct writer witness was added and G10 fails
  it. The rule v1 fixture pipeline and the registration v2 rerun stay byte-identical to `dcf7b86` (1,846 files).

## 2026-09-27 - M4.8 Stage A: partition rule v2, seal carry, segment-local validation, census v3 code

- Source: Milestone 4.8 Binding Implementation Plan Revision 3 (`coord/plans/m4_8_binding_plan.md`, SHA-256
  `bd1bf587…bf3e`), §7.2 Stage A, owner decision O48-2(i). Synthetic fixtures only; no private data was read.
- Partition (plan 2.2): `sealed_window_only_partition_v2` makes only `[holdout_start, holdout_end)` holdout and writes
  discovery rows to `discovery_pre` and `discovery_post` side files for price, split, and dividend rows. The seal
  file selects the rule (`holdout_seal_v2.json` selects v2); the partitioner records `partition_rule`,
  `discovery_layout`, and `pre_side_volume_basis` in the manifest before it partitions, and a manifest without a
  declaration stays rule v1 byte-identically. Validation statuses, the scale check, and split evidence are per side
  (Seat 2 R3-A3), so a post-side defect quarantines only the post side.
- SL-8: the partitioner divides pre-side volume by `F_after`, the product of the code's split ratios dated on or after
  `holdout_start`, and writes no ratio, factor, or count derived from them. Missing split evidence or an invalid later
  split row writes pre-side volume missing with the typed status `volume_basis_unverified:split_evidence_missing` or
  `:later_split_invalid`. The eod staleness key under rule v2 is the raw split table hash (Seat 2 R3-A1). A date-only
  flag `has_row_on_or_after_holdout_start` on split and dividend entries feeds the SL-2 side test (R3-A4).
- Seal carry: `write_seal_carry` builds `holdout_seal_v2.json` (`carried_forward_sealed_window_v1`) from the committed
  seal v1 bytes after verifying `b7f9380f…f506`, the embedded prospective `93ce6e5a…9882`, and the confirmation v2
  `8e9e7b02…88ae`; a present private prospective file must match. Every read restates the seal v1 window, so a forged
  window refuses. The record carries `prior_exposures`, `seal_bracket_computation_forbidden`, its scope (downstream of
  the partitioner), and a `partitioner_value_access` entry for the SL-8 split-ratio read (R3-A2).
  `write_prospective_seal` (and so `research/m4_7_holdout_seal.py`) and the v2 census refuse on a carried seal
  (`seal_window_recompute_forbidden`).
- Membership (plan 2.3, 2.4): `research/m4_8_membership.py` reads the supplement, change log, and count anchors and
  applies M-1..M-8 with typed statuses; `curated_coverage_start_v2` returns the start or `blocked:<code>` with the
  failing anchors. The universe build joins valid supplements to the vendor table under
  `effective_date_as_known_at_v1`.
- Universe build rule v2 path: `discovery_segments` (the section 7 interface), per-side loaders with an access log,
  SL-1 per-side checks, SL-2 anchoring at the code's last pre-side bar, SL-3 pre-side panels ending at the pre
  segment's feature ceiling and normalized to their own last row (no stored value carries `a(tau)`), SL-4/SL-5 seal-gap
  identity splits with interval pieces typed `seal_gap_identity_split`, SL-6 for the benchmark, and SL-8 statuses in the
  build manifest. `build_universe` takes `D0_pre` from the membership census.
- Census: `membership-census` (G1), `census-v3` with per-segment metrics, `derive_readiness_v3` (R3-1..R3-10 in table
  order), the R3-9 seal-carry check, and a public leak scan that refuses a payload holding a code, name, or private
  path (T-PUB-1). The public census merges `volume_basis_unverified` reasons into one count; the private detail keeps
  them apart (R3-A2).
- Verification: 71 new Stage A test items (T-PART-1..7, T-SEAL3-1..2, T-MEM-1..10, T-COV-1..12, T-SEG-1..3, 8, 9
  segment rows, T-UNI-SEG-1..8, T-ID-SEAL-1..3, T-VOL-SEAL-1..4, T-SEAL-BR-1, T-CEN3-1..13, T-PUB-1, T-RET3-1, and four
  ablation witnesses). The M4.7 a-2 end-to-end pipeline and the registration v2 rerun on synthetic fixtures give
  byte-identical outputs on this code and on `dcf7b86` (1,846 files). Full suite and ruff results are in the Stage A
  report.
- Ablation: 4 simplification attempts and 13 guard checks, each in isolation. Kept: removing the unreachable
  seal-bracket guard call in the universe build (bars come from one side file) and its function, and removing the
  build manifest's curated-membership block, which duplicated `discovery_inputs_sha256` and the membership census.
  Restored: dropping fill aliases in change matching and dropping the seal-piece exclusion from code-level entries,
  each caught by a new witness test. Every guard (SL-8 rebase, SL-3 normalization and ceiling, the R3-A4 flag, the
  rule v1 entry check, both recompute refusals, the restated carried window, the undefined-amount rule, SL-5, the
  leak scan, the carry writer's ambiguity refusal, and the manifest-seal agreement) fails at least one test when
  removed and stays.
- Interim boundary until Stage B: terminal evidence refuses on a rule v2 snapshot (`read_discovery` without a side
  raises `partition_side_invalid`); the runner binds registration v2 hashes and refuses other snapshots; common
  support has no rule v2 guard and has no caller on a rule v2 snapshot (the v2 census refuses carried seals).
- T-SEG-9's engine anchor oracle and the book and composite half of T-SEAL-BR-1 exercise Stage B code (Seat 2
  R3-A6); Stage A tests the segment rows and the universe-build half.

### SL-7 consumer inventory (Stage A)

Command: `rg -n -i '\bi_h\b|holdout_end|holdout_start|discovery_window|read_holdout_end|partition_of' <file>` at base
`dcf7b86`; unit: matching lines. Base totals: universe build 17, census 19, `holdout_partition.py` 19,
`eodhd_retrieval.py` 7 (Stage A 62); terminal evidence 8, common support 10, runner 14 (Stage B 32); and
`research/m4_7_holdout_seal.py` 1 (R3-A6).

| File (base lines) | Match | v2 disposition | Stage |
| --- | --- | --- | --- |
| `holdout_partition.py:11` | module docstring | Rewritten: states rule v1, rule v2, and the carried seal | A |
| `holdout_partition.py:49,51` | `latest_holdout_end` in `SEAL_RULES` | Count-based seal rules apply to rule v1 only; guarded by `refuse_carried_window_recompute` | A |
| `holdout_partition.py:92,93,95` | `partition_of` | Kept as rule v1; rule v2 is `side_of`; callers dispatch through `PartitionWindow.partition` | A |
| `holdout_partition.py:159,160` | `read_seal` parsing | Rule v1 reader kept; `read_seal_carry` for v2; `read_partition_window` dispatches on the seal file | A |
| `holdout_partition.py:167,168,170` | `read_holdout_end` | Rule v1 helper kept for M4.7 seal tests; no production caller remains | A |
| `holdout_partition.py:306,307,308,311,314,315` | `derive_holdout_window` | Count-based derivation, rule v1 only; its snapshot entry point refuses on a carried seal | A |
| `holdout_partition.py:338,339` | `build_prospective_seal` fields | Rule v1 record; rule v2 uses `build_seal_carry_record` | A |
| `eodhd_retrieval.py:48,50` | imports | Replaced by `PartitionWindow`, `read_partition_window`, `rule_partitions` | A |
| `eodhd_retrieval.py:562,629,771` | partition step | `window.partition` over `window.partitions`; per-side scale check and split evidence; SL-8 rebase | A |
| `eodhd_retrieval.py:741` | `_run_table` seal read | `read_partition_window` and `_declare_partition_rule` | A |
| `eodhd_retrieval.py:849` | `cmd_calendar` seal check | `read_partition_window` (either seal) | A |
| `m4_7_universe_build.py:91,95,102` | `Snapshot` fields and `open` | Dispatch by seal file with manifest agreement; adds `holdout_start`, `partition_rule`, `seal_file`, access log | A |
| `m4_7_universe_build.py:227,228,229,232,234` | `discovery_window` | Kept for rule v1; rule v2 uses `discovery_segments` | A |
| `m4_7_universe_build.py:504` | window in `build_universe` | Rule v2: segments and side row bounds | A |
| `m4_7_universe_build.py:528` | off-calendar count | Rule v2 counts both sides outside the seal | A |
| `m4_7_universe_build.py:622,850,858` | E5 with `i_h` | Per-side E5; a gap with an endpoint outside every side is skipped and counted | A |
| `m4_7_universe_build.py:696,707` | discovery-bar test and bar slice | Per-side episodes, spans, and slices; SL-2 anchor on the pre side | A |
| `m4_7_universe_build.py:774,775` | build-manifest window fields | Rule v1 kept; rule v2 writes `segments`, `holdout_start`, `partition_rule` | A |
| `m4_7_coverage_census.py:59,250,300,301,326,329,349` | v1 census window and inputs | Rule v1 census only; `run_census` refuses a carried seal first; census v3 uses segments | A |
| `m4_7_coverage_census.py:158,159,197` | v1 readiness seal thresholds | Rule v1 only; census v3 uses `derive_readiness_v3` | A |
| `m4_7_coverage_census.py:466,467,473,476` | `_breadth` coverage confirmation | Count-based, rule v1 only (guarded) | A |
| `m4_7_coverage_census.py:525,777,780` | v1 unpriced causes and quality window | Rule v1 only; census v3 computes per-segment causes on side panels | A |
| `m4_7_coverage_census.py:950,953` | v1 markdown | Rule v1 only; census v3 writes its own report | A |
| `m4_7_terminal_evidence.py:37,81,83,91,92,101,111,131` | window and `deferred_holdout` scope | Seal-window deferral and complement class (plan 3.1); refuses on rule v2 until rewritten | B |
| `m4_7_common_support.py:239,262,303,313,315,316,329,330,337,364` | window and support record | Per-segment support replaced by the causal mask (plan 4.1) | B |
| `m4_7_sp500_pit_rerun.py:69,436,437,438,452,453,466,479,845,861,863,1079,1081,1085` | window, seal guard, records | Segments, per-segment seal guard, carried-seal binding, segment report fields | B |
| `m4_7_holdout_seal.py:114` | seal window print | Rule v1 CLI; `write_prospective_seal` refuses on a carried seal (T-SEAL3-2 calls it) | A |

Semantic consumers outside the pattern:

| Site | v2 disposition | Stage |
| --- | --- | --- |
| `Snapshot.read_discovery`, `discovery_status`, `evidence_valid` (role `discovery`) | `side` argument; a side the rule does not define refuses `partition_side_invalid`; every open is logged with its side | A |
| `discovery_inputs_sha256` | Per-side file hashes; curated membership hashes under rule v2 | A |
| `_discovery_bars`, split and dividend frames in the universe build | Per side | A |
| `eodhd_retrieval._split_evidence`, `_discovery_split_rows`, `_eod_stale`, `PARTITIONS` and `_commit` counters | Per-side basis, raw split table staleness key, counters per rule partitions | A |
| `eodhd_retrieval.cmd_all` seal presence | Accepts the carry record | A |
| Census `_corporate_actions`, `_history`, `_integrity`, `_holdout_integrity`, `_evidence_basis_counts` | Rule v1 census only; census v3 computes its own inputs | A |
| `research/real_data_multifactor_diagnostic.build_adjusted_research_panels` | Unchanged; SL-8 and SL-3 make its inputs share one basis per side | A |
| `m4_7_terminal_evidence.py:267,303,308` (`evidence_valid`, `read_discovery`) | Per-side reads | B |
| `m4_7_common_support.write_support_files`, `_panels` (inventory by symbol) | Per-side inventory records | B |
| `m4_7_sp500_pit_rerun.bind_snapshot` (`SEAL_FILE` hash) | Carry record hash | B |

## 2026-09-26 - M4.7 support v2: asset-level holding-period isolation (owner correction)

- Owner correction (process failure): the owner identified the v1 global common-support schedule as an
  over-strict, over-engineered condition. One asset's missing bar or unevidenced delisting opened a
  market-wide gap window to the next reset, and every segment shorter than 42 rows was dropped for all
  assets. On real_v1 this produced 20 gap windows, 21 segments, 476 excluded rows (fraction 0.3842), and
  32 IC months of 61 scheduled resets, although each month held 424-433 eligible priced members.
  Recorded here per AGENTS.md; the design rule now lives in `research/m4_7_common_support.py` (support
  contract `asset_level_holding_period_support_exclusion_v1`) and in registration v2.
- Design: an exclusion cell `X(r, i)` is a signal-eligible asset without a bar on some row of its reset
  holding period `[r, h(r)]` (ending at `e - 1` for a settled terminal event at `e`; `[r, r]` at the last
  reset). Reason `unresolved_delisting` when the asset's disappearance row falls in that period, else
  `missing_bar`. Signals still read `S_mask`; IC labels, IC pairs, books, and the equal-weight benchmark read
  `E = S_mask & ~X`. One continuous engine call per book over `[D0 - 1, D_last]`.
- Removed: `GapWindow`, `Segment`, `gap_windows`, `peel_terminal_resets`, `support_segments`,
  `holding_cells`, `base_exclusion_cells`, `run_segmented_book`, `excluded_event_exposure`, and the
  segment bookkeeping in the census and runner. `research/m4_7_common_support.py` is 481 -> 369 lines.
- R1 disclosure: each exclusion cell conditions on its own asset's bar availability over one holding
  period. v1 conditioned the whole market on the same events; v2 narrows that conditioning to 27 cells of
  26,237 signal-eligible cells on real_v1. Signal inputs never read `X`.
- R4: an unevidenced disappearance is never held through its affected period, so no default exit is
  priced. The engines' held-price refusals remain Class I guards; the v2 rerun raised none.
- Versioning: tracked v1 registration, seal record, census report, and rerun outputs stay byte-identical.
  Private `census/segments.json` matches its committed digest; the other four private v1 files are preserved
  by write isolation and mtime evidence. v2 writes `census/asset_support.json`, `census/census_detail_v2.json`,
  `rerun/label_records_v2.json` (private), `reports/m4_7_coverage_census_v2.{json,md}`,
  `docs/preregistrations/m4_7_holdout_seal_v1_confirmation_v2.json` (differs from v1 only in the census
  digest), `docs/preregistrations/m4_7_sp500_pit_rerun_v2.json`, and `reports/.../m4_7_sp500_pit_rerun_v2*`.
  The runner refuses the v1 document at `schema_version`.
- Real-data results: see `EXPERIMENT_LOG.md` entry `20260926-003`. 61 evaluation resets, 60 IC months,
  evaluated breadth 424-433 (median 430), Family A MDE_f 0.0437-0.1293 (v1 0.0624-0.1706), outcome
  `extend_first`.
- Tests: new asset-local oracles (T-SUP-1, 2, 3, 8, 11 under support v2), engine refusal on `S_mask` and
  whole-window completion on `E`, fixture holdings checks that no book holds an excluded cell, v2
  registration check, and v1 refusal. M4.7 plus governance and project-structure suites pass.
- Ablation: (A1, simplification) typing `unresolved_delisting` for every cell of an asset in `U` gave an
  identical real_v1 record (SHA-256 unchanged) but mistypes an earlier halt of a later-delisted asset; kept
  the in-period rule and added a witness test. (A2, guard necessity) dropping the terminal-settlement cutoff
  excludes evidenced settlements from their final period and fails the settlement oracles; retained. The
  `d0 >= 1` guard, the label-bar Class I guard, and the bind-time support-file check are retained.

## 2026-09-26 - Phase M4.7c-2 decision record and Milestone 4.7 conclusion

- Source: Phase M4.7c-2 under Binding Implementation Plan Revision 11 (§7.3 stage `c-2`).
- Milestone 4.7 completion: all seven stages (pre-flight audit, data retrieval, universe build, exits and terminal tooling, coverage census, registration freeze, and point-in-time rerun on `real_v1`) are fully executed, verified, and audited with MATERIAL: 0 across all reviews.
- Decision gate outcome `extend_first` recorded in `docs/decision_log.md` pursuant to plan §6.9, bound to registration `6ea218a6…1c9f` and result commit `a9c94dca59649dcb62af9b5d9fd65bde3400af45` (PR #269).
- Program decision: "Extend breadth or history under a new registration; the holdout stays sealed." The 1-year holdout partition `[2019-07-31, 2020-07-31)` under `SPY.US_eod_dates_v1` remained unaccessed and sealed.
- Roadmap status and imperfection backlog rows updated in `docs/current_roadmap.md`; handoff refreshed in `docs/current_handoff.md`.

## 2026-09-26 - M4.7c-1 owner-authorized local point-in-time rerun on real_v1

- Authorization (O-4, c-1): the coordinator relays the owner's standing and explicit authorization for the M4.7c-1 point-in-time rerun on snapshot `real_v1` using registration `6ea218a6…1c9f` (merged in PR #268 at commit `0d87d7e`). Scope: offline reads of existing local snapshot files; no network call, no credentials, no trading.
- Objective: execute `research/m4_7_sp500_pit_rerun.py` bound to registration hash `6ea218a638dd2cba760ea22ebd4009bb184d4137233762f72a844454a10f1c9f` on snapshot `real_v1`. Output deliverables: markdown report, sidecar JSON, trials JSONL hash, and decision gate evaluation.

## 2026-09-26 - M4.7b-2 preregistration frozen for S&P 500 PIT rerun on real_v1

- Source: Phase M4.7b-2 under Binding Implementation Plan Revision 11 (§7.3 stage `b-2`).
- Artifact: `docs/preregistrations/m4_7_sp500_pit_rerun_v1.json` (SHA-256 `6ea218a638dd2cba760ea22ebd4009bb184d4137233762f72a844454a10f1c9f`).
- Content: binds all upstream artifact digests from snapshot `real_v1` (manifest `ffa76053…`, discovery inputs `2395bc5a…`, interval CSV `303f161f…`, security master `c2191dbc…`, interval results `4dea8819…`, engine events `3ac2be6a…`, segments `6b014b13…`, prospective seal `93ce6e5a…`, confirmed seal `b7f9380f…`, census `608fd1b1…`).
- Protocol bindings: calendar source `SPY.US_eod_dates_v1`, holdout `[2019-07-31, 2020-07-31)`, discovery window `D0 = 2021-08-31`, `D_last = 2026-08-07`, `D_end = 2026-06-30` (32 IC months, 16 per half, 23 max reset-to-reset rows for CPCV). Bounds: directly bound in JSON (max_gap_windows = 25, max_excluded_fraction = 0.45, min_ic_months = 32); transitively bound via census_json_sha256 (6.9 in-band years, 0.40 unpriced fraction). Owner decisions O-1 (primary 1/4 bps, 2x 2/8 bps, zero diagnostic), O-3 Option A seal (`proceed_as_registered`), O-6 objective budgets (IR 0.30, TE 0.08, drawdown 0.60/0.30), O-7 accepted shortfall bounds, O-8 premise VP-2 re-ratified under `DIAGNOSTIC_ONLY`.
- Tests: `test_committed_real_data_preregistration_file` in `tests/test_m4_7_sp500_pit_rerun.py` validates the committed JSON against `check_registration(doc)` and schema expectations.
- Ablation: attempted removal of schema validation check and registered hash validation in runner; rejected because fail-closed pre-inference check is required by invariant R9. Attempted simplification of registration JSON by removing optional benchmark label fields; rejected because explicit benchmark declarations are required by invariant R10. Guard retention: retained committed registration verification test in CI.

## 2026-09-26 - M4.7a-3 closed as ready_with_caveats under owner decisions O-7 and O-8

- Source: the owner's O-7 and O-8 decisions (Option 1, recorded in
  `docs/decision_log.md`), relayed by the coordinator on 2026-09-26.
- Code (`9fd7734`): `SEAL_RULES` gains `accepted_shortfall` (Option A: 6.9
  in-band years, 32 IC months, 25 gap windows, excluded 0.45, unpriced 0.40;
  v1: none). `derive_readiness` maps a R-CENSUS-1, 2, 8, or 9 miss inside the
  bounds to `ready_with_caveats:coverage_shortfall_accepted`, keeps each
  rule's registered `passed` flag, composes the status from every caveat, and
  publishes the bounds; the census markdown names each failing rule. The
  runner registers `MIN_IC_MONTHS = 32`, `MIN_HALF_MONTHS = 16`,
  `SPY.US_eod_dates_v1`, support caps 25 and 0.45, and
  `o8_disposition = re_ratified_diagnostic_only`, and `bind_snapshot`
  refuses a registered calendar source that differs from the snapshot seal;
  the runner fixture seals with the registered calendar source.
- Tests: `test_option_a_accepted_shortfall_reads_ready_with_caveats`, six
  beyond-bound cases in `test_option_a_shortfall_beyond_the_accepted_bounds_blocks`,
  `test_registered_calendar_source_must_match_the_snapshot_seal`, and the
  Option A seal-rule assertions. `test_sign_stability_needs_sixteen_months_per_half`
  and `test_t_reg_5_halves_and_ic_mde` moved their edges from 24 and 60 to
  the owner-set 16 and 32; `test_t_census_4_readiness_truth_table` still
  checks the v1 rule at 60 IC months and 16 in-band years.
- Census rerun on `real_v1` from `9fd7734` (build and terminal artifacts
  unchanged): readiness
  `ready_with_caveats:coverage_shortfall_accepted,holdout_breadth_after_identity`,
  JSON SHA-256 `608fd1b1…1c40`; confirmed seal `b7f9380f…f506`. Against the
  blocked census only the four rule results, the status, the thresholds block,
  and `code_commit` changed.
- Ablation: removing the runner calendar-source guard fails its test, so the
  guard stays. Simplification attempt (rejected): overwriting the registered
  thresholds with the accepted values removes the caveat branch but reports
  R-CENSUS-1, 2, 8, and 9 as passed and the status as
  `ready_with_caveats:holdout_breadth_after_identity` alone, hiding the
  shortfall that O-7 names.
- Verification: see `coord/reports/m4_7a3_universe_and_census_impl.md`.

## 2026-09-26 - M4.7a-3 resumed under Option A: pipeline complete, census blocked

- Source: the owner's O-3 decision (Option A, recorded in
  `docs/decision_log.md`), relayed by the coordinator on 2026-09-26, with the
  same run authorization as the entry below.
- Code (`eb8c5a5`): `SEAL_RULES` keyed by `rule_version` in
  `src/data/holdout_partition.py` (v1 default; Option A one-year holdout, no
  prior-exposure cap, 7 in-band years, 48 IC months); `read_seal` refuses an
  unregistered rule; the seal script gains `--rule-version` and
  `--calendar-source`; the seal record declares `calendar_source`, which
  `Snapshot`, `snapshot_support` (both callers), the build manifest, and the
  census read; `derive_readiness` takes the seal rule and publishes its
  thresholds; the census markdown header states the rule and calendar source.
  Tests: `test_option_a_seal_rule_seals_one_year_without_the_prior_exposure_cap`,
  `test_a_seal_with_an_unknown_rule_version_is_refused`, and
  `test_option_a_readiness_thresholds_follow_the_seal_rule`.
- Run on `real_v1`: seal under Option A (holdout 2019-07-31 to 2020-07-31,
  prospective SHA-256 `93ce6e5a…9882`); `calendar` 8,438 rows; `splits`,
  `eod`, and `dividends` 815 `retrieved` and 4 `unavailable:missing_symbol`
  each; `verify` `retrieval_complete = true`, no hash mismatch, no stale split
  evidence, no token leak; two discovery `eod` partitions quarantined. Build:
  663 intervals resolved, 83 episodes refused a panel (80
  `in_span_step_mismatch`). Terminal: 47 candidates, 27 `unresolved` and 20
  `deferred_holdout`; no local source holds deal terms (the cross-stream
  integration tree holds Form 25 identity targets), so none is curated.
- Census (code `eb8c5a5`, JSON SHA-256 `5015a1d8…5c5c`): readiness `blocked`
  on R-CENSUS-1 (6.92 in-band years), R-CENSUS-2 (20 windows, excluded
  0.384), R-CENSUS-8 (32 IC months), and R-CENSUS-9 (unpriced 0.330), with
  the R-CENSUS-7 caveat; `vp2_revisit_required = true`. The R-CENSUS-9
  numerator is 262,175 member-days: 177,177 `entry_unusable_upper_bound`
  (143 entries times 1,239 rows), 83,718 `no_discovery_panel`, 1,239
  `post_last_bar_deferred_holdout`, and 41 others. The in-span refusals carry
  1,548 undeclared steps among 1,598 failing pairs, 1,358 of them with
  residual in `(1e-3, 1e-2]`, consistent with dividends that the vendor
  applied to `adjusted_close` but omitted from the 217 empty dividend tables.
- A first census run on uncommitted code carried `code_commit = 682e01f`; the
  build, terminal, and census reran after the code commit, and the public
  JSON differs only in `code_commit`.
- Not changed: every cap other than the two Option A minima. Raising the
  R-CENSUS-2 or R-CENSUS-9 caps to reach `ready` is owner decision O-7.
- Ablation: the unknown-rule refusal in `read_seal` is necessary (without it
  the census raises an untyped `KeyError` and the refusal test fails); a
  `date.max` sentinel for the Option A cap removes two `is None` branches
  with identical readiness but publishes a fictitious `9999-12-31` cap, so
  `None` stays.
- Verification: see `coord/reports/m4_7a3_universe_and_census_impl.md`.

## 2026-09-26 - M4.7a-3 owner-authorized local private data run

- Authorization (O-4, a-3): the coordinator's GENERAL_EXEC dispatch of
  2026-09-26 (card `coord/v8_review_20260923/card_m4_7a3_universe_and_census.md`,
  task `m4_7a3-universe-and-census-a1`) relays the owner's explicit run
  authorization for the a-3 retrieval, build, curation, and census on the
  locally stored EODHD acquisitions. Scope: offline reads of existing local
  files; no network call, no vendor token, no new vendor request. The seal
  invocation for snapshot `real_v1` passed this entry as its
  `--authorization-reference`.
- Provenance: membership from the local components response of acquisition
  `snapshot_20260807T002458Z` (SHA-256 `42404317…2b56` of the gzip file);
  symbol lists from the same acquisition; EOD, split, and dividend responses
  from acquisition `snapshot_20260808T005805Z` (ledger run
  `run_fcc24d677349eb755692f02f`, 815 codes, cutoff 2026-08-07). The private
  adapter `build_local_eodhd_snapshot.py` (SHA-256 `6b7047a5…835d`, kept
  outside the repository because T-STRUCT-1 confines `urllib.error` imports to
  the retrieval module) calls `data.eodhd_retrieval.main(..., transport=...)`
  under the placeholder token `local_offline_token`.
- Executed: `components` (818 entries, `components_retrieved_utc_date`
  2026-08-07 through the module's `clock` seam, the local response's
  acquisition date) and `symbols` (18,184 listed and 32,555 delisted rows).
  Manifest SHA-256 `34af1cba…de0c`; the token-leak byte scan finds no match.
  A second clean build reproduces every manifest file hash and the refusal.
- Stop: the seal script refuses `holdout_overlaps_prior_exposure`
  (`holdout_end 2029-07-31 is after 2014-01-01`), a plan 7.2 a-3 stop
  condition that goes to owner decision O-3. The raw month-end count first
  enters the band `[470, 530]` at 2019-07-31 (470) and stays in band through
  2026-07-31 (504); tolerant and strict `coverage_start` are both 2019-07-31.
  Entry outcomes: 675 retained and 143 `entry_missing_field` (every one lacks
  `StartDate`; `EndDate` 2008-09-16 to 2023-12-18). Counting those 143 as
  members since inception, an upper bound, moves `coverage_start` to
  2011-12-31 and `holdout_end` to 2021-12-31, still after 2014-01-01, so no
  reading of this response satisfies the seal rule.
- Not run: `calendar`, `splits`, `eod`, `dividends`, `verify`, the universe
  build, terminal tooling, and the census, because each downstream command
  refuses `holdout_seal_missing` without a seal. No seal, census, or readiness
  file exists, so none is committed.
- Private snapshot state: `<private_data_root>/sp500_pit_real_v1` holds the
  manifest, membership, symbols, raw components and symbol responses, and the
  retrieval log; a-3 resumes from this manifest after the owner acts.
- Report: `coord/reports/m4_7a3_universe_and_census_impl.md`.

## 2026-09-26 - M4.7b-1 attempt 3: lazy trials file and complete pre-inference output preservation

- Source: `/private/tmp/m47b1_remediation_task_a3.md`, remediating the Round 2
  independent audit of `d1f79e1` (AUDIT2-M47B1-A2-001 MATERIAL P1; A2-003
  ADVISORY).
- A2-001: attempt 2 protected prior outputs only through `check_registration`;
  a stop in `bind_snapshot`, `load_member_panels`, or `recompute_support`
  still truncated the prior trials JSONL and rewrote the sidecar and report.
  `_Trials` now truncates its JSONL on the first `add`, and `run_rerun` returns
  the sidecar with `outputs_written = False` and writes no file whenever a
  `RunnerStop` precedes the first trial record. A stop after the first record
  writes the retained trials, sidecar, and report as before.
- Simplification: the lazy file makes the attempt 2 two-`try` split redundant;
  one `try` and one `not trials.records` branch replace it.
- Tests: `test_pre_run_refusals_leave_prior_outputs_byte_identical` is
  parametrized over `registration_hash_mismatch`, `registration_invalid`
  (`check_registration` and `bind_snapshot`), `derived_artifact_stale`, and
  `census_runner_inconsistency:schedule_digest`, each against a seeded
  231-record prior bundle; `test_trials_file_is_untouched_until_the_first_record`
  is new. Four tests that asserted an empty JSONL or a written report after a
  pre-inference stop now assert that nothing is written.
- Reverting the lazy truncation alone fails 11 tests; removing the
  `not trials.records` branch alone fails 10.
- A2-003: the implementation report records book halves as implemented per
  plan 4.4 and 6.8, and the chained display equity curve and the
  interior-missing-bar versus zero-volume attribution of
  `coverage_loss_beyond_estimate_f` as deferred non-blocking diagnostics.
- Verification: runner suite 58 passed; governance 21 passed; full suite
  3,047 passed and 2 skipped; `ruff` and `git diff --check` clean.

## 2026-09-26 - M4.7b-1 attempt 2: prior outputs survive pre-run refusals, typed benchmark failure, book halves

- Source: `/private/tmp/m47b1_remediation_task.md`, remediating the dual
  audit of `6dea917` (AUDIT1-M47B1-001 MATERIAL; 002 and 003 ADVISORY).
- 001: `run_rerun` checks the registration hash, parses the registration, and
  runs `check_registration` before opening any output file. A refusal there
  writes nothing (`outputs_written = False`, stop printed by the CLI, exit 3),
  so a wrong `--registration-sha256` no longer truncates a prior 231-record
  trials JSONL; the seeded prior JSONL, sidecar, and report stay
  byte-identical.
- 002: `render_report` renders a failed equal-weight benchmark as its typed
  status with `undefined` metrics instead of raising `KeyError`.
- 003: `book_halves` splits each book's daily net returns at the factor's IC
  `boundary_reset_date` (returns dated on or before the boundary reset form
  the first half) and records rows, mean, annualized volatility, and
  `return_test_statistics` per half, with typed undefined statuses.
- Each new test fails when its fix is reverted alone.
- Verification: runner suite 54 passed; governance 21 passed; full
  suite 3,043 passed and 2 skipped; `ruff` and `git diff --check` clean.

## 2026-09-26 - M4.7b-1 runner integration on the synthetic fixture universe

- Source: `/private/tmp/m47b1_runner_task.md`, plan Revision 11 (SHA-256
  `6541db93...`) sections 4, 6, 7.3, and Appendices A, B, C, E. Base
  `de3172b` (main after PR #265). Report
  `coord/reports/m4_7b1_runner_integration_impl.md`.
- `research/m4_7_sp500_pit_rerun.py` gains the runner. `check_registration`
  compares the fixed Appendix C blocks with `REGISTERED` and range-checks the
  owner values (O-1 costs, O-6 objectives, O-3 choice). `bind_snapshot`
  checks, before any panel is read: the registration hashes of the manifest,
  interval CSV, security master, interval results, engine events, both seals,
  and the census JSON; `discovery_inputs_sha256`; the terminal binding; the
  inventory and panel hashes; `census/segments.json` against
  `census/gap_windows.json`; `max_reset_to_reset_rows`; the holdout seal; and
  `panel_split_table_present` (C64). The schedule is then recomputed from the
  loaded panels' missing-value pattern and compared by digest.
- Families: Family A on unmasked panels masked by `S_mask`; Family B on field
  panels masked before every cross-sectional operator; composites fitted on
  the terminal-aware labels keyed by `r - 1` with
  `forward_holding_periods = max_reset_to_reset_rows`. Books run as one
  bounded engine call per valid segment on member-only frames; SPY enters only
  as `benchmark_prices`. The IC test, BY within each family and over the
  union of 69, halves, MDE, `coverage_loss_f` with the warm-up bound, four
  CPCV/PBO families, DSR, IID haircuts, excluded-event exposure, and the gate
  feed the report, sidecar, and trials JSONL.
- Class I reasons stop the run as `stopped_before_inference` with the
  trials written so far retained; Class II errors keep the trial `failed` at
  `p = 1`. New Class I code `registration_invalid:<field>` for protocol
  departures that are not family-size mismatches.
- Supporting seams: `snapshot_support` in `research/m4_7_common_support.py`
  (shared by the census writer and the runner) and
  `post_join_warmup_estimate` in `research/m4_7_coverage_census.py`; existing
  outputs unchanged.
- Fixture universe `tests/fixtures/m4_7/runner_scenario.py`: 104 anchors and
  every case the b-1 acceptance row and T-SUP-5 name, on a weekly calendar so
  the warm-up and 68 IC months fit in 591 rows. The first draft on a
  1,980-row business-day calendar took 454 s per run (long-only provenance
  validation dominated); the weekly calendar with one merged window takes
  about 125 s.
- Measured on the fixture: zero Class I stops; all 42 Family A trials
  `evaluated`; warm-up bound satisfied; outcome `extend_first`
  (`power_status = inadequate`); census readiness `blocked` by R-CENSUS-5
  alone.
- Ablation: 8 simplification attempts (5 kept, including the removal of a
  Family A count check the family summary already enforces), 16 guard checks
  (15 necessary; 4 needed new witness tests because another check masked
  them).
- Verification: runner suite 50 passed; existing M4.7 suites 100 passed;
  full suite 3,039 passed and 2 skipped; `ruff` and `git diff --check` clean.

## 2026-09-26 - M4.7a-2 attempt 2: consideration fields, projection binding, and census robustness

- Source: `/private/tmp/m47a2_remediation_task.md`, remediating the dual audit
  of candidate `eb139b2` (AUDIT1-M47A2-M1, M2, A1; AUDIT2 A2-01, A2-04, A2-05,
  A2-06, A2-09 (b) and (d)).
- M1 / A2-04: `validate` dispatches the terminal return strictly by
  consideration type (cash `c / P_ref - 1`, stock `r * P_acq(V) / P_ref - 1`,
  mixed `(c + r * P_acq(V)) / P_ref - 1`, worthless `-1`). A populated field
  the type's formula does not use (cash on a stock or worthless row; a ratio
  or acquirer on a cash or worthless row) is refused
  `evidence_incomplete:contradictory_consideration_fields`; mixed requires a
  positive cash and a positive stock component. The audit witness (stock,
  cash 10, `r = 0.5`, `P_acq = 100`, `P_ref = 45`) is now refused instead of
  accepted at `0.3333`.
- M2 / A2-01: the validation report records `curated_evidence_sha256`;
  `project` writes the table as a `# validation_report_sha256: <hash>` line
  over the seven engine fields; `require_current_terminal` refuses
  `derived_artifact_stale:terminal_validation_evidence_mismatch` when the
  curated evidence changed after validation and
  `derived_artifact_stale:terminal_events_engine_mismatch` unless the engine
  table's bytes equal the projection of the current report. Support and
  census call it before any mask or metric.
- A2-05: the acquirer split check indexes `V` only for stock and mixed rows,
  where `V <= S`; a cash or worthless deal completing after the calendar end
  validates with its lag.
- A1 / A2-09 (d): a zero 20-bar median turnover on either side of a split
  makes `ell` undefined; such rows are counted under
  `rows_undefined_zero_median_turnover` and stay out of the median, tail
  share, and sufficiency count.
- A2-09 (b): in-band years count month-ends inclusively, so 192 month-ends
  read 16.0 years.
- A2-06: an asymmetric witness (three `+ln 1.0009` steps, then one reverse)
  is written at the last-bar anchor (`0.001799`) where a first-bar anchor
  gives `0.002699`.
- Each new test was checked against its regression: first-bar anchoring,
  stock arithmetic using cash, removing either binding check, an unguarded
  `log(0)`, and a `days / 365.25` year count each fail a new test.
- Verification: targeted M4.7 suites 130 passed; governance constitution 21
  passed; full suite 2,989 passed and 2 skipped; `ruff check . --exclude .venv`
  and `git diff --check` clean.

## 2026-09-25 - M4.7a-2 seal script, universe build, terminal tooling, support wiring, and coverage census

- Source: `coord/v8_review_20260923/card_m4_7a2_universe_and_census.md`, plan
  Revision 11 (SHA-256 `6541db93...`) sections 1.5, 1.6, 2, 3, 4.1, 4.2, 5, 7.2
  a-2, and Appendices A, B, D, E. Base `76a0e43` (main after PR #264).
- New modules: `research/m4_7_holdout_seal.py` (seal script over
  `write_prospective_seal`, input verification, `confirmed_seal_bytes`),
  `research/m4_7_universe_build.py` (E1-E6, per-interval E2 before code-level
  rules, calendar-row boundaries checked against the M4.4 mask, exclusive exit
  classes, episode attribution, the last-bar, in-span, cumulative, and
  gap-dated checks, B_D and S_D, panels, inventory, `read_bar_dates`),
  `research/m4_7_terminal_evidence.py` (`template`, `validate`, `project`),
  the snapshot wiring `write_support_files` in `research/m4_7_common_support.py`,
  and `research/m4_7_coverage_census.py` (metrics, R-CENSUS-1..10, VP-1 and
  VP-2 diagnostics, power projection, public and private outputs, seal
  confirmation).
- `data.holdout_partition.classify_membership_entries` now types every raw
  entry; `parse_membership_entries` and the universe build both call it, so the
  seal and the build apply one entry rule (C75). The a-1 tests are unchanged
  and pass.
- Test design: every a-2 snapshot is written by the merged retrieval module
  from a fake vendor (`tests/m4_7_snapshot_support.py`), so the suites read the
  real Appendix A layout, manifest roles, and hashes. The committed
  end-to-end fixture `tests/fixtures/m4_7/e2e_scenario.py` flows from
  components JSON to a confirmed seal in about two seconds and runs every
  valid segment through the long-only, long-short, and equal-weight books with
  zero refusals.
- Bug found during testing: the read recorder first mapped a `Path` source to
  its `.name`, so nested reads were attributed to bare file names; it now
  resolves the full path, and the recorder checks of T-UNI-6, T-UNI-15(g),
  T-TERM-11, and T-SEAL-3 run on the corrected paths. Its patches now live in
  a private `MonkeyPatch.context()` so they no longer undo the test's own
  environment patches.
- Interpretation recorded for review: E3 fires when two differently named
  entries hold bars of one E1 episode in their own spans; this is the reading
  under which T-UNI-3, T-UNI-8 (d), (e), (f), and T-UNI-16 (c) all hold.
- Ablation: 14 guard removals were each run against targeted tests; 12 failed
  on the first run, and the two without a witness (the census's build-manifest
  staleness check and the step 5 round-trip oracle) received witness tests
  that fail when the guard is removed. Kept simplifications: the unreachable
  `retrieved_no_sidecar` subreason, a constant integrity check, the separate
  read-only support reader (folded into `write_support_files`), and a
  one-line seal-writer wrapper. Restored: dropping date parsing from
  `read_engine_events` failed a test.
- Verification on the committed head: `pytest` 2,983 passed and 2 skipped;
  `tests/test_governance_constitution.py` 21 passed; `ruff check . --exclude
  .venv` and `git diff --check` clean. Report:
  `coord/reports/m4_7a2_universe_and_census_impl.md`.

## 2026-09-25 - M4.7a-1 repair a2: request windows, token container, transport and code guards

- Source: `coord/v8_review_20260923/card_m4_7a1_repair_a2.md`, remediating the
  dual audit of candidate `ed08d6c` (M47A1-A1-M1, A-1, A-2, A-3, A-5).
- M47A1-A1-M1: `cmd_all` passes `--refresh` to each table. An entry whose
  recorded `request_window` differs from the invocation's window is open, and
  `verify` lists it as `<status>:request_window_mismatch`, so an extended
  window is retrieved or reported incomplete. The audit capsule (`all --to
  2004-06-30 --refresh` after a retrieval through 2004-03-01) now makes 12
  requests and ends every code's sidecar on 2004-06-30. The calendar records
  its window, and `eod` refuses `calendar_window_insufficient` when that
  window does not cover the requested one, because bars beyond it would skip
  the on-calendar scale check.
- A-1: `Session` holds `request` and `contains_token` closures that `main`
  builds over the token; no dataclass field holds it.
- A-2: `_request` ends with `except Exception`, mapping `IncompleteRead`,
  `InvalidURL`, and other non-`OSError` failures to a retried
  `provider_error`, still raised after the handlers close.
- A-3: codes must match `^[A-Za-z0-9][A-Za-z0-9._-]*$`. A failing vendor code
  becomes the terminal `unavailable:invalid_code` with no request and no file;
  a failing curated line, `--index`, or `--benchmark` refuses `invalid_code`
  before any request.
- A-5: Claim 1 of `claims_m47a1.md` now states T-STRUCT-1's scope and limits.
- Ablation: eight new guards each fail a targeted test when removed; the
  first run showed `all --refresh` untested at an unchanged window, and a test
  was added. An equality check before rewriting an invalid-code entry was
  removed as redundant.

## 2026-09-25 - M4.7a-1 retrieval and partition on a fake transport

- Source: `coord/v8_review_20260923/card_m4_7a1_retrieval_and_partition.md`
  under plan Revision 11 sections 1.3, 1.4, 1.5, and 7.2 (a-1). Baseline
  `2c07ee4`. Every test drives the CLI through the injected transport; an
  autouse fixture makes any real `urlopen` fail the test. No vendor file,
  token, or private data was used.
- `src/data/eodhd_retrieval.py` is the one module with network-capable
  imports (`urllib.request`, `urllib.error`); T-STRUCT-1 walks the AST of every
  module under `src`, `research`, and `scripts` and pins that allowlist. The
  token is read once in `main`; `_request` raises `RetrievalTransportError`
  after the `except` blocks close, so neither `__cause__` nor `__context__`
  holds the `urllib` exception, and the message and 404 body have the raw,
  `quote`, `quote(safe="")`, and `quote_plus` forms redacted. A test token
  with `/`, space, `+`, `=`, and `&` makes the four forms distinct.
- Manifest: one entry per `<table>/<CODE>.US` with the status, partition
  statuses, role-keyed `authorized_files`, `provider_error_history`, and the
  eod split-evidence pair; the per-code manifest replace is the only commit
  point, and attempt files carry a microsecond UTC stamp. A stamp that would
  reuse a committed path refuses. An entry is open when its status is not
  terminal, any authorized file fails its hash, or (eod) its split evidence is
  stale, so a plain resumed command repairs tampering and staleness.
- Scale check: consecutive bars whose dates lie in the calendar file, compared
  only when at most 20 calendar rows lie between them; a step above 15
  percent needs a discovery split row within 5 calendar rows of the later bar.
- `src/data/holdout_partition.py` derives the prospective seal from the
  membership file (hash-verified through the manifest) and
  `components_retrieved_utc_date`. Interpretation recorded for review:
  `m*` itself must be in band; the plan's "later month-ends" read literally
  would let an out-of-band month open the window.
- Additions beyond the plan's vocabulary: `split_evidence_basis =
  split_evidence_quarantined` for a quarantined discovery split partition
  (a null basis failed open in ablation), and the refusals `data_dir_missing`,
  `snapshot_id_invalid`, `manifest_missing`, and `coverage_start_undefined`.
- Ablation: 17 guard removals each fail a targeted test and stay; the
  log-line re-sanitize (log records carry only public URLs and typed fields),
  a duplicate request-list computation, and a pre-refusal manifest commit
  were removed. A 1,000-code fake-transport probe spent 34.4 s of local time
  across splits, eod, and dividends plus 1.8 s in verify, with a 2.6 MB
  compact manifest.
- Tests: 68 new retrieval and seal tests plus T-STRUCT-1. The full suite runs
  2,875 passed, 2 skipped, and 1 failed: the handoff-lag test reads `HEAD~1`,
  which is `49eacdd` in the uncommitted tree; against the post-commit parent
  `2c07ee4` its helper measures lag 0.

## 2026-09-25 - Process Correction: Deferred Tab Closure And Extended Background Wait Durations

- **Incident & Correction**: The owner identified two coordination process failures:
  1. Premature tab/pane closure: Closing tabs or panes immediately upon stage or round completion prevents owner inspection of outputs and logs between rounds. The sole permitted time to close tabs/panes is when the next round actually starts, and only closing those confirmed no longer needed from the prior round.
  2. Overly frequent background checks: Checking background tasks too quickly causes unnecessary churn. Background checks must lean towards longer wait intervals: if a task is expected to take 5 minutes, wait 10 minutes; if 10 minutes, wait 15–20 minutes. General execution and review tasks are typically 10 minutes or more.
- **Durable Rule**:
  - Tab lifecycle: Never close completed worker, reviewer, or QA tabs at the end of a round. Leave them open and intact for owner visibility until the subsequent round launches, at which point prior-round resources confirmed unneeded are retired.
  - Wait duration scaling: Schedule background waits with substantial margin ($2\times$ estimated runtime for short tasks; 15–20 minutes for tasks estimated at $\sim 10$ minutes). Avoid short polling intervals.
- **Owning Documents**: Rules recorded in `docs/codex_long_running_controller.md` under Process Failures and Waiting And Follow-Up.

## 2026-09-25 - M4.7a-0 statistical and portfolio core on golden fixtures

- Source: `coord/v8_review_20260923/card_m4_7a0_engine_labels_and_wrapper.md`
  under plan Revision 11 section 7.2 (a-0). Baseline `49eacdd`. Synthetic
  fixtures only; no vendor file, snapshot, or network access.
- Engines: `_prepare_terminal_events` accepts the frozen
  `ACCEPTED_TERMINAL_BASES` (cash, stock, and mixed completion-date labels)
  and refuses every other string with `terminal_events_invalid`. Both result
  types record `terminal_settlement_contract:
  prior_observed_close_to_consideration_at_completion_date_row_v2` and
  `terminal_basis_counts` (zero for absent labels); event-free calls omit
  both. Settlement arithmetic is unchanged. `resolve_pit_universe_mask` wraps
  `_prepare_terminal_events` and `_resolve_pit_universe` with no added logic.
- Factors: `calculate_52_week_high_proximity`, `calculate_rolling_market_beta`
  (ddof=1, full window, zero market variance undefined), and
  `calculate_amihud_illiquidity` (zero or missing dollar volume makes the term
  missing); `research/m4_7_family_a.py` freezes IDs, parameters, directions,
  and `warmup_rows_f = (252, 251, 21, 252, 252, 63)`.
- Statistics: `newey_west_long_run_variance` now carries the Bartlett
  arithmetic that `newey_west_mean_tstat` calls; a constant series returns
  undefined because mean subtraction of 0.05 left a 2.4e-34 positive residue.
  `mde_from_long_run_variance` reproduces `MDE_f = 0.0331007` and
  `MDE_single = 0.0245945`. `summarize_multiple_testing` gains `family_sizes`
  and `statistic_key`; its default path produced byte-identical JSON against
  the `49eacdd` implementation on an 11-record inventory.
- Support core: `research/m4_7_common_support.py` computes `H(a)` from the
  runs of the engine-resolved mask, `G_base`, gap windows (clipped to
  `[D0, D_last]`), terminal-reset peeling, segments, `max_reset_to_reset_rows`,
  `T_IC` with typed exclusions, terminal-aware labels keyed by `t = r - 1`, and
  typed monthly Rank IC. The Round 2 counterexample peels to a segment ending
  2024-05-14 and both engines plus the equal-weight benchmark complete there
  and refuse `execution_price_invalid` at 2024-05-15.
- Ablation: peeling runs one pass in date order; a 400-fixture fuzz matched
  the literal repeat-until-stable loop 400/400, and the merge after peeling
  never fired (removed). Eight guards were disabled one at a time; seven fail
  a targeted test, and the Amihud zero-volume guard is behaviorally redundant
  under pandas' rolling inf handling and stays to state the R6 rule.
- `docs/current_handoff.md` restores the PR #180/#181 checkpoint sentence that
  `test_cca1_correction_checkpoint_is_consistent_across_active_sources` pins.

## 2026-09-24 - AUDIT-M4-01 and AUDIT-M4-02 repair

- Source: the M4.2–M4.4 pre-flight audit on `770cfe5`
  (`coord/reports/v8_review_20260923/audit_preflight_m42_m44_opus.md`), two
  MATERIAL findings that blocked M4.7 step 7.
- AUDIT-M4-01: `research/real_data_multifactor_diagnostic.py` no longer wraps
  either CPCV call in `except ValueError`. `_purged_cpcv_summary` refuses
  non-finite strategy returns, then calls
  `features.cross_validation.cpcv_geometry_unavailable_reason`. A short sample
  yields `status: unavailable` with `insufficient_rows_for_split_count` or
  `insufficient_training_rows_after_purge_and_embargo`; available summaries
  carry `status: available`. Invalid parameters, non-finite returns, and any
  other CPCV `ValueError` propagate. The report renders the long-only CPCV
  section and the long-short CPCV line in both states, with the typed reason
  and the configured horizon and embargo in place of the hardcoded 21-bar and
  5-bar text.
- `combinatorial_purged_cross_validation_pbo` uses the same geometry function,
  so the runner check and the estimator share one refusal rule. Parameter
  validation moved into `_validate_cpcv_parameters` and now runs before the
  row-count check; boolean `n_test_splits` is refused.
- AUDIT-M4-02: `_finite_series` in `src/features/diagnostics.py` raises
  `ValueError` with the non-finite count instead of dropping NaN and Inf.
  `deflated_sharpe_ratio` and `newey_west_mean_tstat` therefore refuse gapped
  series. `information_coefficient_summary` keeps its documented missing-date
  drop before it calls the Newey-West statistic; `return_test_statistics`
  already returns `nonfinite_observations` before its call.
- Tests: geometry reasons, parameter-before-geometry ordering, and estimator
  refusal messages in `tests/test_cross_validation.py`; NaN, +Inf, -Inf, the
  audit's every-third-NaN probe, and nullable `Float64` refusals in
  `tests/test_diagnostics.py`; both-book typed refusal in report and sidecar,
  propagation of a synthetic CPCV error and an invalid embargo, and
  non-finite refusal ahead of geometry in
  `tests/test_real_data_multifactor_diagnostic.py`.

## 2026-09-23 - Owner-delegated decisions executed

- Pushed annotated tag `track-a-legacy-final` (object `ef13f62`, target
  `8fa0055`) after confirming no local or remote tag had that name.
- Moved five EFR project notes into `Codex/Standards/archive/efr_track_a_notes/`
  and verified their SHA-256 hashes match before and after the move. Wrote
  `project-notes/efr/efr_coordinator_bootstrap.md` (repository path, V8.0
  policy files, resume order, and the owner's existing Pi launch flags).
- Corrected `Codex/Standards/archive/README.md`, which named the V6 directory as
  the live policy, to name `coordination-standard/`.
- Quoted the owner's `AUTHORITY.md` approval on PR #257.
- Recorded the credential convention in the M4.7 data step and refreshed the
  handoff blockers and next action.

## 2026-09-23 - PR #259 remediation of REVIEW findings PR259-A1-01 to A1-03

- The REVIEW seat (GPT-6 Astra, report
  `coord/reports/v8_review_20260923/pr259/review_pr259_gpt6astra_a1.md`)
  returned two MATERIAL findings and one ADVISORY finding on `c9ea8ce`. The
  branch was rebased onto the remediated #258 head.
- A1-01: `tests/test_ledger_track_b_v7_design.py` is restored byte-for-byte
  from `8fa0055`. Its 14 cases check the retained Track B v7 design evidence and
  pass without the retired packages. The earlier glob deletion of
  `tests/test_ledger_*.py` had removed it.
- A1-02: README and the roadmap backlog row now say that JSONL trial records
  carry sample hash, specification, statistics, and status. The run's code
  commit appears once per run in the experiment log and report. The missing
  per-attempt commit binding is listed as open.
- A1-03: counts are measured from the fixed tree (below). The orphaned helper
  `tests/ledger_cross_product.py`, which had no consumer after its tests left,
  is removed with them.

## 2026-09-23 - Track A legacy code retirement

- Branch `claude/retire-track-a-code` stacks on `claude/diagnostic-corrections`.
- Dependency proof: an AST import scan finds zero imports of `campaign`,
  `ledger`, or `pit_manifest_validator_v1` from `src` (outside those packages),
  `research`, `scripts`, or `lean`. Two test files mix legacy and active imports.
- Removed:
  - `src/campaign` (21 files), `src/pit_manifest_validator_v1` (5 files), and
    `src/ledger/__init__.py`, `runtime.py`, and `schema_registry.py`;
  - 44 test and support files (39 test modules, 5 support modules). Forty-two
    import retired packages. `tests/test_campaign_import_boundaries.py` inspects
    the retired campaign sources by AST, and `tests/ledger_cross_product.py`
    served only the removed ledger tests;
  - seven code-bound Track A tests and two orphaned helpers from
    `tests/test_project_structure.py`;
  - seven legacy tests from `tests/test_ablation_defensive_boundaries.py`;
  - the ledger `package-data` entry in `pyproject.toml`.
- In total, 15,226 source lines and 21,460 test lines are removed, and 71 test
  lines are added, across 73 deleted, 11 modified, and 1 added files. The
  removed test cases number 1,675.
- Kept: `src/ledger/schemas/` (10 frozen releases in 20 files, bound by eight
  structure tests), `tests/test_ledger_track_b_v7_design.py`, every fixture
  under `tests/fixtures/` (frozen public manifests hash-reference most of them;
  `tests/test_demo_split_proof.py` uses the split golden), and all contract
  documents.
- The two CI-workflow conformance tests moved verbatim to
  `tests/test_ci_workflow.py`; only the function name drops "campaign". The CI
  comment now reads "Repository tests use committed synthetic fixtures only";
  the pinned phrases still hold.
- The isolated build succeeds, and the wheel's top-level packages are backtest,
  data, features, reporting, risk, strategies, and utils. `docs/repo_map.md` is
  regenerated.

## 2026-09-23 - Diagnostic corrections from the strategic audit

- Branch `claude/diagnostic-corrections` is based on main after PR #257
  (`5c5fd0c`) and implements the owner-adopted corrections that have a consumer
  now.
- F1: the M4.5 post-trade reconciliation uses `math.isclose` with a 1e-12
  relative tolerance, the same relative tolerance as the pre-trade check. The
  absolute floors differ: the pre-trade check keeps `abs_tol=1e-12`, and the
  post-trade check keeps its $0.000001 (`abs_tol=1e-6`) floor (PR258-A1-01).
  At about $1B a ten-ULP rounding gap reconciles; below $1M the absolute
  limit is unchanged. The refusal message now names post-cost equity. The two
  tests that pinned absolute refusal at 2^30 became a two-regime predicate
  contract plus an engine-level wiring test. Reintroducing the original M45-R1
  buffer-aliasing defect still fails all 11 all-buy regressions.
- The regenerated capacity report restores the $1B synthetic long-short
  throttle endpoint: 62 successes, 34 refusals, and 38 negative net returns.
  Books with fewer than 21 measured daily returns report Sharpe as unavailable,
  replacing annualized values near 25 on the 14-close hand panel. The
  append-only attempts log grows by one run to 2.59 MB.
- F4: the real-data runner reports excess over the benchmark and over a
  zero-cost daily-rebalanced equal-weight cohort, tracking error, long-short PBO
  and CPCV, and the run's Git commit and tracked-change state. Code identity is
  recorded per run so semantic trial IDs stay stable. The committed real-data
  report keeps its PR #249 bytes until an authorized local-data run.
- OPUS-20: the timing contract gains an M4.6 section, and the M4.5 section
  states the relative reconciliation rule.
- F2 (spread floor) and F3 (changing-universe style attribution) wait for M4.8,
  their first real-data consumer.

## 2026-09-23 - PR #257 remediation of REVIEW findings PR257-A2-01 and A2-02

- The REVIEW seat (GPT-6 Astra, report
  `coord/reports/v8_review_20260923/pr257/review_pr257_gpt6astra_a2.md`)
  returned one MATERIAL and one ADVISORY finding on `7e4f5c5`.
- A2-01 (process failure, P1 class): the a1 PR description and FIXER report
  stated that `test_authority_record_fields_and_quotes` asserts
  whitespace-normalized equality with the source commits. The test checked
  structure only; the equality had been verified once by hand. Replacing
  "zero open MATERIAL" with "one open MATERIAL" in `AUTHORITY.md` passed every
  governance test.
- Fix: `SOURCE_GRANTS` pins each grant's source commit, file, and text.
  `test_authority_record_fields_and_quotes` now requires each quote to equal its
  pinned text (case-sensitive, whitespace collapsed) and each `Source` field to
  name the pinned commit. `test_pinned_grant_text_matches_its_source_commit`
  reads `git show <commit>:AGENTS.md` and requires the pinned text in it.
  `test_grant_quote_check_rejects_a_substantive_mutation` plants three
  mutations (a changed word, a changed clause, a changed letter case) and
  requires each to fail the check.
- Rule applied from this incident: a published claim that a test checks a
  property names the test and a mutation that the test rejects.
- A2-02: the handoff's Next Safe Action names PR #256 as merged and PR #257 as
  the active review, followed by PR #258, PR #259, and PR #260.

## 2026-09-23 - PR #257 remediation of REVIEW findings PR257-A1-01 to A1-05

- The REVIEW seat (GPT-6 Astra, report
  `coord/reports/v8_review_20260923/pr257/review_pr257_gpt6astra_a1.md`)
  returned four MATERIAL findings and one ADVISORY finding on `cb3d7e3`. The
  branch was rebased onto main after PR #256 (`ad159c0`) with an unchanged tree.
- A1-01: each `AUTHORITY.md` grant now quotes its source sentences verbatim
  (verified against `e2476a2` and `8dbba99` after whitespace normalization).
  `Scope` and `Expiry` are labeled owner-approved interpretations. The decision
  log, this log, and the PR description no longer call the adapted record
  verbatim.
- A1-02: `AGENTS.md` restores "Never store secrets or raw private data in the
  repo" and states that it covers untracked and ignored files; R11 keeps the
  publication rules.
- A1-03: the freshness test resolves the handoff's baseline SHA in the base's
  first-parent history and counts squash-merge subjects after it, refusing an
  absent checkpoint. Cases cover a skipped PR number, out-of-order numbers,
  stacked feature commits, and a future checkpoint. CI checks out full history
  (`fetch-depth: 0`); the packed history is about 7 MiB.
- A1-04: the grant guard derives eight-word runs from the current grant quotes
  plus the historical phrases. Tests copy each current grant, each historical
  phrase, and a partial run into every agent-maintained file in memory, and
  each copy is detected. The docstring states the guard's finite textual scope.
- A1-05: the process-failure table cites `21d9d27` as the first recording of the
  live-availability rule and `9798ba4` as its move to the controller.

## 2026-09-23 - Governance constitution and standing-authority record

- The owner adopted the strategic audit's decisions and directed this
  streamlining. Branch `claude/governance-constitution` was rebased onto main
  after PR #256 merged.
- `AGENTS.md` shrinks from 283 to 192 lines. Invariants R1–R12 replace five
  restatements of the non-deferrable list across `AGENTS.md`, the North Star,
  and the roadmap. Every test-pinned authority phrase, section, marker, and
  resume-order path remains.
- The two standing grants moved to the new `AUTHORITY.md`, which quotes each
  one verbatim from its source commit (`e2476a2`, `8dbba99`) and adds labeled
  scope and expiry interpretations. `.github/CODEOWNERS` marks `AUTHORITY.md`,
  `AGENTS.md`, and `.github/` as owner-controlled.
- The controller absorbs the P1 process-failure list with first-recording
  commits. It drops the retired GitHub Code Review compatibility note. Two test
  pins that quoted the retired channel now assert the current rule, and two new
  assertions keep the retired wording out.
- The North Star states the edge thesis, objective and hurdle, and kill
  criteria. The roadmap records M4.0 through M4.6 as merged, defines M4.7 with
  its decision gate, aligns the privacy bullet with the written data terms, and
  adds backlog rows for real-data evidence freshness and delisting terminal
  evidence.
- The handoff moves to main after PR #256. `tests/test_governance_constitution.py`
  checks the constitution cap and R1–R12 labels, the standing-grant record, the
  North Star sections, and handoff freshness in merge distance along the base's
  first-parent history. CI checks out full history for that test.

## 2026-09-23 - Coordination standard V8.0 path

- The owner released coordination standard V8.0 in
  `Codex/Standards/coordination-standard/`. Its live policy is three files:
  `coordinator.md`, `routing_table.json`, and `model_bindings.json`.
  `Codex/Standards/herdr_pi_coordinator_v7_two_file` is a temporary link to
  that directory for older references.
- `AGENTS.md` Startup And Sources now names the V8.0 directory and all three
  policy files, and its archive reference uses the canonical
  `Codex/Standards/archive/` path. The controller's GitHub Review Lifecycle
  names the same three files.
- Historical log entries and review reports keep their original v7 path
  strings as preserved evidence.
- Producer: Claude Opus 5.5 in Claude Code at owner-selected max effort; the
  V8.0 `GENERAL_EXEC` binding specifies high. Branch `claude/standard-v8-path`
  from `8fa0055`. Merge requires the V8.0 STANDARD minimum gate: one fresh
  independent `REVIEW` seat.

## 2026-09-22 — M46-R1 singular covariance remediation

- Review of `a79d4bd69ff82c354fc5f993bf8758ab6e826c83` identified a P2 material
  numerical mismatch: PSD tolerance accepted tiny negative covariance roundoff,
  while a zero-tolerance quadratic-form check refused a valid hedged portfolio.
- Code candidate `cfec56d016be17937a2496280e2a53d6722a0c0e` aligns aggregate
  factor/active variance acceptance to -1e-14, then clamps each aggregate to zero.
  Signed Euler contributions remain unchanged; the bounded aggregate correction
  and final addition rounding are explicit in the function contract and tests.
- Numerical boundary verification pairs every tolerated PSD boundary with a
  downstream quadratic-form counterexample, including null-space exposure,
  zero total risk, positive specific risk, and material levered negativity.
  The exact reviewer fixture is retained. Five new counterexamples fail before
  repair; the complete final risk suite passes 79 tests. Two initial oracle
  precision errors and their corrected checks remain visible in the evidence.
- Final core lane: 4,215 passed and two inherited precision skips. Diagnostics:
  125 passed. Parsed JUnit IDs establish a disjoint total of 4,340 passes and two
  skips. Ruff, compileall, and both exact 124-book baseline comparisons pass.
- All original 52 negative ablations still fail as expected. Three independent
  removals prove the necessity of the aligned tolerance and the two scalar
  clamps. The intact package and existing volatility-ddof equivalence pass;
  every original production source and archived log hash is verified.
- `coord/reports/m4_6_evidence/remediation_r1/validation.json` records code hashes,
  baseline fingerprints and new QA; the implementation report records the code
  commit and preserved evidence. Independent M46-R1 closure remains pending
  coordinator re-review of the frozen evidence commit.

## 2026-09-22 — M4.6 causal multi-factor risk attribution candidate

- Binding card `738caf5` precedes runtime changes from merged base `b60e109`.
  The producer implements one risk module, optional sidecars in both engines,
  a synthetic all-attempt demo, 70 deterministic tests, and isolated ablation.
- Five winsorized standardized styles plus Market use immediately prior observed
  exposures and actual holdings. OLS/WLS fits require full rank. Gross return
  equals factor plus specific contributions; engine costs reconcile net return.
  Active-risk covariance and residual variance use strictly earlier fits.
- The 62-factor/124-book baseline preserves exact bytes for both the historic
  comparison schema and every M4.5 result field. The latter includes 3,038
  existing fields, raw buffer hashes, ordered axes and dtypes. The historic
  fingerprint remains `5a885b96e7379a83658047d4720d701f504f92838ffae10a76fa267580b61ed4`.
- The synthetic demo retains eight successful negative-net-return books and two
  expected refusals. Maximum one-period reconstruction error is
  `3.469446951953614e-18`. The appended attempt log retains both generated runs.
  All inputs and availability assertions are synthetic.
- Final core QA passes 4,206 tests with two inherited platform precision skips;
  diagnostics passes 125. Their verified disjoint union has 4,331 passes and two
  skips. Ruff, compileall, baseline replay, repo-map checks, and diff checks pass.
  Initial fixture errors and the initial 4,205-pass core run remain in evidence.
- The initial ablation exposes an exact mathematical equivalence: changing
  equal-window historical volatility ddof cancels during cross-sectional
  standardization. The final run records that equivalent result, 52 expected
  negative removals, and a passing intact baseline. Every production source hash
  stays unchanged. The sample-volatility definition remains the declared
  convention; removal of the volatility calculation fails its independent oracle.
- Typed refusals cover enabled terminal-event attribution, missing cross-section
  coverage, rank deficiency, and invalid covariance. Empirical calibration,
  residual correlations, changing regression universes, industry factors and
  geometric linking remain in the roadmap backlog. The implementation report
  and `coord/reports/m4_6_evidence/validation.json` contain producer evidence.
  The frozen candidate transfers write responsibility to the coordinator for
  independent single-seat GPT-6 Astra High Fast review and hosted CI.

## 2026-09-22 — M45-R1 All-Buy Funding Remediation

- Independent review of `fa63cfae90b6543e94b861df2277ecdfab9b9460` reproduced a
  P1 self-financing defect missed by the initial tests. An all-True pandas buy
  selection aliased the executed-trade buffer; actual-fill scaling then caused
  final outlay to apply the funding scale twice. The initial producer QA's
  cash-conservation coverage omitted this selection boundary.
- Runtime and regression fix commit: `de37dd053c6302e0d630469d7796ab7eee9e8a36`.
  Buy values now own an explicit copy. A post-trade guard requires finite cash
  plus signed positions to match post-cost equity within $0.000001. The
  existing input-balance guard remains before trade quotation.
- Durable verification rule: arrays retained across financial-state mutation
  require explicit ownership, and all-buy/single-security funding cases must
  verify actual-fill fees, cash debits, and final cash-plus-position equality.
  The original eight reviewer regressions fail before repair and pass after it.
  Twenty added regression cases bring the three impact suites to 133 tests.
- Seventeen isolated negative ablations fail as expected; the intact package
  passes 133 tests. The new copy and post-trade reconciliation removals each
  expose their own counterexample. Necessary accounting controls remain intact.
- Full core lane: 4,136 passed and two inherited platform precision skips.
  Diagnostics: 125 passed. Their disjoint union contains 4,263 collected cases,
  with 4,261 passing. Baseline capture remains byte-identical with fingerprint
  `5a885b96e7379a83658047d4720d701f504f92838ffae10a76fa267580b61ed4`.
  Ruff, compileall, build, package-content comparison and map checks pass.
- Capacity replay records 61 successes, 35 refusals and 37 negative-return books.
  The $1B synthetic long-short throttle path now refuses a measured
  $0.0000011920928955078125 post-trade discrepancy. The requested absolute limit
  remains $0.000001. All prior outcomes remain in Git and the append-only log;
  the current cases, brackets and Markdown match a separate replay exactly.
- Current source/artifact hashes and full logs are recorded in
  `coord/reports/m4_5_evidence/validation.json` and
  `/private/tmp/efr-m4-5-remediation-evidence`. The implementation report identifies
  the remediation SHA and the changed numerical boundary. Independent closure
  of M45-R1 and hosted CI remain pending at producer handoff.

## 2026-09-22 — M4.5 Optional Market Impact and Capacity Candidate

- Implemented accepted plan `bd7a2c0` on branch `feat/m4-5-market-impact-capacity`
  from verified M4.4 base `fe851ba0a69be1416db265bee4375433ab45d52d`. The directive's
  expanded base-hash typo was resolved with live Git and coordinator/owner confirmation.
- Added a shared square-root impact model, complete lagged ADV/volatility,
  matching price/volume basis guards, and explicit raise/throttle/penalize policies.
  Both engines expose dollar costs, actual trades, participation, deferred shares,
  cancellations, and self-financing cash under the optional model. Existing
  default-path fields retain exact baseline equality across 124 books and M4.3/M4.4 summaries.
- Preserved baseline/candidate fingerprint:
  `5a885b96e7379a83658047d4720d701f504f92838ffae10a76fa267580b61ed4`.
  The candidate retains the M4.4 terminal evidence and fee-exemption boundaries.
- Generated 96 declared capacity scenarios: 62 successes, 34 refusals, and
  38 negative net returns. The grid has zero observed positive-to-nonpositive
  benchmark-excess brackets. Empirical capacity remains unmeasured.
- The first demo run exposed small negative long-only holdings from floating-point
  completion of deferred sells. Actual long-only sells now respect remaining
  position value; excess shares are recorded cancellations. The append-only log
  retains all five initial failures, and regression/ablation tests retain their cause.
- Added 113 deterministic tests. Full CI selections pass locally: core 4,116
  passed and two inherited longdouble precision skips in 28.02 seconds;
  diagnostics 125 passed in 90.21 seconds. The disjoint union contains 4,243 cases.
  Ruff, compilation, distribution build, package-schema checks, map freshness,
  and whitespace checks pass. The initial stale-map failure was closed by
  regeneration and a complete core rerun.
- Fifteen isolated negative ablations each fail their independent counterexample;
  the intact copied package passes all 113 new tests. Production source hashes
  remain unchanged. Necessary causal, cost, cash, liquidity, and terminal controls
  are retained. The supported no-removal outcome covers M4.5.
- Updated the timing/accounting supplement, roadmap limitations, generated map,
  and evidence report at `coord/reports/m4_5_market_impact_capacity_impl.md`.
  CPython 3.12.13 is the supplied local environment. Hosted Python 3.11 CI and
  the owner-directed fresh independent GPT-6 Astra High Fast review remain pending
  at producer delivery to coordinator `w3:pE8`.

## 2026-09-21 - M4.4 independent-review remediation

- The independent review of candidate `a2d6f3f` reproduced two P2 MATERIAL
  findings. M44-R1 concerned CSV identity trimming before strict validation;
  M44-R2 concerned omitted zero-holding terminal records at the bounded anchor.
- PIT CSV ingestion now checks raw symbol and permanent-ID values, using custom
  column names when supplied. Padded or blank values raise the same PIT-005
  exact-string error as direct-frame evidence. Leading zeros stay intact;
  legacy CSV trimming retains its existing contract.
- Both engines now record anchor-effective events through the existing shared
  settlement helper with initialized zero holdings. Cash, capital, turnover,
  and costs preserve initialization. Strictly prior events remain closed outside
  the bounded log. Existing single-row evaluation refusals remain explicit tests.
- Added 29 regression cases. Against the reviewed source, the final fixtures
  reproduce 20 failures and 9 passing controls. The corrected targeted suite
  passes 139 tests. Full CI lanes pass with 4,003 core and 125 diagnostics tests,
  plus two platform skips. The reviewer's unchanged 25-probe file also passes,
  including its four original failures. Ruff, compileall, build, map freshness,
  and whitespace checks pass.
- Three isolated ablations remove raw-ID validation, long-only anchor logging,
  and long-short anchor logging respectively. They reproduce 16, 2, and 2
  regression failures with 3, 6, and 6 passing controls. All three operations
  remain, and producer source hashes stayed fixed throughout the experiments.
- Updated the timing-contract note and implementation report with current
  behavior, source hashes, evidence locations, and the independent re-review
  gate. The original review and original candidate evidence remain preserved.

## 2026-09-21 - M4.4 causal membership and terminal cash accounting

- Implemented the coordinator-accepted card
  `coord/card_m4_4_pit_universe_delisting.md` from M4.3 baseline `37437df`
  in the isolated `feat/m4-4-pit-universe-delisting` worktree. The owner directed
  immediate implementation and a single independent GPT-6 Astra extra-high
  Fast review after candidate delivery.
- Added availability-aware permanent-ID constituent masks. Entry and closure
  schedules use bounded lagged source-close knowledge. CSV availability fields,
  ticker reassignment refusal, exact identity axes, and malformed-evidence
  guards preserve the declared input boundary.
- Both engines now apply explicit complete prior-close-to-cash terminal
  returns, credit signed cash settlement, and clear settled holdings between
  scheduled resets. They retain strict reference-price validation, one-time
  settlement, frozen-target collision refusal, existing cost arithmetic, and
  positive-equity guards. Results expose cash, terminal cash flows, and event
  evidence. Surviving long-short exposure drifts until the next scheduled reset.
- Added the six-case synthetic comparison command
  `python -m research.pit_universe_delisting_demo`. Its committed report retains
  four successful books and two missing-terminal-evidence refusals. The attempt
  log preserves two full executions, including every start and outcome.
- Validation: 103 new focused tests pass; the complete core and diagnostics lanes
  pass with 3,974 and 125 tests respectively, plus two platform-dependent core
  skips. Ruff, compilation, distribution build, map freshness, and whitespace
  checks pass. The captured baseline comparison preserves 124 books, 1,674
  calculation fields, DSR/PBO, and M4.3 multiple-testing diagnostics byte for byte.
- Isolated removal of the terminal knowledge cutoff breaks both late-information
  refusal tests. Removal of long-only holding clearance breaks three settlement
  cases while three long-short controls pass. Removing raw effective-date
  validation from the PIT CSV path breaks both intraday-date refusal tests.
  All three necessary operations remain; each experiment preserved its producer
  source. Four new CSV date-precision tests cover the final boundary correction.
- Added the M4.4 timing-contract extension and updated the authoritative backlog.
  Evidence remains synthetic and `DIAGNOSTIC_ONLY`. External identity and
  availability verification, delayed recoveries, stock consideration, calendar
  certification, and formal universe promotion remain separately gated.
  `coord/reports/m4_4_pit_universe_delisting_impl.md` records results, hashes,
  reproduction commands, and the pending independent-review/hosted-CI gate.

## 2026-09-21 - M4.3 observed-family multiple-testing diagnostics

- Selected multiple-testing diagnostics after comparing dynamic PIT membership,
  impact/capacity, and style-risk attribution. The accepted implementation card
  is `coord/card_m4_3_multiple_testing_dsr.md`; baseline is `8fb9050` and branch
  is `feat/m4-3-multiple-testing-dsr`.
- Added Bonferroni, Holm, BH, and BY adjustments across every semantic book
  trial, including both directions and weighting/penalty variants. Failed,
  incomplete, degenerate, and conflicting attempts retain family slots.
- Primary reports use two-sided HAC BY at 5% with explicit asymptotic marginal
  assumptions. Separate IID Student-t corrections imply signed Sharpe haircuts
  and sample-dependent Bonferroni hurdles. The empirical-population Harvey-Liu
  simulator remains deferred. Existing DSR and PBO retain their implementations.
- Both synthetic and local-data runners produce the shared section and complete
  experiment-log metrics. The new default synthetic report retains 148 distinct
  trials from 156 attempts and records zero HAC-BY rejections. Local-data runner
  validation used generated synthetic Parquet fixtures.
- Preserved baseline comparison matches 124 books and 1,674 captured fields,
  including returns, holdings, costs, metrics, DSR, PBO, and weighting summaries.
  Added 81 deterministic cases and extended both runner integration tests.
- Isolated ablation retained constant-series and conflicting-attempt guards and
  removed a redundant final maximum-array pass. The full synthetic summary
  remains identical after simplification.
- Detailed numerical oracles, full-lane QA, source hashes, ablation results,
  limitations, and review handoff are recorded in
  `coord/reports/m4_3_multiple_testing_impl.md`. Two independent GPT-6 Astra
  implementation reviews form the next acceptance gate under the owner's
  24-hour GPT-only mandate.

## 2026-09-21 — CI Stage B/C runtime and lane acceleration

- Delivery branch `feat/ci-stage-bc-acceleration`, base `431cdd2` (Stage A).
- Profiled the complete synthetic diagnostic. The two book engines consume approximately 86% of instrumented pipeline time; native rolling rank alone addresses approximately 7.5%.
- Implemented native rolling ranks with the existing tie-rule fallback, scalar-preserving signal traversal, a guarded numeric held-return path, and array output buffers for both accounting engines. Long-short bucket diagnostics execute on rebalance dates. Existing timing, arithmetic, costs, provenance and refusal guards retain their contracts.
- Split CI into exhaustive core and diagnostics lanes with two bounded xdist workers each. The required `Python validation` job accepts only successful lane completion and retains failure/cancellation/skipped-result protection.
- Local Python 3.11 verification: core 3,790 passed and two inherited platform precision skips in 39.74 seconds; diagnostics 125 passed in 135.04 seconds. Collection union has 3,917 unique cases, retaining all 3,819 original cases and adding 98 regression cases. Ruff, compilation, actionlint, packaging and whitespace checks pass. All 20 packaged ledger JSON/hash files match source. Tracked fixtures and reports remain unchanged. Repository-map regeneration produced identical content.
- Fresh official-test call time falls from 218.774 to 79.844 seconds. Twenty-four preserved-baseline book configurations match all public fields exactly, including signed zeros. Isolated ablations retain the measured optimizations; median pair-of-books time falls from 2.0527 to 0.6818 seconds.
- Assessment, implementation, ablation, evidence locations and limits: `coord/reports/ci_acceleration_stage_bc_impl.md`.
- Formal independent review by Grok 4.6 Extra High on clean detached worktree: Verdict PASS (MATERIAL: 0). Independent local QA: core lane 3,790 passed, 2 skipped in 38.66s; diagnostics lane 125 passed in 134.83s; 3,917 unique cases across disjoint lanes. Report recorded in `coord/reports/ci_acceleration_stage_bc_grok_review.md`.
- Hosted CI verification: second consecutive hosted run `35631677129` on candidate `ccaf59c` passed all 3,917 cases and `Python validation` in 5m29s (core 2m12s, diagnostics 5m26s, gate 3s), confirming reproducible sub-6-minute CI performance across multiple runs and addressing ADV-BC-1.

## 2026-09-21 — Stage A CI acceleration: bounded pytest-xdist scheduling

- Working branch `feat/ci-acceleration-and-optimization` from design baseline `3bb32dfd316bdd2a831fbe62ab961e62a0cf7689`.
- Added `pytest-xdist>=3.5.0` to the `dev` extra. `[tool.pytest.ini_options]` remains `testpaths = ["tests"]`, `pythonpath = ["src"]`, and `addopts = "-ra"`. Local `python -m pytest -q` stays the serial reference.
- Sorted `tests/test_ml_combination.py` parametrization over `_SUPPORTED_MODELS` so independent xdist workers collect the same node IDs under hash randomization. Production `_SUPPORTED_MODELS` remains a set.
- Replaced `.github/workflows/ci.yml` with the Stage A single-job workflow: required check name `Python validation`, job ID `validation`, two-worker `--dist worksteal`, `--max-worker-restart=0`, native thread limits, explicit `cache-dependency-path: pyproject.toml`, `--prefer-binary` install, fail-closed evidence upload, PR concurrency cancel-in-progress, and `merge_group` eligibility.
- Retained the existing campaign-safety comments required by `test_ci_runs_only_committed_synthetic_campaign_fixtures` (`committed synthetic fixtures`, `not result-bearing`, `private panel`).
- Stage B runtime-kernel work and Stage C multi-job lanes remain unactivated. GitHub 5–8 minute wall-clock acceptance remains a same-runner measurement after publication.
- Local verification on CPython 3.12.13 / pytest 9.1.1 / xdist 3.8.0 with native threads clamped to 1: `ruff check .` clean; `compileall` of `src tests research lean` clean; `python -m build --outdir /tmp/efr-ci-accel-dist` produced sdist and wheel each containing 20 ledger schema files; actionlint 1.7.12 accepted the workflow; three workflow shell bodies passed `bash -n`.
- Key parallel suites (`test_ml_combination.py`, `test_campaign_conformance.py`, `test_campaign_runner.py`, `test_project_structure.py`, `test_real_data_multifactor_diagnostic.py`, `test_cross_validation.py`, `test_lean_smoke_test_scope.py`): 164 passed in 7.33 s.
- Full two-worker worksteal: 3,817 passed, 2 skipped, 23 warnings in 268.59 s; JUnit 3,819 unique node IDs, 0 duplicates. ML collection order is identical under `PYTHONHASHSEED` 1, 2, and 3. `git diff --check` clean. Tracked fixtures and reports unchanged.
- Implementation report: `coord/reports/ci_acceleration_impl_report.md`.
- Dual independent review conducted across isolated clean worktrees at candidate `8c859ef80de036f9839a72d4019d181180eca134`:
  - Reviewer 1 (GPT-6 Astra Extra High): technical assessment found 0 MATERIAL implementation defects; full 2-worker suite passed 3,817, 2 skipped; recorded R1-A01 (reversed comparison wording in impl report). Report at `coord/reports/ci_acceleration_gpt6_review.md`.
  - Reviewer 2 (Grok 4.6 Extra High): Verdict PASS (MATERIAL: 0); full 2-worker suite passed 3,817 in 264.06s with 3,819 unique node IDs; recorded ADV-CIA-1 (conformance pin coverage). Report at `coord/reports/ci_acceleration_grok_review.md`.
- Remediated R1-A01: corrected 420s vs 1,144.64s floor comparison and nominal 1.94x speedup / 0.515 elapsed ratio phrasing in `coord/reports/ci_acceleration_impl_report.md`.
- Remediated ADV-CIA-1: extended `tests/test_campaign_conformance.py::test_ci_runs_only_committed_synthetic_campaign_fixtures` to assert job name `Python validation`, the six thread clamping env keys (`OMP_NUM_THREADS="1"`, etc.), `-n 2 --dist worksteal`, and `--max-worker-restart=0`.

## 2026-09-20 — Milestone 4.0 Step 4: real-data multi-factor diagnostic runner

- Working branch `feat/m4-0-real-data-diagnostic-runner` from baseline `01a2607` (`main` after PR #245).
- Implemented `research/real_data_multifactor_diagnostic.py` wiring `BLUECHIP_50_COHORT` and `SPY.US` through `load_eod_cohort_panels` into the committed 62-trial diagnostic path (52 classical price-volume alphas plus 10 composites/interactions).
- Research prices use vendor `adjusted_close`; OHLC is scaled by `adjusted_close / close` and volume by the inverse ratio so dollar volume stays on a matching price/volume basis. `SPY.US` adjusted close is the long-only accounting benchmark. A separate cash-dividend overlay is refused (PIT-007).
- Reused M01-M11 causal parents: lag-1 execution, closed-window walk-forward IC weights, decision-time frozen smoothing targets, netted gross exposure, solvency guards, across-trial Sharpe variance for DSR, and append-only trial inventory logging.
- Official outputs: `reports/real_data_multifactor_diagnostic.md`, `reports/experiment_logs/real_data_multifactor_diagnostic.json`, and `reports/experiment_logs/real_data_multifactor_diagnostic.trials.jsonl`. Tracked records redact private absolute paths.
- Added `tests/test_real_data_multifactor_diagnostic.py` on synthetic temporary Parquet fixtures so CI does not require local private data.
- `src/reporting/experiment_log.py` accepts `DIAGNOSTIC_REAL_DATA_CAVEATS`. The synthetic experiment registry skips `real_data_multifactor_diagnostic` logs.
- Experiment log entry `20260920-001-real-data-multifactor-diagnostic`. Evidence ceiling remains `DIAGNOSTIC_ONLY`. Readiness decision `diagnostic_ready_with_low_caveats`. Survivorship bias remains explicit.
- Official run on the local 50-stock window `2016-08-08` through `2026-08-07` (2,514 source rows) completed 156 books / 148 distinct trials with zero failed attempts. Tracked outputs redact private paths.
- Verification: focused real-data tests 10 passed; full `pytest tests/ -q --basetemp=/tmp/efr-pytest-m40-real` 3779 passed, 2 skipped; `ruff check .` clean; `compileall` of `src tests research lean` clean; `python scripts/repo_map.py` regenerated (`research` 25 files, `tests` 233 files).

## 2026-09-20 — Milestone 4.0 Steps 1–2: Parquet adapter and blue-chip cohort

- Working branch `feat/m4-0-real-data-parquet-adapter` from baseline `24592d5`.
- Implemented `src/data/parquet_loader.py` providing local EODHD daily Parquet loading and wide panel alignment:
  - `load_eod_parquet(file_path)`: validates OHLCV schema, requires finite strictly positive prices, non-negative volume, and rejects boolean types and unordered/duplicate dates.
  - `load_eod_cohort_panels(symbols, data_dir, inventory_path, start_date, end_date)`: resolves symbols via JSON inventory or convention, enforces path confinement under data directory, and aligns per-symbol frames into wide union panels while preserving missing dates as NaN (PIT-009).
- Implemented `src/data/bluechip_cohort.py` defining `BLUECHIP_50_COHORT` (static 50-stock liquid blue-chip diagnostic cohort snapshot) and `BENCHMARK_SYMBOL = "SPY.US"` under DIAGNOSTIC_ONLY status with explicit survivorship caveats.
- Added runtime dependency `pyarrow>=14.0` in `pyproject.toml` and verified dependency structure in `tests/test_project_structure.py`.
- Added 41 unit tests in `tests/test_parquet_loader.py` covering valid loads, inventory resolution, date filtering, and integrity error handling on synthetic temporary fixtures.
- Regenerated `docs/repo_map.md` (7 mapped data files, 232 mapped test files).
- Independent formal review by `GROK_REVIEW` on clean detached worktree: `PASS (MATERIAL: 0)` in `coord/reports/m4_0_parquet_adapter_review.md`.
- Addressed advisories ADV-M40-1 (calendar-day midnight flooring for timestamped daily bars), ADV-M40-2 (explicit `sort=True` in panel concat), ADV-M40-3 (cohort wording precision), and ADV-M40-4 (dedicated edge-case unit tests).
- Implementation report recorded in `coord/reports/m4_0_parquet_adapter_impl.md`.

## 2026-09-20 — Milestone 3.10 causality and accounting remediation

- Owner scope covers audit M01–M11 on the assigned hardening branch. A clean
  detached worktree preserved the original checkout's untracked audit evidence
  and lockfile.
- Executable IC and regime families now use horizon-complete expanding weights.
  Both books freeze smoothing references at decision time. Signed exposure,
  final eligibility/caps, held-price refusal, solvency, and cost/liquidation
  bases have deterministic synthetic regression coverage.
- Constituent stitching preserves permanent IDs and refuses ambiguous ticker
  reuse. Regime APIs validate lag/axes/range and preserve parent missingness.
  DSR accepts explicit trial dispersion; the multifactor runner inventories
  attempted configurations and persists append-only attempt events.
- Superseded report bytes remain at baseline `25825b422add80ad8fc0e39f0c19f8c943da5548`.
  Current synthetic reports and numerical pins reflect the repaired methods.
- The ablation retained a redundant-handler removal after 18 exact-result
  comparisons. Removing held-price refusal reproduced silent zero-return
  valuation; that necessary guard remains.
- `coord/reports/m3_10_hardening_report.md` records the implementation matrix,
  accounting/statistical assumptions, trial inventory, validation, limitations,
  and Coordinator acceptance gate.
- Final validation on the assigned branch passed 3,726 tests with two platform
  precision skips and 23 constant-input correlation warnings. Ruff, compilation,
  whitespace checks, and the isolated offline source/wheel build passed. The
  first full run's sole stale-map failure was corrected by regeneration.
  All 62 default factors preserved early scores and both books' holdings under
  separate future-label and future-price perturbations. The refined partial
  sign-reversal and intervening-date disappearance fixtures passed 42 cases.

## 2026-09-19 - Milestone 3.9 Regime-aware dynamic factor allocation and composite

- Working root `efr-regime-switching-composite-20260919` on `codex/regime-switching-composite-20260919`
  from baseline `2274318`.
- Task `TASK-REGIME-SWITCHING-COMPOSITE-001` implements Milestone 3.9 (Regime-Aware Dynamic Factor Allocation).
- Implemented `src/features/regime.py` providing lookahead-free market regime detection:
  - `detect_market_volatility_regime(market_returns, window=60, min_periods=20)`: compares trailing rolling return volatility against expanding historical median strictly through $t$.
  - `detect_market_trend_regime(market_returns, window=60, min_periods=20)`: trailing cumulative market returns.
  - `regime_switching_factor_composite(factor_low, factor_high, regime_indicator, signal_lag_periods=1)`: causal convex blending of factor styles based on lagged regime indicator.
- Added comprehensive unit tests in `tests/test_regime.py` verifying causality mutation resistance (no change to $t$ regime when future returns after $t - \text{lag}$ are mutated), synthetic market dynamics, convex blending, and input validation.
- Wired `REGIME_SWITCHING_COMPOSITE` into `research/multifactor_diagnostic_mvp.py`, dynamically switching between aggressive `IC_WEIGHTED_COMPOSITE` (low volatility) and defensive `MARKET_BETA_NEUTRAL_COMPOSITE` (high volatility). Expanded evaluated factor trials to 62 (`n_trials=62`).
- Regenerated `reports/multifactor_diagnostic_mvp.md` and `reports/experiment_logs/multifactor_diagnostic_mvp.json`. `REGIME_SWITCHING_COMPOSITE` achieved an LS Sharpe of 0.4033 (vs 0.3693 for `IC_WEIGHTED_COMPOSITE` and 0.1851 for `MARKET_BETA_NEUTRAL_COMPOSITE`) and lower LS max drawdown (10.69% vs 12.36%).
- Pinned `REGIME_SWITCHING_COMPOSITE` in `OFFICIAL_FOUR_DECIMAL_ROWS` and verified pipeline source and factor equality in `tests/test_multifactor_diagnostic_mvp.py`.
- Addressed ADV-243-1 and ADV-243-2 by explicitly documenting lag-1 signal execution (`regime.shift(signal_lag_periods)`) and leading NaN fallback to `IC_WEIGHTED_COMPOSITE` in `write_report` limitations and `write_multifactor_experiment_log` assumptions and caveats.
- Regenerated `docs/repo_map.md` (16 mapped feature files, 230 mapped test files) ensuring CI test in `tests/test_project_structure.py` passes.

## 2026-09-19 - Portfolio weighting pipeline advisory hardening (ADV-241-1, ADV-241-2, ADV-241-3)

- Working root `efr-advisory-hardening-241-20260919` on `codex/advisory-hardening-241-20260919`
  from baseline `346c907`.
- Task `TASK-PORTFOLIO-WEIGHTING-HARDENING-241-001` addresses ADV-241-1, ADV-241-2, and ADV-241-3.
- ADV-241-1: Defined `OFFICIAL_COMPARISON_ROWS` in `tests/test_multifactor_diagnostic_mvp.py`
  pinning all 16 committed portfolio weighting comparison rows in
  `test_multifactor_diagnostic_official_report_table_matches_default_fixture`.
- ADV-241-2: Added inverse-volatility lag (`rolling(...).std().shift(1)`) and turnover-blend
  (`lambda=0.5`) contracts to `caveats` in `write_multifactor_experiment_log`, regenerating
  `reports/experiment_logs/multifactor_diagnostic_mvp.json` for full markdown-JSON sidecar parity.
- ADV-241-3: Added entry `20260919-009-portfolio-weighting-comparisons` to `EXPERIMENT_LOG.md`
  recording the 4×4 comparison grid, default equal/`λ=0` official books, and the lagged inverse-vol / blend contracts.

## 2026-09-19 - Portfolio weighting and turnover penalization pipeline integration

- Working root `efr-portfolio-weighting-pipeline-20260919` on `codex/portfolio-weighting-pipeline-20260919`
  from baseline `24c6660`.
- Task `TASK-PORTFOLIO-WEIGHTING-PIPELINE-001` wires advanced portfolio weighting and turnover penalization into the multifactor diagnostic pipeline.
- Exposed `long_short_weighting_scheme`, `turnover_penalty_lambda`, and `volatility_window` in `MultifactorDiagnosticConfig`, defaulting to `"equal"`, `0.0`, and `20`.
- Propagated weighting and turnover penalty parameters to `run_long_only_backtest` and `run_long_short_backtest` in `_evaluate_factor`.
- Added `evaluate_portfolio_weighting_comparisons` benchmarking 4 key composite factors (`IC_WEIGHTED_COMPOSITE`, `MARKET_BETA_NEUTRAL_COMPOSITE`, `SECTOR_NEUTRAL_COMPOSITE`, `EQUAL_WEIGHTED_COMPOSITE`) across 4 weighting and inertia schemes (`Equal λ=0.0`, `Inverse-Vol λ=0.0`, `Equal λ=0.5`, `Inverse-Vol λ=0.5`).
- Verified turnover reduction under $\lambda=0.5$ across both long-only and long-short books with zero degradation of dollar neutrality or simplex constraints.
- Updated `reports/multifactor_diagnostic_mvp.md` and `reports/experiment_logs/multifactor_diagnostic_mvp.json` with comparative metrics table and schema assumptions.
- Added deterministic unit tests in `tests/test_multifactor_diagnostic_mvp.py` (`test_multifactor_diagnostic_config_weighting_overrides_propagate`, `test_portfolio_weighting_comparisons_produce_expected_records`).

## 2026-09-19 - Portfolio weighting advisory hardening (ADV-239-1, ADV-239-2)

- Working root `efr-advisory-hardening-239-20260919` on `codex/advisory-hardening-239-20260919`
  from baseline `f0e6508`.
- Task `TASK-PORTFOLIO-WEIGHTING-HARDENING-001` addresses ADV-239-1 and ADV-239-2.
- ADV-239-1: Added `test_inverse_volatility_causality_mutation` in `tests/test_backtest_weighting_and_mask.py`
  and `test_long_short_inverse_volatility_causality_mutation` in `tests/test_long_short_backtest.py`
  proving that 10x price scaling after $t - \text{lag}$ produces strictly identical weights at rebalance date $t$.
- ADV-239-2: Added assertions to `test_turnover_penalty_lambda_reduces_turnover` and
  `test_long_short_turnover_penalty` verifying long-only non-negativity and unit-sum, and
  long-short dollar-neutrality and leg sums ($+0.5$, $-0.5$) under $\lambda = 0.5$.

## 2026-09-19 - Advanced portfolio weighting and turnover penalization

- Working root `efr-portfolio-weighting-20260919` on `codex/portfolio-weighting-20260919`
  from baseline `61dd24a`.
- Task `TASK-PORTFOLIO-WEIGHTING-001` implements Option B (Advanced Portfolio Weighting).
- Implemented `inverse_volatility` weighting scheme in `run_long_only_backtest` and
  `run_long_short_backtest` (`volatility_window`, `min_volatility_periods`). Realized
  return volatility is lagged by `signal_lag_periods`, ensuring zero lookahead.
  Fallback to median valid volatility for missing or non-positive values.
- Implemented turnover penalization (`turnover_penalty_lambda` in `[0.0, 1.0)`) in
  `_calculate_bounded_portfolio_path` and `run_long_short_backtest`. Convex combination
  of raw target weights and pretrade drifted weights reduces turnover without introducing
  quadratic programming dependencies. Preserves long-only non-negativity and long-short
  exact dollar neutrality.
- Added deterministic unit tests in `tests/test_backtest_weighting_and_mask.py` and
  `tests/test_long_short_backtest.py`.

## 2026-09-19 - Advisory remediation and hardening (PR #238)

- Working root `efr-advisory-hardening-20260919` on `codex/advisory-hardening-20260919`
  from baseline `b3fcf2e`, merged as PR #238 (`61dd24a`).
- Addressed ADV-236-1: Refused out-of-panel IC timestamps before panel start in
  `_realized_ic_history` (`(positions >= 0) & (positions + horizon_rows <= t_pos)`)
  with targeted unit test coverage in `tests/test_combination.py`.
- Addressed ADV-237-1: Clarified in `EXPERIMENT_LOG.md` entry `20260919-008-neutralization-expansion`
  that sector and market beta neutralization apply to cross-sectional factor scores of the
  in-sample IC-weighted composite, while backtest portfolio holdings remain unconstrained.
- Addressed ADV-237-2: Added `sector_map` and `market_beta_proxy` to `assumptions` and
  matching entries to `caveats` in `write_multifactor_experiment_log`, regenerating
  `reports/experiment_logs/multifactor_diagnostic_mvp.json` for full sidecar parity.
- Addressed ADV-238-1: Recorded PR #238 remediation and candidate digest in `CHANGELOG.md`
  and this engineering log.

## 2026-09-19 - Sector and market beta risk neutralization expansion

- Working root `efr-neutralization-expansion-20260919` on
  `codex/neutralization-expansion-20260919` from baseline `49ca7f0`.
- Task `TASK-NEUTRALIZATION-EXPANSION-001` implements Scheme B (Sector & Beta Neutralization).
- Implemented `SECTOR_NEUTRAL_COMPOSITE` via `cross_sectional_group_neutralize(ic_comp, sector_map)`
  with 5 balanced cohorts across the 50 assets (`Sector_0` through `Sector_4`, 10 assets each).
- Implemented `MARKET_BETA_NEUTRAL_COMPOSITE` via `cross_sectional_neutralize(ic_comp, market_beta)`
  with 60-day trailing rolling market beta ($\text{Cov}(r_i, r_m) / \text{Var}(r_m)$, `min_periods=20`)
  against the equal-weighted market benchmark. Leading dates without 20 observations remain NaN.
- Expanded factor count from 59 to 61 factors (`n_trials=61`).
- Added deterministic unit tests for `build_default_sector_mapping` and `compute_rolling_market_beta`
  in `tests/test_multifactor_diagnostic_mvp.py`.
- Pinned official four-decimal values and long-short Sharpe for all 61 factors in
  `OFFICIAL_FOUR_DECIMAL_ROWS`. Regenerated official markdown report and JSON sidecar.

## 2026-09-19 - Return-horizon causal walk-forward weights and LS table pins

- Working root `efr-causal-horizon-20260919` on
  `codex/causal-horizon-ls-pins-20260919` from baseline `d0c979a`.
- Task `TASK-CAUSAL-HORIZON-LS-PINS-001` addresses ADV-235-1, ADV-234-3, and
  ADV-234-4.
- Walk-forward ICIR and correlation-discounted helpers admit monthly Rank ICs
  at rebalance date t when
  `source_row(s) + execution_lag_periods + forward_holding_periods <=
  source_row(t)`. The pipeline supplies `signal_lag_periods=1` and
  `forward_holding_periods=21`. Pairwise factor-value correlation still uses
  trailing panels through t inclusive.
- Official long-short table labels sequential holding-period book metrics
  separately from rebalance-date one-day bucket diagnostics. Official LS
  Sharpe values for all 59 factors are pinned in
  `OFFICIAL_FOUR_DECIMAL_ROWS` with the established composite tolerance.
- Ablation: horizon filtering lives in the walk-forward helpers; the pipeline
  passes lag and holding from config. Long-short metric construction is
  unchanged. Static one-shot combination helpers stay public.

## 2026-09-19 - Causal walk-forward composite weights and volatility proxy

- Working root `efr-walk-forward-composite-20260919` on
  `codex/walk-forward-composite-weights-20260919` from baseline `71f1eb0`.
- Task `TASK-WALK-FORWARD-COMPOSITE-001` addresses ADV-234-1 and ADV-234-2.
- `walk_forward_icir_weighted_composite` and
  `walk_forward_correlation_discounted_composite` in `src/features/combination.py`
  refresh weights on each monthly rebalance date t. Monthly Rank ICs used for
  ICIR and expanding-window mean IC have timestamps strictly before t, because
  the IC at t is measured against execution-aligned forward returns. Factor-value
  correlation at t uses panels through t inclusive. Weights are held on panel
  dates in `[t, t+1)`. Factors below `min_ic_periods` receive weight 0.0.
- Pipeline wiring in `research/multifactor_diagnostic_mvp.py` replaces
  full-sample `icir_weighted_composite` / `correlation_discounted_composite`
  calls. `IC_WEIGHTED_COMPOSITE` remains an in-sample static diagnostic.
- Volatility proxy drops `.bfill()`. Leading rolling-std cells stay NaN.
  Official `NEUTRALIZED_IC_COMPOSITE` numbers are unchanged because the former
  fill sat before `evaluation_start` 2021-02-08.
- Ablation: expanding window only; no rolling-window dual path; no weight-schedule
  dump; static one-shot helpers retained as public APIs. Degenerate pairwise
  correlations in short trailing windows already mapped to 0.0; `np.errstate`
  around `corrcoef` keeps that mapping quiet.
- Regenerated `reports/multifactor_diagnostic_mvp.md` and
  `reports/experiment_logs/multifactor_diagnostic_mvp.json`. Walk-forward
  composites are weaker than the previous full-sample static versions and are
  retained.

## 2026-09-19 - End-to-end multi-factor pipeline integration and long-short backtesting

- Working branch `codex/multifactor-pipeline-integration-20260919` from `ba5a838`.
- Integrated all newly implemented factor combination, interaction, and neutralization models into `research/multifactor_diagnostic_mvp.py`:
  - `ICIR_WEIGHTED_COMPOSITE`: Information Ratio-weighted composite of 52 WorldQuant alphas.
  - `CORRELATION_DISCOUNTED_COMPOSITE`: Collinearity-adjusted composite solving $(C + \alpha I)^{-1} w_{IC}$, achieving mean IC 0.1693, ICIR 1.0880, and Newey-West t 6.2728.
  - `ALPHA_PRODUCT_INTERACTION`: Cross-sectional non-linear product interaction of Alpha 016 and Alpha 022.
  - `CONDITIONAL_RANK_INTERACTION`: Double-sorted conditional ranking of Alpha 022 within Alpha 016 quintiles, achieving long-only Sharpe 1.0942 and long-short Sharpe 0.6315.
  - `NEUTRALIZED_IC_COMPOSITE`: Cross-sectional volatility orthogonalization via `cross_sectional_neutralize`.
- Integrated dollar-neutral long-short decile spread backtesting (`run_long_short_backtest` from `src/backtest/long_short.py`) across all 59 evaluated factors, tracking D1..D10 decile spreads, long-short Sharpe, turnover, and decile Spearman monotonicity.
- Updated `reports/multifactor_diagnostic_mvp.md` and `reports/experiment_logs/multifactor_diagnostic_mvp.json`.
- Tests: `tests/test_multifactor_diagnostic_mvp.py` (4 passed), `ruff check .` passed.

## 2026-09-19 - Multi-factor combination and cross-factor interaction models

- Working branch `codex/multi-factor-combination-and-interaction-20260919` from `0bc24d2`.
- Implemented advanced multi-factor combination methods in `src/features/combination.py`:
  - `icir_weighted_composite`: Weights factors proportionally to their Information Ratio ($IR = \text{mean}(IC) / \text{std}(IC)$), giving higher weight to factors with stable predictive power.
  - `correlation_discounted_composite`: Collinearity-adjusted weighting solving $w^* = (C + \alpha I)^{-1} w_{IC}$, discounting redundant correlated factors with ridge regularization.
- Implemented cross-factor interaction models in `src/features/interaction.py`:
  - `factor_product_interaction`: Bivariate non-linear product interaction $Z(f_a) \odot Z(f_b)$ capturing synergistic non-linear dynamics.
  - `conditional_factor_rank`: Quantile double-sorting, ranking target factor within quantile bins of conditioning factor to isolate orthogonal predictive power.
  - `factor_quadrant_interaction`: Classifies assets into concordant (+1.0 / -1.0) and discordant (+0.5 / -0.5) interaction quadrants.
- Re-exported all new functions in `src/features/__init__.py`.
- Tests: `tests/test_combination.py` (13 passed), `tests/test_interaction.py` (7 passed). Regression tests: `tests/test_project_structure.py` (66 passed).
- Lint: `ruff check` passed.

## 2026-09-19 - Process Correction: Independent Formal Review Mandatory Before Merge

- **Incident & Correction**: The coordinator previously merged PR #231 directly after CI checks without dispatching the required independent reviewer (`GROK_REVIEW`) in Herdr. The owner intervened to reiterate the non-negotiable review gate: every PR merge must pass at least the STANDARD gate, including independent review on a clean root outside producer lineage, with zero unresolved MATERIAL findings (`MATERIAL: 0`).
- **Durable Rule**: Coordinator self-review is strictly prohibited. Coordinator verification of test passing and CI green status is NOT a substitute for an independent formal review. No PR may be merged without an explicit `PASS (MATERIAL: 0)` review report authored by the assigned independent reviewer (`GROK_REVIEW` via Grok Build in a visible Herdr tab) on a clean root.
- **Remediation**: PR #232 (`codex/factor-neutralization-20260919`) is held from merging until `GROK_REVIEW` in Herdr pane `w3:pES` completes its independent review of candidate `70c289c4741848981a770169b5ec90213ca24466` and writes `coord/reports/factor_neutralization_review.md` confirming `PASS (MATERIAL: 0)`.

## 2026-09-19 - Cross-sectional factor neutralization and risk factor orthogonalization (PR #232)

- Working root `efr-factor-neutralization-20260919` on
  `codex/factor-neutralization-20260919` merged to `main` at `0bc24d2` (PR #232).
- Implemented `cross_sectional_demean`, `cross_sectional_neutralize`, and
  `cross_sectional_group_neutralize` in `src/features/neutralize.py`.
- `cross_sectional_demean`: Validates panel via `validate_panel_data`, subtracts
  row-wise mean per date, preserves NaNs, and guarantees cross-sectional zero sum.
- `cross_sectional_neutralize`: Computes cross-sectional OLS per date $y_t = X_t \beta_t + \epsilon_t$
  via `np.linalg.lstsq`. Guarantees residuals $\epsilon_t$ are strictly orthogonal to risk factor
  columns ($X^T \epsilon = 0$) and demeaned when `add_intercept=True`. Supports single and multi-factor
  risk panels. Underdetermined dates or missing inputs safely return NaNs without crashing.
- `cross_sectional_group_neutralize`: Demeans within discrete industry/sector groups, supporting
  both static mappings and dynamic panels. Guarantees within-group zero mean.
- Independent Review: `GROK_REVIEW` via Grok Build in Herdr tab `grok-review` (`w3:tCT`, pane `w3:pES`)
  on clean detached worktree `<home>/Documents/Codex/projects/efr-factor-neutralization-20260919`
  at exact candidate `70c289c`. Full report at `coord/reports/factor_neutralization_review.md`.
  Verdict: `PASS (MATERIAL: 0)`.
- Tests: `tests/test_neutralize.py` (8 passed). Full test suite: 3574 passed, 2 skipped.
  GitHub CI: Python validation passed.

## 2026-09-19 - Portfolio weighting schemes, dynamic universe mask, and long-short backtest (PR #231)

- Working branch `codex/portfolio-weighting-and-mask-20260919` merged to `main` at `7808999` (PR #231).
- Implemented `weighting_scheme: Literal["equal", "rank"]` and dynamic `universe_mask` in
  `src/backtest/portfolio.py`. Rank weighting normalizes cross-sectional ranks within selected assets
  to sum to 1.0. `universe_mask` dynamically filters assets at rebalance date and forces immediate
  liquidation (target weight 0.0) for excluded or disappearing assets.
- Implemented `run_long_short_backtest` and `LongShortBacktestResult` in `src/backtest/long_short.py`.
  Supports dollar-neutral quantile/decile portfolios, long-short spread (D10 - D1), Spearman decile
  monotonicity, gross leverage control, and explicit transaction costs and slippage.
- Tests: `tests/test_backtest_weighting_and_mask.py` (9 passed), `tests/test_long_short_backtest.py`
  (6 passed), regression suite (113 passed).

## 2026-09-19 - Probability of Backtest Overfitting (PBO) and point-in-time constituent adapter

- Working root `efr-pbo-constituent-20260919` on
  `codex/pbo-and-constituent-adapter-20260919` from protected baseline `6cb4991`.
- Implemented `probability_of_backtest_overfitting` in `src/features/diagnostics.py`
  using Combinatorially Symmetric Cross-Validation (CSCV) following Bailey,
  Borwein, Lopez de Prado, and Zhu (2015). Validates input matrix dimensions,
  generates S/2 in-sample combinations, computes IS and OOS Sharpe ratios,
  and evaluates relative rank percentile omega to calculate PBO and loss probability.
- Implemented `load_constituent_intervals_csv` and `build_membership_mask` in
  `src/data/constituent_table.py`. Provides point-in-time constituent membership
  table parsing, non-overlapping interval validation (PIT-005 ticker reuse prevention),
  and lookahead-free dynamic boolean universe masking for research panels and backtests.
- Wired PBO evaluation across all 52 implemented WorldQuant alphas into
  `research/multifactor_diagnostic_mvp.py`, writing PBO metrics to
  `reports/multifactor_diagnostic_mvp.md` and `reports/experiment_logs/multifactor_diagnostic_mvp.json`.
- Tests: `tests/test_diagnostics.py` (67 passed), `tests/test_constituent_table.py`
  (7 passed), `tests/test_multifactor_diagnostic_mvp.py` (4 passed).
- Evidence ceiling remains `DIAGNOSTIC_ONLY`.

## 2026-09-19 - WorldQuant alphas batch 5 and consolidated 52-alpha diagnostic

- Working root `efr-alphas-batch5-20260919` on
  `codex/alphas-batch5-20260919` from protected baseline `9be4d17`.
- Implemented classical price-volume alphas `alpha_015`, `alpha_016`,
  `alpha_022`, `alpha_025`, `alpha_031`, `alpha_036`, `alpha_037`,
  `alpha_040`, `alpha_041`, `alpha_042`, `alpha_044`, `alpha_046`,
  `alpha_050`, and `alpha_052` as plain functions in
  `src/features/alphas.py`. Golden tests cover hand-calculated matrices,
  lookahead isolation, empty/sparse/constant/zero-volume/zero-denominator
  inputs, and no ABC hierarchy.
- Incomplete trailing windows stay `NaN` for `alpha_046`. Negative
  `high * low` clips to 0 before the square root in `alpha_041`.
  `alpha_025`, `alpha_036`, `alpha_041`, `alpha_042`, and `alpha_050` use
  typical-price VWAP on companion synthetic bars.
- Runner `python -m research.multifactor_diagnostic_mvp` now evaluates
  all 52 implemented alphas plus equal-weighted and in-sample IC-weighted
  composites. DSR uses `n_trials=54` and the Euler-Mascheroni mix.
  Overlapping batch-4 IC, ICIR, Newey-West, return, and Sharpe values
  stay on the same evaluation window; DSR and composites change with the
  52-alpha trial set.
- Ablation: pipeline factor helpers match `features.alphas` with no extra
  wrapper math; composites match `features.combination`; pipeline module
  has one frozen config dataclass and no ABC / metaclass hierarchy.
- Focused pytest: `tests/test_alphas.py`, `tests/test_combination.py`,
  `tests/test_diagnostic_cohort.py`, `tests/test_alphas_diagnostic_mvp.py`,
  `tests/test_multifactor_diagnostic_mvp.py` (147 passed). Full pytest
  `--basetemp=/tmp/alphas_batch5_pytest`: 3541 passed, 2 skipped.
  `ruff check .` and `compileall src tests research lean` passed.
- Evidence ceiling remains `DIAGNOSTIC_ONLY`. 14-trial remains REFUSED.
  No push or PR.

## 2026-09-19 - WorldQuant alphas batch 4 and consolidated 38-alpha diagnostic

- Working root `efr-alphas-batch4-20260919` on
  `codex/alphas-batch4-20260919` from protected baseline `ae8b542`.
- Implemented classical price-volume alphas `alpha_021`, `alpha_024`,
  `alpha_026`, `alpha_030`, `alpha_032`, `alpha_034`, `alpha_035`,
  `alpha_039`, `alpha_043`, `alpha_045`, `alpha_049`, `alpha_051`,
  `alpha_053`, `alpha_055`, and `alpha_060` as plain functions in
  `src/features/alphas.py`. Golden tests cover hand-calculated matrices,
  lookahead isolation, empty/sparse/constant/zero-volume/zero-denominator
  inputs, and no ABC hierarchy.
- Incomplete trailing windows stay `NaN` for `alpha_021`, `alpha_024`,
  `alpha_049`, and `alpha_051`. Zero high-low or close-low ranges stay
  `NaN` for `alpha_053`, `alpha_055`, and `alpha_060`. `alpha_032` uses
  typical-price VWAP on companion synthetic bars.
- Runner `python -m research.multifactor_diagnostic_mvp` now evaluates
  all 38 implemented alphas plus equal-weighted and in-sample IC-weighted
  composites. DSR uses `n_trials=40` and the Euler-Mascheroni mix.
  Overlapping batch-3 IC, ICIR, Newey-West, return, and Sharpe values
  stay on the same evaluation window; DSR and composites change with the
  38-alpha trial set.
- Ablation: pipeline factor helpers match `features.alphas` with no extra
  wrapper math; composites match `features.combination`; pipeline module
  has one frozen config dataclass and no ABC / metaclass hierarchy.
- Focused pytest: `tests/test_alphas.py`, `tests/test_combination.py`,
  `tests/test_diagnostic_cohort.py`, `tests/test_alphas_diagnostic_mvp.py`,
  `tests/test_multifactor_diagnostic_mvp.py` (118 passed). Full pytest
  `--basetemp=/tmp/alphas_batch4_pytest`: 3512 passed, 2 skipped.
  `ruff check .` and `compileall src tests research lean` passed.
- Evidence ceiling remains `DIAGNOSTIC_ONLY`. 14-trial remains REFUSED.
  No push or PR.

## 2026-09-19 - WorldQuant alphas batch 3 and consolidated multifactor diagnostic

- Working root `efr-alphas-batch3-20260919` on
  `codex/alphas-batch3-20260919` from protected baseline `4a68866`.
- Implemented classical price-volume alphas `alpha_007`, `alpha_009`,
  `alpha_017`, `alpha_019`, `alpha_023`, `alpha_028`, `alpha_033`,
  `alpha_038`, `alpha_054`, and `alpha_101` as plain functions in
  `src/features/alphas.py`. Golden tests cover hand-calculated matrices,
  lookahead isolation, empty/sparse/constant/zero-volume/zero-denominator
  inputs, and no ABC hierarchy.
- `features.alphas.alpha_009` is the cross-sectional rank of the same
  sign-rule inner value as `features.worldquant_alphas.alpha_009`.
  Incomplete trailing windows stay `NaN` for `alpha_009` and `alpha_023`.
- Runner `python -m research.multifactor_diagnostic_mvp` now evaluates
  all 23 implemented alphas plus equal-weighted and in-sample IC-weighted
  composites. DSR uses `n_trials=25` and the Euler-Mascheroni mix.
  Overlapping batch-2 IC, ICIR, Newey-West, return, and Sharpe values
  stay on the same evaluation window; DSR and composites change with the
  23-alpha trial set.
- Ablation: pipeline factor helpers match `features.alphas` with no extra
  wrapper math; composites match `features.combination`; pipeline module
  has one frozen config dataclass and no ABC / metaclass hierarchy.
- Focused pytest: `tests/test_alphas.py`, `tests/test_combination.py`,
  `tests/test_diagnostic_cohort.py`, `tests/test_alphas_diagnostic_mvp.py`,
  `tests/test_multifactor_diagnostic_mvp.py` (84 passed). Full pytest
  `--basetemp=/tmp/alphas_batch3_pytest`: 3478 passed, 2 skipped.
  `ruff check .` and `compileall src tests research lean` passed.
- Evidence ceiling remains `DIAGNOSTIC_ONLY`. 14-trial remains REFUSED.
  No push or PR.

## 2026-09-19 - WorldQuant alphas batch 2 and multifactor diagnostic

- Working root `efr-alphas-batch2-20260919` on
  `codex/alphas-batch2-20260919` from protected baseline `6d24bfb`.
- Implemented classical price-volume alphas `alpha_005`, `alpha_008`,
  `alpha_010`, `alpha_013`, `alpha_014`, `alpha_018`, and `alpha_020` as
  plain functions in `src/features/alphas.py`. Golden tests cover
  hand-calculated matrices, lookahead isolation, empty/sparse/constant
  inputs, and no ABC hierarchy.
- Added `equal_weighted_composite` and `ic_weighted_composite` in
  `src/features/combination.py`. Both z-score each factor cross-sectionally
  and average with skipna; IC weights are supplied by the caller.
- Companion synthetic OHLCV now includes high and typical-price VWAP
  `(high + low + close) / 3`. High is drawn after open/low/volume so those
  batch-1 panels stay bit-identical.
- Runner `python -m research.multifactor_diagnostic_mvp` reports monthly
  Rank IC, ICIR, Newey-West t-stat, DSR with Euler-Mascheroni mix
  (`n_trials=9`), and equal-weight monthly backtests at 5 bps slippage.
  IC-weighted composite uses in-sample mean monthly Rank IC.
- Ablation: pipeline factor helpers match `features.alphas` with no extra
  wrapper math; composites match `features.combination`; pipeline module has
  one frozen config dataclass and no ABC / metaclass hierarchy.
- Focused pytest: `tests/test_alphas.py`, `tests/test_combination.py`,
  `tests/test_diagnostic_cohort.py`, `tests/test_alphas_diagnostic_mvp.py`,
  `tests/test_multifactor_diagnostic_mvp.py` (60 passed). Full pytest
  `--basetemp=/tmp/alphas_batch2_pytest`: 3454 passed, 2 skipped.
  `ruff check .` and `compileall src tests research lean` passed.
- Evidence ceiling remains `DIAGNOSTIC_ONLY`. 14-trial remains REFUSED.
  No push or PR.

## 2026-09-19 - WorldQuant operators and classical alphas diagnostic

- Working root `efr-operators-alphas-20260919` on
  `codex/operators-alphas-20260919` from protected baseline `d6c38e8`.
- Added WorldQuant-style panel operators `ts_sum`, `ts_mean`, `ts_std`,
  `ts_min`, `ts_max`, `ts_argmax`, `ts_argmin`, `ts_corr`, and `ts_cov` in
  `src/features/operators.py`. `ts_mean` / `ts_std` / `ts_min` / `ts_max` /
  `ts_corr` / `ts_cov` alias existing rolling helpers. `scale(df, a)` accepts
  the WorldQuant positional scale target. `signed_power(df, a)` keeps sign
  while raising absolute values. Degenerate rolling correlations emit `NaN`
  rather than `Inf`.
- Implemented classical price-volume alphas `alpha_001`, `alpha_002`,
  `alpha_003`, `alpha_004`, `alpha_006`, and `alpha_012` as plain functions
  in `src/features/alphas.py`. Golden tests cover hand-calculated matrices,
  lookahead isolation, empty/sparse/constant/zero-volume inputs, and no ABC
  hierarchy.
- Companion synthetic OHLCV uses the committed 50-stock diagnostic cohort
  close panel plus `seed + 1` open/low/volume draws. Runner
  `python -m research.alphas_diagnostic_mvp` reports monthly Rank IC, ICIR,
  Newey-West t-stat, DSR with Euler-Mascheroni mix (`n_trials=6`), and
  equal-weight monthly backtests at 5 bps slippage.
- Ablation: named rolling aliases match existing operators; factor helpers
  match `features.alphas` with no extra wrapper math; pipeline module has
  one frozen config dataclass and no ABC / metaclass hierarchy.
- Focused pytest: `tests/test_operators.py`, `tests/test_alphas.py`,
  `tests/test_diagnostic_cohort.py`, `tests/test_alphas_diagnostic_mvp.py`
  (80 passed). Full pytest `--basetemp=/tmp/operators_alphas_pytest`:
  3426 passed, 2 skipped. `ruff check .` and
  `compileall src tests research lean` passed.
- Evidence ceiling remains `DIAGNOSTIC_ONLY`. 14-trial remains REFUSED.
  No push or PR.

## 2026-09-18 - Walking Skeleton DSR Euler-Mascheroni remediation

- Exact-head `GROK_REVIEW` on `81499c6` recorded MATERIAL-WS-1:
  `deflated_sharpe_ratio` mixed return skewness into `SR0` instead of
  the Euler-Mascheroni constant. ADV-WS-1 and ADV-WS-2 asked for
  Newey-West `lags>=1` / automatic-lag goldens and a pin of the
  official 756-row 4-decimal table.
- `expected_max` now uses `np.euler_gamma`. Golden DSR on the helper
  series with `n_trials=3` is `0.8492`. Official report DSR column
  regenerated: MOM_12_1 `0.1532`, REV_1M `0.1644`, LOW_VOL_3M
  `0.1394`. IC, ICIR, Newey-West, returns, and Sharpe are unchanged.
- Focused pytest 104 passed. Full pytest
  `--basetemp=/tmp/walking_skeleton_dsr_fix`: 2578 passed, 2 skipped.
  `ruff check .` and `compileall src tests research lean` passed.
  Evidence ceiling remains `DIAGNOSTIC_ONLY`. No push or PR.

## 2026-09-18 - Walking Skeleton MVP diagnostic closed loop

- Working root `efr-walking-skeleton-20260919` on
  `codex/walking-skeleton-20260919` from protected baseline `577a41f`.
- Added a committed 50-stock static diagnostic cohort fixture and loader
  stamped `DIAGNOSTIC_ONLY`, survivorship-biased, and not point-in-time
  universe evidence. Prices are local synthetic draws from seed
  `20260919`; no vendor or private data.
- Named operators `ts_delay`, `ts_delta`, `cs_rank`, and `decay_linear`
  in `src/features/operators.py`, with golden tests in
  `tests/test_operators.py`. Existing `delay` / `delta` /
  `cross_sectional_rank` / `ts_rank` behavior is reused.
- Wired `MOM_12_1`, `REV_1M`, and `LOW_VOL_3M` through the existing
  long-only monthly equal-weight backtester at 5 bps slippage. Stats are
  mean monthly Rank IC, ICIR, Newey-West t-stat of mean IC, and DSR with
  `n_trials=3`. Weak and negative diagnostics are retained.
- Ablation: aliases match existing operators; `decay_linear` matches
  explicit numpy weights; factor helpers match existing feature
  functions; pipeline module has no abstract class hierarchy.
- Focused pytest: `tests/test_operators.py`,
  `tests/test_diagnostic_cohort.py`, `tests/test_diagnostics.py`,
  `tests/test_walking_skeleton_mvp.py` (101 passed). Full pytest
  `--basetemp=/tmp/walking_skeleton_pytest`: 2575 passed, 2 skipped.
  `ruff check .` and `compileall src tests research lean` passed.
  Evidence ceiling remains `DIAGNOSTIC_ONLY`. 14-trial remains REFUSED.
  No push or PR.

## 2026-09-18 - PR222 remaining dictionary-envelope hash collision

- Reproduced remaining AUDIT-222-002 on candidate
  `10825d64acae25b16227787112f6210a8ae9cdec` before editing. After sealing
  `raw_ex = {"items": anchor}`, replacing it with
  `{**anchor, "json_evidence": "dict"}` without resealing kept snapshot and
  hash `3cacca983b5617b43ce6deccf4cae30b8a96fe9da051c86e6e81cad9f7abb5ab`
  while classification changed from `INSUFFICIENT_EVIDENCE` / false to
  `MATCHED` / true. The sibling-mark encoder produced the same JSON for
  those two caller dictionaries.
- Dictionaries now encode as `{"json_evidence": "object", "items": {<caller
  keys>}}`. Caller `items` and `json_evidence` keys remain inside the
  envelope. The exact mutation changes digest and snapshot with the declared
  hash left unchanged; economic acceptance stays false. Callable and both
  runners cover that sequence. Prior scalar-wrapper and identity-overlap
  regressions remain.
- AUDIT-222-FIX-ADV-001 reproduced: `Decimal("2")` revision_id diagnosed
  `revision_lineage_unresolved` and `json.dumps(item, allow_nan=False)`
  raised `TypeError`. Selected revision fields now pass through
  `json_evidence`. Local typed-serialization hole, same family as
  observation-state encoding.

## 2026-09-18 - PR222 identity consistency and evidence-hash repair

- Reproduced AUDIT-222-001 and AUDIT-222-002 on failed candidate
  `4d4d4f2c8b28dd6883a6155f8c250371ee42a753` before editing. Two windows
  assigned the same asset and identical prior/ex labels to different
  `SYNTH:` identities, both `MATCHED`, aggregate acceptance true, including
  through Demo v0 and M3-01. Integer 98 and the caller dictionary
  `{"type":"int","value":"98"}` shared snapshot and hash
  `159b4f7644efc32d3152abae5371d24b4daa1871ed69118ddc26853d8b2398d8`
  while classification changed from `INSUFFICIENT_EVIDENCE` to `MATCHED`.
- Overlapping requested scopes now contribute `identity_unresolved` for
  contradictory asset/identity assignments before each item is appended.
  Distinct assets (D23) and nonoverlapping sequential episodes keep their
  prior diagnoses. `json_evidence` marks caller dictionaries and tuples so
  encoded integers, rationals, nonfinite scalars, and list/tuple containers
  remain distinct; a classification-changing mutation changes digest and
  snapshot.
- Existing-contract advisory holes that had a local repair were closed:
  observation states serialize through `json_evidence` (AUDIT-222-003);
  report JSON copies `attempt_id` (GROK-222-ADV-001); adjusted-anchor panel
  binding runs independently of `identity_unresolved` (GROK-222-ADV-002);
  non-string evidence keys diagnose `evidence_identity_unproven`
  (GROK-222-ADV-004). GROK-222-ADV-003 did not raise on a tz-aware panel;
  the live probe already returned `window_invalid`, and binding now uses
  the same tz-naive unique-index predicates.
- Economics, runner diagnostic-completion policy, default `NOT_REQUESTED`
  bytes, frozen configs/official reports/logs/split golden, and
  accounting/signal/price/holding paths stay unchanged. Isolated ablation
  was not required for this bounded repair.

## 2026-09-18 - Accepted Step 3 synthetic dividend comparison

- Implemented the PR221 accepted synthetic-only convention in
  `research/dividend_comparison.py`, with explicit request/window structures,
  exact pre-conversion numeric admission, rational return classification,
  immutable fixture hashes, identity/availability/coverage/revision checks,
  and typed evidence retention. The callable fields are documented in
  `docs/dividend_comparison_api.md`.
- Both demo runners expose the opt-in path after existing guards and simulation.
  Completed items append before the next item and before report preparation.
  Same-filesystem report replacement precedes terminal success. Late failures
  preserve the retained items and expose the actual incomplete/failed attempt.
  Default configuration, report, attempt-log, and accounting behavior remains
  covered by the existing regression tests and frozen artifact hashes.
- The initial focused run found a missing secondary numeric-invalid reason on
  duplicate revisions; remediation retains all applicable current-head reasons.
  Expanded tests corrected an expectation for already-enforced source-row
  refusal. The first full run found the generated map freshness check; the map
  was regenerated. Every run and failure is retained in the attempt report.
- Isolated ablation retained removal of duplicate source-index validation and
  parameter forwarding: existing demo guards already require exact source-row
  preservation. Removing numeric admission produced 25 failures; replacing the
  rational predicate produced the D41 false match; deferring item appends lost
  six later-failure retention checks. Those necessary guards remain present.
- Final focused verification passed 523 cases; the full suite passed 3337 with
  two platform skips and one existing constant-input warning. Ruff and source,
  tests, research and LEAN compilation passed. All 34 preserved official
  report/log/golden files retained their hashes. Packaging remained blocked:
  isolated dependency resolution was unavailable, and the supplied interpreter
  lacked setuptools for the offline build. Git staging failed because the
  sandbox refused `.git/index.lock`; the release manifest supplies local
  coordinator commit evidence.
- Final verification counts, environment, per-file hashes, acceptance coverage,
  local release identity and limitations are recorded in
  `reports/dividend_comparison_attempt.md`. Fresh CRITICAL reviews remain with
  the coordinator. Milestone 3 remains in progress and Step 4 retains its
  separate private-data owner gate.

## 2026-09-18 - PR221 delegated runner-outcome decision

- The owner delegated GROK-221-ADV-3's A/B runner-outcome decision through
  `coord/pr221_astra_decision_card.md`, SHA-256
  `63513da756d935defa77249899919c878b7bdf759593b04bc4e8e922642866ca`.
  Starting HEAD was `3cee36c3a335e69a21e29edd6246fc0421787ce2` on clean
  branch `codex/pr221-astra-outcome-decision`. One writer handled the
  bounded design/evidence scope.
- Chosen policy: diagnostic-only completion. Completed `MATCHED`,
  `MISMATCHED` and valid `INSUFFICIENT_EVIDENCE` results permit attempt
  `success` after the diagnostic evidence, report and terminal log complete.
  The affected economic acceptance claim remains blocked for a mismatch or
  evidence gap. `NOT_REQUESTED` preserves existing default report/log
  behavior. The repeated owner-choice gate is resolved; formal review and
  binding acceptance remain pending.
- The design now binds report replacement, ordered per-item retention,
  partial coverage, malformed request versus typed evidence deficiencies,
  existing input/source-date/overlay refusals, unexpected execution errors,
  logging failures and interruptions. The opt-in order is start, existing
  guards/simulation, comparison with per-item retention, prepared report
  replacement, then terminal success. A late logging failure remains an
  incomplete attempt even when a new report exists. Earlier negative
  evidence survives a later match.
- The accepted four synthetic economic choices, evidence boundary, fixture
  and timing/revision definitions, exact rational precision contract and
  D01-D47 matrix retain their baseline bytes. Source, schemas, frozen
  configurations, fixtures, official outputs and historical reports remain
  preserved. Comparison output supplies no accounting or signal feedback.
- Local design evidence passed 103 assertions, including 15 arithmetic
  witnesses, 22 lifecycle traces and 24 completion-order permutations.
  Seven isolated constraint removals each admitted a concrete regression;
  all guards were retained. The supported ablation outcome is no further
  design removal. These are producer design checks; future runtime
  enforcement remains unverified.
- Both current runners passed 44 retained scenarios. Injected partial report
  writes reproduced damage to previous bytes; injected terminal-log failure
  reproduced a new report with only a start record. These existing limits
  are recorded explicitly and motivate the future opt-in report-preservation
  requirements. Initial probe-import and prose-whitespace checker failures
  were corrected; their logs remain retained.
- Documentation QA passed 66 tests; focused consumer/split/event/overlay
  regressions passed 94 tests. The full suite passed 2908 tests with two
  platform precision skips and one existing constant-input warning. Ruff,
  compilation and offline build passed. The generated map matched baseline.
  `reports/pr221_runner_decision_attempt.md` records the policy, evidence,
  commands, environment, trade-offs and genuine remaining gates.
- Staging failed with exit 128 because `.git/index.lock` creation received
  `Operation not permitted`. No commit was created. Exact delivery bytes,
  SHA-256 manifests, replay evidence and final checks are released under
  `build/pr221-runner-decision-evidence/` for a Git-writable coordinator.
  Writer responsibility ends at that handoff. Fresh exact-head QA, two-seat
  CRITICAL review, binding acceptance and Step 3 implementation remain
  separate gates; this worker performed no publication or self-acceptance.

## 2026-09-17 - PR221 numeric precision/error contract repair

- Repaired `docs/synthetic_event_reconciliation_design.md` on baseline
  `3a040b67d874dc850772d8053fd8c15cc9e29060`. AUDIT-001 required a precision
  contract over the admitted positive finite binary64 domain. The match
  predicate now uses exact rationals from `to_rational(x) =
  Fraction(*float(x).as_integer_ratio())` and unrounded absolute tolerance
  `1/10^12`. Finite-rounding witness D41 (`P_p=1`, `P_e=1e16`, `D=1`,
  `A_p=1`, `A_e=1e16`) is `MISMATCHED` with exact delta `-1`; diagnostic
  binary64 delta is `0.0`.
- GROK-221-ADV-1: D04/D05/D44 are injected decimal `r_supplied` literals;
  D42/D43/D45 are explicit binary64 level literals with unrounded computed
  deltas. GROK-221-ADV-2: comparable rows carry `within_tolerance` or
  `return_difference`. GROK-221-ADV-4: D31 names `P_p`, `P_e`, `A_p`, `A_e`
  and `D`. GROK-221-ADV-3: diagnostic labels remain separate from existing
  exceptions and the M3-08 metadata API; Step 3 runner mapping of those
  labels onto attempt success or official-report replacement remains an
  owner-semantic question and is unset.
- Owner-approved synthetic economics are unchanged: pre-ex-date holder
  gross entitlement, zero withholding, theoretical fractional ex-close
  reinvestment, after-ex-close cutoff, and the 100/98/2 zero-return
  example bound to draft `a6a22e8a3f9007dfe439192aae1dd433d6a093f7`.
- Local stdlib checker recorded 110 assertions and five isolated guard
  restorations (binary64-only match, omitted supplied-level domain,
  rounded delta, collapsed injected/reconstructed literals, Boolean
  conversion). Supported ablation outcome is no design removal. Existing
  documentation QA passed 66 tests. Focused dividend/event guards passed
  94 tests. Full suite passed 2908 tests with two platform precision skips
  and one existing constant-input warning. Ruff, compileall, offline build
  and whitespace checks passed. `docs/repo_map.md` regenerated identically.
- Runtime, schemas, fixtures, official reports and
  `reports/dividend_design_attempt.md` are preserved. No comparator or
  schema implementation was added. Exact commands, log hashes and
  limitations are in `reports/pr221_precision_fix_attempt.md`. Formal
  CRITICAL reviews remain required on the new exact head.

## 2026-09-17 - Step 2 owner semantic acceptance for synthetic tests

- The owner accepted the convention presented in draft
  `a6a22e8a3f9007dfe439192aae1dd433d6a093f7` for synthetic tests only:
  pre-ex-date holder gross entitlement, zero withholding, theoretical
  fractional reinvestment at the ex-date close and an after-ex-close evidence
  cutoff. The prior-close 100, ex-close 98 and dividend 2 example retains its
  zero gross reference return and the existing dividend double-count refusal.
- Acceptance evidence is the coordinator record
  `coord/step2_semantic_acceptance.md`, SHA-256
  `b6ae3b63af80e7afda8dc72784ec69b8cecae7697bbbcf3aa562d43943d01ba1`.
  The current design records the resolved owner semantic gate. Independent
  CRITICAL reviews, exact-head QA, binding acceptance and implementation gates
  remain pending. The decision's scope is synthetic tests only.
- This metadata update preserves economic definitions, examples, matrix rows,
  runtime, schemas, historical reports and earlier engineering entries.
  The separate local report
  `build/dividend-design-evidence/owner-acceptance-qa.md` records design-check
  revalidation, documentation QA, diff and preservation checks, exact file
  hashes and version-management disposition. Existing design witnesses are
  revalidated; this owner-state update starts no new ablation loop.

## 2026-09-17 - Step 2 proposed synthetic dividend comparison

- Added `docs/synthetic_event_reconciliation_design.md` as an unaccepted
  Step 2 proposal on source HEAD
  `57035fbfe3f8495e6495feecb8afbc2664f3f237`. The single owner decision covers
  pre-ex-date holder entitlement, gross zero-withholding treatment,
  theoretical ex-close reinvestment and an after-ex-close evidence cutoff.
  The USD 100 -> USD 98 raw-price example plus USD 2 dividend gives 0%
  reference return; unchanged supplied total-return levels match that value.
- The note supplies independent hand arithmetic and 40 outcome rows covering
  numeric discrepancies, field bases, identity, missing anchors, revisions,
  repeated dates, duplicates, empty evidence, invalid inputs and unsupported
  events. An explicit future comparison request preserves the current M3-08
  metadata API and independent PIT-007 overlay refusal. Runtime, schemas,
  official configurations/reports, data access and publication remain outside
  this design attempt. Owner semantics and formal acceptance remain pending.
- Local evidence recorded 169 literal assertions, including 12 numeric
  scenarios, 40 matrix-row consistency checks and six isolated guard
  ablations. Each removed guard admitted an unsafe match; all six were
  restored, preserving the original proposal bytes. This is a supported
  no-change design outcome. Future runtime enforcement remains unverified.
- Existing focused regressions passed 94 tests. The full suite passed 2908
  tests with two platform precision skips and one existing constant-input
  warning. Ruff, compilation and the offline build with cached tools passed.
  `docs/repo_map.md` was regenerated. The attempt report records commands,
  environment, baseline identities, read scope, negative evidence and limits.
- Herdr inspection returned `PermissionDenied: Operation not permitted`.
  The inherited worker locator is workspace `w3`, tab `w3:tBS`, pane
  `w3:pDR`; actual pane rendering and native model settings require
  coordinator verification. QA output streamed through the active worker.
  Live remote verification failed at GitHub DNS resolution. These operational
  limits establish no unavailable-model claim and grant no permission bypass.
- Current process evidence incorporates the live v7.24 operating card's
  section 6 adaptive waiting correction: select supported waits or adaptive
  polling from task duration, progress, risk and intervention needs; prefer
  lightweight state checks, reconcile reports and processes on each wake,
  and maintain an active wait when notification-driven resumption is
  unverified. Completion notifications follow saved evidence and require
  recipient verification. Earlier historical incidents retain their bytes.
- `reports/dividend_design_attempt.md` owns the full local attempt evidence
  and owner decision. The worker stops at the proposed draft; CRITICAL
  reviews, binding acceptance and Step 3 implementation remain later gates.
- Local staging failed with exit 128 because `.git/index.lock` creation
  received `Operation not permitted`. The four-file draft remains unstaged
  at the source HEAD. The delivery manifest, complete patch and evidence
  manifest are saved under `build/dividend-design-evidence/`. Writer
  responsibility is released at final handoff for a Git-writable coordinator
  session to commit the exact bytes. Herdr notification remains unavailable
  under the same session-inspection restriction; the final response carries
  the full report and manifest locators.

## 2026-09-17 - Astra roadmap Step 1 split consumption proof

- PR #219 is merged at source HEAD
  `744f4922485b34317bb472e43bf5eb79e7f713e7`, as recorded in local Git
  history. This authorized increment implements Step 1 through tests and
  evidence on `codex/split-proof-20260918`.
- Added `tests/test_demo_split_proof.py` with 20 deterministic cases across
  Demo v0 and M3-01. Both actual pipelines establish equal-weight holdings
  before the golden's April 1-2 split interval. Independent committed
  expectations pin adjusted gross return, drift, turnover, and cost. The raw
  contamination counterexample pins -0.25 gross return, one-third turnover,
  and 0.00025 event cost. Initial deployment cost 0.001 is asserted separately.
- Tests preserve metadata equivalence, source prices/index/events, frozen
  configurations, the original split golden, and success/refusal attempt
  prefixes. Absent, malformed, and missing event dates and cash overlays
  preserve the previous successful report. Official reports/logs and runtime
  files retain their baseline bytes. The generated map records 216 test files.
- Tested source HEAD was `744f4922485b34317bb472e43bf5eb79e7f713e7` plus the
  new test with SHA-256
  `653d0e80146fed242c4574ddb7194601e0975d4d6e26231b2ef59737c757b12f`.
  Existing focused baseline: 78 passed. New proof and isolated ablation:
  20 passed each. Baseline archive suite: 2888 passed, two platform skips,
  one existing constant-input warning. Candidate suite: 2908 passed with
  the same skips and warning. Ruff and compilation passed. The default
  isolated build failed at dependency download because PyPI resolution was
  unavailable. An offline build using existing cached setuptools 84.0.0 and
  wheel 0.48.0 produced both distribution formats.
- The first candidate suite retained 102 failures: 101 from placing pytest
  temporary outputs inside the repository, where existing safety guards
  require external paths, and one stale generated-map count. Restoring
  pytest's standard temporary location and regenerating the map resolved
  these failures. Source guards and existing tests retained their bytes.
  The initial environment probe also retained its missing-setuptools result.
- Isolated ablation inlined the single-use event-value projection helper,
  reducing the test from 221 to 217 lines. All 12 value snapshots, 20 attempt
  logs, and 20 temporary reports matched after output-directory normalization.
  The simplification is retained; input capture, golden assertions, and
  refusal checks remain. Single-run timings provide no speedup claim.
- `reports/split_proof_attempt.md` records exact commands, environment,
  hashes, preserved failures, reconstruction instructions, limitations, and
  the next coordinator CI/review gate. This evidence covers one synthetic
  adjusted-series consumption proof. Full corporate-action reconciliation
  remains open, Milestone 3 remains in progress, and Step 2 design acceptance
  remains a separate owner semantic gate. Historical language exceptions
  retain their immutable bytes; all prose added in this increment is English.

### PR #219 process incidents carried by the canonical writer

- **Visibility incident, P1:** `coord/pr219_visibility_incident.md` records
  four minutes of empty output from a non-interactive Pi reviewer. The
  coordinator retained the empty attempt, stopped the original process,
  verified its exit, and replaced it with an interactive TUI review in the
  same tab. Visible prompt delivery and live response were verified. The
  operating correction requires interactive review and verification of both
  submitted task and live response after startup settles. Shell command
  display and an empty output file provide insufficient visibility evidence.
- **Continuation incident, P1:** `coord/continuation_correction.md` records
  the coordinator ending a turn while that authorized review remained active.
  The resumed coordination captured the final MATERIAL 0 / ADVISORY 0 body
  for candidate `ee98ee674fba1d86b66037c3f81bfbcf1ff69355`, with CI run
  `35296802364` passed and the independent clone clean. The existing
  controller's Waiting And Follow-Up section owns continued bounded waits,
  evidence reconciliation, and advancement through the authorized scope.
  This entry records the incident and recovery under that existing policy.
- The incident records' pending-review and pending-merge statements describe
  their historical checkpoints. The subsequent local PR #219 merge at
  `744f4922485b34317bb472e43bf5eb79e7f713e7` supplies this increment's baseline.

### Local version-management handoff

- Final documentation regression: 66 passed. Ruff passed again. Ablation
  reconstruction reproduced the saved baseline bytes. The baseline manifest
  comparison confirmed the complete engineering-log prefix and every other
  pre-existing tracked file except the generated map count remained intact.
- Local staging failed with exit 128 because `.git/index.lock` creation
  received `Operation not permitted`; the session exposes `.git` as read-only.
  The four-file change remains unstaged, with current HEAD
  `744f4922485b34317bb472e43bf5eb79e7f713e7` and no new commit. The complete
  delivery patch and QA evidence remain under `build/split-proof-evidence/`.
  Writer responsibility is released at handoff. A Git-writable coordinator
  session owns the local commit and subsequent exact-head CI/review gate.

## 2026-09-16 - M3-08 event-date membership and event-table disclosure

- Demo v0 and M3-01 accept an optional `event_table` DataFrame with a
  `DatetimeIndex` of event dates. The existing dividend-policy module checks
  each timestamp against the declared source index. Absent or missing dates
  and untyped indexes are refused; repeated dates and empty typed tables pass.
  Event values remain opaque metadata. Prices and held returns stay unchanged,
  and the existing PIT-007 cash-dividend overlay refusal remains active.
- Both official commands supply no independent event table. Both reports
  state that event-level reconciliation was not performed because no
  independent event table was supplied. Each official command appended
  attempt 5 with started/success records, preserving earlier log bytes.
  Report contents differ from baseline only in the event-policy sentence;
  metrics and relative log paths remain byte-identical. Frozen
  `DEMO_V0_CONFIG` is byte-identical to baseline.
- Added 21 deterministic cases for absent and malformed dates, empty and
  repeated-date tables, unchanged prices and held results, source membership,
  previous-report preservation, failure logging, and official reports.
  Baseline focused suite: 274 passed, 2 skipped. Initial new-case run:
  19 passed, 2 deselected. Expanded focused suite: 295 passed, 2 skipped.
  Full suite: 2888 passed, 2 platform skips, 1 constant-input correlation
  warning. All pytest runs used the owner-specified existing interpreter
  with `PYTHONPATH=src`. Repository-wide Ruff, compilation, map regeneration,
  and whitespace checks passed.
- Ablation removed one guard per isolated in-memory subprocess. Bypassing
  event-date refusal yielded 4 failed tests in each demo; bypassing the
  cash-dividend overlay refusal yielded 1 failed test in each demo. All
  source hashes remained unchanged. Both guards are retained. One small
  helper in the existing policy module implements membership; an adjustment
  engine has zero implementation footprint. The experiment establishes
  behavior and correctness; runtime and allocation costs remain unbenchmarked.
- M3-08 completes supplied-event date membership and explicit no-table
  disclosure. Full economic dividend/split reconciliation remains a separately
  scoped Milestone 3/4 task. Earlier dated entries preserve historical
  checkpoint wording. `reports/m3_08_attempt.md` records commands, outcomes,
  and ablation evidence. Delivery ends with a local implementation commit
  in the requested worktree and branch; the coordinator card stays untracked.

## 2026-09-16 - M3-07 calendar-day spans and invented-session refusal

- Demo v0 and M3-01 report adjacent normalized timestamp spans using
  `(next.normalize() - current.normalize()).days`: count pairs greater than
  one day and record the maximum; indexes with zero pairs report zero.
  The span helper lives in `research/source_row_lag.py`.
- Both run functions accept an optional declared `observed_index` and reuse
  `refuse_inserted_source_rows`. Official commands declare their generated
  price index as source. Panel timestamps absent from that source are refused;
  the existing helper also refuses dropped or reordered source rows.
- Every supplied observed bar stays in the pipeline, including Friday-Monday
  bars. Both official 756-row synthetic reports record 151 pairs spanning more
  than one calendar day and a maximum of 3 days. Session and holiday status
  remains unverified. Frozen `DEMO_V0_CONFIG` is byte-identical to the baseline.
  Report metrics and relative All-Attempt paths remain identical. Each official
  command appended attempt 4 with started/success records.
- Baseline focused suite: 259 passed, 2 platform skips. Initial expanded run:
  3 failed, 271 passed, 2 skipped; three-row Demo v0 fixtures lacked the warm-up
  anchor needed before two measured returns. Adding a preceding adjacent
  warm-up date to the integration fixtures preserved their expected span
  counts. The exact Mon/Wed/Fri unit fixture remains three timestamps.
- Final focused suite: 274 passed, 2 skipped. Full suite: 2867 passed,
  2 platform skips, 1 constant-input correlation warning. Changed Python files
  pass Ruff; `git diff --check` passes. Tests used the owner-specified existing
  interpreter with `PYTHONPATH=src`. `docs/repo_map.md` was regenerated.
- Ablation: isolated in-memory removal of span measurement yielded 10 failed,
  5 passed. Bypassing each demo's source refusal separately yielded 1 failed.
  Source hashes remained identical throughout these controls. Both features
  are retained; a market calendar and bar filtering remain outside this slice.
  The evidence covers M3-07 behavior and makes no performance-cost claim.
- Remaining Milestone 3 work is event-level dividend/split reconciliation.
  Earlier dated entries preserve their historical checkpoint wording. The
  attempt record is `reports/m3_07_attempt.md`; delivery is a local commit on
  the requested branch within the requested worktree.

## 2026-09-16 - MATERIAL-216-1 official report log paths

- Restored the repository-relative All-Attempt paths in `reports/demo_v0.md`
  and `reports/synthetic_multifactor_backtest_demo.md` by editing those lines.
  Byte comparison against `fd8d6d7` confirms all other report content,
  including metrics and unchanging-price lines, remains identical.
  `research/demo_v0.py`, including frozen `DEMO_V0_CONFIG`, remains identical.
- Added `tests/test_official_report_paths.py` to check both committed report
  files for their exact relative log lines and absence of `/var/folders`.
  Baseline: 2 failed. Corrected reports: 2 passed. Official demos were left idle.
- Ablation: removing each path correction in isolation yielded 1 failed and
  1 passed; both corrections were retained. Appending `/var/folders` elsewhere
  in each report also yielded 1 failed and 1 passed. Each control was restored.
  Verification covers committed report paths; runtime generation stays unchanged.

## 2026-09-16 - M3-06 unchanging-price segment reporting

- Added `research/unchanging_price.py` used by `python -m research.demo_v0`
  and `python -m research.synthetic_multifactor_backtest_demo`.
- An unchanging-price segment is a consecutive run of equal prices for
  one asset with length >= 2. Both comparison reports record segment
  count, assets affected, and max run length. Consecutive equal prices
  stay in the panel. The backtest uses every supplied bar.
- Frozen `DEMO_V0_CONFIG` remains seed 20260521, 20 assets, 756 rows,
  lookback 252, skip 21, ME, top_n 5, 10 bps, 0 slippage. Official
  commands stay `python -m research.demo_v0` and
  `python -m research.synthetic_multifactor_backtest_demo`.
- Calendar-alignment infrastructure and event-level adjustment checks
  remain later Milestone 3 layers. No private data, calendars, or new
  cost engines.

## 2026-09-16 - M3-05 broader historical windows

- Proved Demo v0 and the M3-01 three-factor backtest demo run on a longer
  synthetic panel of length `2 * DEMO_V0_CONFIG.periods` (1512) through
  `dataclasses.replace(..., periods=...)`. Official frozen `DEMO_V0_CONFIG`
  remains seed 20260521, 20 assets, 756 rows, lookback 252, skip 21, ME,
  top_n 5, 10 bps, 0 slippage. Official commands stay
  `python -m research.demo_v0` and
  `python -m research.synthetic_multifactor_backtest_demo`.
- The longer-window runs keep lookback 252, skip 21, ME rebalance, top_n 5,
  10 bps cost, and 0 slippage. Output is a synthetic diagnostic.
- Calendar-alignment infrastructure and event-level adjustment checks remain
  later Milestone 3 layers. No private data, calendars, or new cost engines.

## 2026-09-16 - AGENTS.md Ablation section is mandatory after each delivery

- Owner instruction: after every completed design or implementation, run an
  ablation experiment, remove unnecessary abstractions and design, and keep
  the simplest code that still meets current requirements.
- Durable rule: `AGENTS.md` now has a first-class Ablation section. The older
  Engineering bullet pointed at staged implementation only; the section covers
  every completed design or implementation. Preserve baseline, tests, and
  guards. A supported no-change outcome is valid.

## 2026-09-16 - Controller ablation: keep GitHub lifecycle, drop seats

- Question: does `docs/codex_long_running_controller.md` still need to exist?
- H1 delete-the-file: rejected. Unique owners remain Predecessor PR Gate,
  GitHub Review Lifecycle (Draft/Ready, exact-head CI, merge eligibility),
  Waiting And Follow-Up, and Protected Merge Eligibility. Structure tests pin
  those headings and exclusive tokens. The charter links the GitHub lifecycle
  section. Folding that into `AGENTS.md` would mix project invariants with
  GitHub state-machine steps.
- H2 strip copied seats: accepted. Reviewer routing, quota rotation, and
  named-model review-loop dispatch now live only in the live Herdr+Pi
  coordination standard. GitHub Code Review remains retired. Formal review
  remains valid only on a clean root at the exact current head.
- H3 drop duplicated ablation prose: accepted. Ablation experiments follow
  `AGENTS.md`; ABLATION dispatch lives in the coordination standard.
- Supported keep-file outcome: the controller remains the this-repo GitHub PR
  lifecycle owner.

## 2026-09-16 - AGENTS.md reviewer routing belongs to coordination standard

- Owner correction: `AGENTS.md` copied live reviewer seats, models, and
  quota-rotation steps. That copy fought the Herdr+Pi coordination standard.
- Durable rule: `AGENTS.md` owns repository invariants, research-safety review
  standards, and writing style. The live files in
  `Codex/Standards/herdr_pi_coordinator_v7_two_file/` own reviewer routing,
  quota, and review-loop dispatch. Do not copy those seats into `AGENTS.md`.
- GitHub Code Review remains retired. Formal review of this repository remains
  valid only on a clean root at the exact current head, never the producer
  worktree.

## 2026-09-16 - M3-04 PIT-007 no dividend double count

- Added `research/dividend_policy.py` used by `python -m research.demo_v0`
  and `python -m research.synthetic_multifactor_backtest_demo`.
- Held returns use the supplied price series only (`current / previous - 1`).
  A separate cash-dividend overlay on that series is refused. Frozen
  `DEMO_V0_CONFIG` is unchanged. No corporate-action engine was added.
- Killing tests cover a total-return / already-adjusted flat series: the
  held gross return matches the price ratio and stays below the
  price-ratio-plus-cash-dividend figure. Demo v0 and M3-01 refuse a
  supplied cash-dividend overlay and keep the comparison report unwritten.
- Event-level dividend and split reconciliation remains later Milestone 3/4
  work. No private data, calendars, or new cost engines.

## 2026-09-16 - Execute determined owner resolution without a second prompt

- Owner selected resolution 2 for PR #210 finding `M3-03-R1`: narrow the
  M3-03 completed claim. The first review turn recorded a fixer checklist
  and stopped. That stop is a P1 process failure under `AGENTS.md` Owner
  Corrections And Continuation: a determined next step is executed in the
  same turn.
- Continuation: this tree now applies that claim narrowing.

## 2026-09-16 - M3-03 claim narrowing after review

- Owner resolution 2 for `M3-03-R1`: keep the source-row lag proof and
  withdraw "silent bar insertion is refused" as an M3-03 completed fact.
- Demo v0 and the M3-01 demo keep the supplied observed index. Detecting
  invented sessions remains later calendar-alignment work. Frozen
  `DEMO_V0_CONFIG` is unchanged.
- Demo tests named as silent-insertion refusal now assert extra price rows
  versus configured periods through the existing source-row count check.

## 2026-09-16 - M3-03 source-row lag tests

- Added `research/source_row_lag.py` with observed-source-index checks and
  positional source-row lag used by `python -m research.demo_v0` and
  `python -m research.synthetic_multifactor_backtest_demo`.
- Signal lag counts observed source rows in the bounded accounting slice.
  A missing source row remains an omitted observation. Those demos keep
  the supplied observed index. Frozen `DEMO_V0_CONFIG` is unchanged.
- Killing tests cover a Monday/Wednesday/Friday gap and Demo v0 and M3-01
  gapped panels. Calendar-day lag of one day points at the omitted weekday;
  source-row lag uses the previous observed row.
- Broader historical windows, calendar-alignment infrastructure, invented-
  session detection, and adjustment-event checks remain later Milestone 3
  layers. No private data, calendars, or new cost engines.

## 2026-09-16 - M3-02 zero-volume and missing-bar refusal

- Added `research/bar_integrity.py` with fail-closed price and volume bar
  checks used by `python -m research.demo_v0` and
  `python -m research.synthetic_multifactor_backtest_demo`.
- Price bars must keep the configured row and asset counts and remain finite
  and strictly positive. A supplied volume panel must share those axes and
  remain finite and strictly positive.
- Pre-change probes showed Demo v0 accepting a dropped source row and an
  unheld first-row missing price, and the M3-01 demo accepting first-row and
  last-row missing prices when those cells were not held-trade endpoints.
  The new guards raise before momentum, combination, or backtest accounting.
- Killing tests cover missing, dropped, zero, and zero-volume bars and keep
  the comparison report unwritten. Frozen `DEMO_V0_CONFIG` is unchanged.
- The local CSV loader still accepts zero volume as loader-valid. Liquidity
  eligibility and volume-aware slippage keep their existing contracts.
- Date-gap calendar alignment and adjustment-event checks remain later
  Milestone 3 layers. No private data, calendars, or new cost engines.

## 2026-09-16 - M3-01 synthetic three-factor backtest demo

- Implemented `python -m research.synthetic_multifactor_backtest_demo`.
- Reused Demo v0 synthetic price dates and assets, the existing factor
  generator and 0.50 / 0.30 / 0.20 weights, existing winsorize/z-score/
  `combine_factors` helpers, and the existing long-only backtester
  (monthly top-five, 10 bps, 0 bps slippage labeled diagnostic,
  `after_close_signal_next_observed_close_v1`).
- All-Attempt Case Logging writes a `started` record before computation,
  then appends success, failure, or catchable interruption. Incomplete
  attempts remain visible.
- Mismatched price/factor axes and nonfinite factor values are refused.
  Silent fill, reindex, clip, drop, or repair is not applied.
- `python -m research.demo_v0` remains the official Demo v0 command.
  `python -m research.synthetic_multifactor_workflow_demo` remains the
  feature-only workflow.
- The three synthetic panels are artificial quality, reversal, and
  momentum fixtures. They are distinct from Demo v0 12-1 momentum and
  from fundamentals. No profitability claim. No private data. No new
  cost engines.

## 2026-09-16 - Unattended overnight continuation and Astra xhigh decisions

- Owner instruction: during authorized unattended overnight work, keep executing
  determined roadmap steps without waiting for the owner to type the next
  command. Decision-class questions go to GPT Astra xhigh. Stop only for a large
  unresolvable owner-semantic choice, missing authority, or a genuine blocker.
- Asking the owner to type an already-determined next command is a P1 process
  failure in that unattended session.
- Continuation invariant is in `AGENTS.md` Owner Corrections And Continuation.
- After each GPT Astra session, remaining weekly quota on the designated Astra
  ChatGPT CLI account is probed live. Remaining weekly quota below 15% pauses
  GPT Astra. Account addresses stay in private control.

## 2026-09-16 - DEMO206-01 All-Attempt interruption logging

- All-Attempt Case Logging now persists a `started` record before Demo v0
  computation. Incomplete attempts remain visible if a later outcome is absent.
- Catchable `KeyboardInterrupt` and `SystemExit` outcomes are recorded as
  `interrupted` and re-raised. Ordinary exceptions remain `failure`.
- If the attempt log cannot begin, Demo v0 stops before replacing the
  comparison report. Timing and cost math are unchanged.

## 2026-09-16 - DEMO-V0-001 synthetic vertical slice

- Implemented Demo v0 as the official synthetic vertical slice:
  `python -m research.demo_v0`.
- Reused existing `calculate_12_1_momentum`, `run_long_only_backtest`,
  accepted `after_close_signal_next_observed_close_v1` timing, undivided
  absolute-trade turnover, and frozen `SyntheticDemoConfig` values
  (seed 20260521, 20 assets, 756 rows, lookback 252, skip 21, ME, top_n 5,
  10 bps, 0 slippage).
- `python -m research.synthetic_momentum_demo` remains a legacy diagnostic.
- All-Attempt Case Logging appends every invocation, including failures, to
  `reports/demo_v0_attempts.jsonl`. This is lightweight demo logging, not
  charter Stage 4 ledger accounting.
- No profitability claim. No private data. No new factors, calendars, or
  cost engines.

## 2026-09-16 - Mandatory live coordination standard and visible Herdr review

- Owner correction: every coordinator and delegated worker reads the live
  two-file operating card in `Codex/Standards/herdr_pi_coordinator_v7_two_file/`
  (`coordinator.md`, `routing_table.json`) before dispatch or review. Required
  PR review runs in a new Herdr tab or pane from the coordinator workspace.
  GitHub Code Review remains retired. Coordinator-session hidden `codex exec
  review` is not a visible review seat. Reviewers do not run `herdr`.
- Incident: PR #205 review ran as `codex exec review` inside the coordinator
  session, then a later tabbed Codex session attempted `herdr tab list`.
- Continuation invariant is in `AGENTS.md` Startup And Sources and the review
  paragraph.

## 2026-09-15 - Standing publication after in-scope completion

- Owner correction: after an owner-requested in-scope repository change is
  complete, the coordinator opens the PR, completes required checks and review,
  and performs the eligible protected merge. Asking the owner to type "create PR" or
  merge is a P1 process failure. Herdr plus Pi coordination runs that lifecycle
  without continuous owner supervision.
- Incident: after writing the affirmative-style rule into `AGENTS.md`, work
  stopped at "reply create PR" instead of publishing.
- Continuation invariant is in `AGENTS.md` Authority And Scope and Owner
  Corrections. Mermaid/visualization guidance is in Writing Style And Syntax.

## 2026-09-15 - PROSE-007 Public and Private Consumer Consistency

- Executed PROSE-007 public and private consumer consistency corrections under
  `coord/prose_remediation_007.md` and independent static review `reviews/docs_006/report.md`:
  1. Private Addendum Clarification (F-001, F-002, A-001, A-006): Preserved the
     entire immutable byte prefix of the private goal addendum outside Git and
     appended an explicit dated current-interpretation clarification section.
     Clarified that Demo cost convention uses the existing engine convention
     (fixed basis points on undivided absolute-trade turnover plus explicit
     slippage assumptions; no second spread-plus-commission product and no
     duplicate add-ons to Track A proxies); withdrew the "without blocking
     algorithmic closure" date-gap clause in favor of the active fail-closed
     rule that scope-relevant unresolved gaps block affected interpretation
     (lag counts source rows, not calendar days; provider omission is not a
     verified non-session; no silent repairs); aligned feasibility with
     qualitative planning context outside Demo acceptance; and affirmed that
     absent accepted terminal evidence, the affected window blocks under PIT-006.
     Pointed at public North Star and roadmap for active goals, backlog, and Demo DoD.
  2. F-002 (MATERIAL): In `docs/current_roadmap.md`, updated the date-gap Status
     cell to state that calendar-alignment infrastructure can wait for synthetic
     Demo v0, while unresolved scope-relevant local-data gaps block affected
     interpretation (removing shorthand that suggested a caveat alone is the control).
  3. A-002 (ADVISORY): In `PROJECT_SPEC.md`, scoped vendor acquisition gates
     specifically to acquisition governed by the historical campaign contract,
     and pointed separately authorized local CSV use at explicit owner authorization
     and the real-data readiness audit.
  4. A-003 (ADVISORY): In `PROJECT_SPEC.md`, replaced the duplicated five-item
     Demo v0 acceptance list with the exact pointer to the single authoritative
     roadmap Definition of Done anchor; in `docs/codex_long_running_controller.md`,
     reiterated that detailed research specs live in PROJECT_SPEC while active
     Demo v0 DoD is owned exclusively by the roadmap anchor.
  5. A-004 (ADVISORY): In `docs/north_star.md`, clarified prospective Demo v0
     application of All-Attempt Case Logging while affirming that every actual
     attempted run retains its outcomes and negative evidence, without stating
     a present-tense requirement that implies existing sidecars are accepted Demo v0 runs.
  6. A-005 (ADVISORY): In `docs/project_overview.md`, aligned Recommended Next
     Direction to defer to `docs/current_handoff.md` next safe action/holds/STOP
     and roadmap Milestone 2 Demo v0, removing the independent bugfix-then-local-CSV queue.

## 2026-09-15 - PROSE-006 Contract Terms And Gate Namespaces

- Completed the interrupted PROSE-006 contract-term and namespace pass after
  the original Gemini writer assignment ended on individual quota. Preserved the
  in-scope partial working tree on `EXPERIMENT_LOG.md`, `PROJECT_SPEC.md`,
  `docs/codex_long_running_controller.md`, `docs/current_roadmap.md`, and
  `docs/north_star.md` (byte-identical to `coord/prose_006_partial.patch`) and
  finished the remaining active-text corrections from
  `coord/prose_remediation_006.md` and `reviews/docs_005/report.md`:
  1. F-001 (MATERIAL): Replaced the backlog date-gap restatement "next observed
     trade" with the accepted timing-contract term "next observed source row";
     lag counts source rows; missing provider rows are not treated as verified
     non-sessions; existing zero-volume or stale rows are not skipped.
  2. F-002 (MATERIAL): Disambiguated charter experiment/trial-ledger Stage 4,
     historical Track A Stage 4 G-2/PR 4, and Milestone 4 formal research in
     active Demo/logging prose; pointed `EXPERIMENT_LOG.md` at the ledger
     contract and charter, not `Stage 4 of docs/current_roadmap.md`; qualified
     Program Position G-2/incomplete/refusal bullets as historical Track A.
  3. A-001 (ADVISORY): Removed the timeless controller "current task is
     documentation enactment" ablation exemption; replaced the PROJECT_SPEC
     "this documentation task" parenthetical with a durable statement that the
     specification records no strategy-performance result and that synthetic
     fixture diagnostics remain permitted. Owner STOP remains in the handoff.
  4. A-002 (ADVISORY): Aligned North Star and the blocking cost row with existing
     fixed-bps cost on undivided absolute-trade turnover plus explicit slippage
     assumptions; no new spread-plus-commission product.
  5. A-003 (ADVISORY): Made the EXPERIMENT_LOG Demo logging instruction
     prospective for when Demo v0 runs exist; existing synthetic sidecars remain
     legacy diagnostics, not accepted Demo v0 evidence.
  6. A-004 (ADVISORY): Added All-Attempt Case Logging to the Milestone 2 table
     cell and pointed North Star detailed Demo v0 definitions at the actual
     Definition of Done section rather than exclusively at the coarse table.
  7. A-005 (ADVISORY): Aligned the handoff gate summary with the longer
     qualitative planning-only September 13 bullet; added a dated decision-log
     clarification without rewriting the original as-of body.

## 2026-09-15 - PROSE-005 Residual-Copy and Routing Convergence

- Applied residual-copy and routing convergence under `coord/prose_remediation_005.md`
  and independent static review `reviews/docs_004/report.md`:
  1. F-001 (MATERIAL): In `PROJECT_SPEC.md` and `docs/current_roadmap.md`, replaced the
     residual short floor summary with explicit canonical pointers to
     `AGENTS.md#research-safety-invariants` and the blocking backlog table
     in `docs/current_roadmap.md#imperfection-policy-and-lightweight-backlog`, explicitly
     clarifying that Demo v0 maintains All-Attempt Case Logging rather than Stage 4 complete
     ledger accounting.
  2. F-002 (MATERIAL): In `.agents/skills/real-data-readiness-audit/SKILL.md` and
     `docs/real_data_readiness_audit.md`, clarified that local CSV `diagnostic_ready` is a
     separately authorized exploratory path strictly outside mandatory Demo v0 acceptance
     (which is demonstrable on synthetic fixtures without private data). Updated public
     September 13 diagnostic descriptions in `README.md`, `docs/current_handoff.md`, and
     `docs/current_roadmap.md` to state that it provided qualitative feasibility and planning
     context only, outside Demo v0 acceptance, producing no strategy or profitability claims
     and no tradability, universe completeness, or pristine holdout proof.
  3. A-001 (ADVISORY): In `docs/project_overview.md`, reframed `## Final Objective` heading and
     body as `## Current Research-Platform Workflow` (building a reproducible simulation pipeline)
     and added `docs/north_star.md` and `docs/current_roadmap.md` to the governance documents list.
  4. A-002 (ADVISORY): In `docs/current_roadmap.md`, labeled remaining Track A operational sections
     (Parallel Dataset-Independent Protocol-Core Lane, Gate Completion Criteria, and Program Position
     `DIAGNOSTIC_READY` bullet) as historical protocol context; past-tensed the adjacent 37/37
     sentence in `PROJECT_SPEC.md`; and routed active gates in readiness documents to Primary Milestones
     Demo v0, with formal research promotion gates separate in Milestone 4.
  5. A-003 (ADVISORY): In `docs/current_roadmap.md` and `docs/north_star.md`, clarified that PIT-006
     handling enforces the accepted fail-closed outcome: no default last-price exit or zero payoff
     at asset disappearance, and if accepted terminal evidence is absent, the affected window blocks.

## 2026-09-15 - PROSE-004 Post-Adjudication Corrections: F-001 and Supported Advisories

- Post-adjudication documentation remediation following `adjudication/001/report.md`
  and `coord/prose_remediation_004.md`:
  1. F-001 (MATERIAL): Replaced the absolute sample-property wording "no survivorship bias"
     and bare shorthand with the operational selection rule from `docs/current_roadmap.md:135`:
     no historical eligibility selected by future listing continuity, future index membership,
     or survivor-cohort filters; unverified exploratory diagnostics remain explicitly labeled
     survivorship-biased; no claim of a survivorship-free universe until Milestone 4 formal
     lineage controls exist. Updated in `docs/north_star.md`, `PROJECT_SPEC.md`,
     `docs/current_roadmap.md`, and the private goal addendum.
  2. A-001 (ADVISORY): In `README.md`, explicitly marked Demo v0 as a target deliverable
     (not yet implemented), clarified that existing quickstart commands are legacy synthetic/fixture
     diagnostics (not acceptance of Demo v0), and noted that multi-factor examples remain available
     for workflow testing but outside the single-factor Demo v0 scope.
  3. A-002 (ADVISORY): Adopted `All-Attempt Case Logging` in `docs/north_star.md`, `PROJECT_SPEC.md`,
     `docs/current_roadmap.md`, and `EXPERIMENT_LOG.md`. Explicitly distinguished lightweight
     diagnostic run logging from Stage 4 complete immutable ledger accounting, while maintaining
     the mandatory recording of all attempted, failed, and negative cases without cherry-picking.
  4. A-003 (ADVISORY): Added "(historical protocol context)" to the Track A routing bullet in
     `docs/current_handoff.md`; converted the diagnostic exception in `PROJECT_SPEC.md` to past tense;
     scoped the closed result/performance gate in `docs/current_roadmap.md` to the historical Track A
     14-trial private bundle without restricting synthetic Demo v0 comparison reports; and added a
     historical-protocol banner to the test-pinned Track A PR 3 acceptance criteria section.
  5. A-005 (ADVISORY): Corrected the earlier narrative log claim of "19-row" imperfection backlog
     table to reflect the actual count of 17 data rows (8 Safe to Defer + 8 Blocking + 1 Prohibited
     in Current Repo) in `docs/current_roadmap.md`. Prior log entries remain intact as historical records.
  6. A-006 (ADVISORY): In the private goal addendum, aligned Section 2.3 sample honesty with F-001,
     removed "initial prototype validation" from Section 3, and titled Item 5 "Demonstrable on
     Synthetic Fixtures", with local private data noted as separately authorized exploratory diagnostics
     outside mandatory Demo v0 acceptance.
  7. A-007 (ADVISORY): In `AGENTS.md`, routed milestone definitions directly to `docs/current_roadmap.md`;
     in `docs/codex_long_running_controller.md`, qualified the research charter as preserved formal
     research evidence policy; and in `docs/project_overview.md`, added a concise banner pointing to
     `docs/north_star.md` for active direction while distinguishing research simulation from the
     ultimate automated trading aspiration.

## 2026-09-15 - [SUPERSEDED] Owner workflow alignment: mandatory ablation, automatic continuation, and review standards

- Status: Superseded by the live V7.23 coordinator entry below. Preserved as same-day record of earlier owner instructions prior to v7.23-draft reconciliation.
- The owner established explicit workflow and review requirements:
  1. Mandatory post-design and post-implementation ablation: after every completed
     design or staged implementation, conduct ablation experiments to remove
     unnecessary abstractions/design and aim for the simplest code sufficient
     for current requirements. Preserve baseline; test removals in isolation,
     compare behavior/correctness and relevant costs, keep justified
     simplifications and restore regressions. Do not drop necessary tests/guards
     or conceal failures just to reduce line count. Record removals, retained
     necessities and known limitations. A supported no-change outcome is valid.
     Ablation revalidation itself is not an infinite recursive ablation loop.
  2. Automatic continuation: after the current task is complete, automatically
     execute the next clear, already-authorized step in the same turn without
     stopping to request repeat permission. Continue through ordinary
     QA/review/remediation waits; stop only for a genuine blocker, a necessary
     owner decision, or additional authority. A plan does not authorize
     push/PR/merge, private data, new paid services, credentials or trading. Do
     not end a turn merely on dispatch acknowledgment while delegated work is
     outstanding.
  3. Review policy reconciliation with live V7.22: required permanent review
     lanes are STANDARD (1 fresh independent reviewer: fresh Grok latest XHigh)
     and CRITICAL (2 fresh independent reviewers: fresh Grok latest XHigh plus
     GPT Astra latest High). Independent exact-candidate read-only review, QA
     first, material findings block. GitHub Code Review remains retired. The
     current owner no-GPT / lsgz:1 exception is session-scoped, not permanent
     policy.
  4. Quota and cleanup safeguards: designated ChatGPT CLI account rotation
     before Fable/Grok; pre-round Herdr tab inspection (skipping is P1);
     session-only Antigravity `--dangerously-skip-permissions` without mutating
     global settings.
- Historical note: older engineering log entries below from 2026-09-05 and
  2026-09-06 record past operational incidents and instructions during PR #197-#200
  (e.g., legacy `@codex review` hosted connectors, 3-strike rounds). They are
  preserved as immutable dated history; current active policy is governed by
  AGENTS.md and docs/codex_long_running_controller.md under live V7.23 standards.

## 2026-09-15 - PROSE-003 Remediation: Invariants, Goal Routing, and Backlog Deduplication

- Addressed the two MATERIAL (F-001, F-002) and four ADVISORY (A-001 through A-004)
  findings from REVIEW-002:
  1. F-001 (MATERIAL): Expanded the Research Safety Invariants in `AGENTS.md` to
     explicitly distinguish deferrable comprehensive SEC entity lineage from
     never-deferrable boundaries: fail-closed ticker reuse / identity
     mis-stitching prevention (PIT-005), no default last-price exits or zero payoff
     at asset disappearance (PIT-006), no dividend double counting (PIT-007), and no
     incompatible price/volume dollar turnover calculations.
  2. F-002 (MATERIAL): Separated governance and goal-routing roles into unambiguous
     sentences in `docs/codex_long_running_controller.md` (Select And Bound The Stage)
     and `docs/research_method.md`. Active product goals are owned strictly and
     exclusively by `docs/north_star.md`; `PROJECT_SPEC.md` provides detailed
     research specifications; `docs/current_roadmap.md` owns stage sequence, status,
     and the authoritative imperfection backlog; `docs/research_program_charter.md`
     remains preserved historical formal evidence policy; and
     `docs/eodhd_sp500_diagnostic_campaign_contract.md` is preserved historical
     protocol context, neither serving as a source of current goals nor a Demo v0
     delivery blocker.
  3. A-001 (ADVISORY): Added the internal and provider date gaps row to the
     canonical imperfection backlog in `docs/current_roadmap.md` with explicit
     impact, current handling (no silent bar insertion; next-observed-close skips
     gaps without validating unknown provider omissions; scope-relevant unresolved
     gaps block affected interpretation), and revisit trigger (Milestone 3).
  4. A-002 (ADVISORY): Removed the false `(PIT-005)` citation from the
     future-membership selection & survivorship backlog row in `docs/current_roadmap.md`,
     preserving PIT-005 exclusively for ticker reuse and listing-episode stitching.
  5. A-003 (ADVISORY): Deduplicated milestone and backlog ownership.
     `docs/current_roadmap.md` is established as the sole canonical owner of the
     five-milestone sequence and the complete 19-row imperfection backlog table.
     `PROJECT_SPEC.md` and `docs/north_star.md` replaced duplicate full tables/lists
     with precise pointers, retaining Demo v0 acceptance criteria and mandatory
     all-attempt accounting. Stale dual-ownership wording was updated.
  6. A-004 (ADVISORY): In `PROJECT_SPEC.md`, labeled Demo v0 under Operational Modes
     as an unimplemented target for Milestone 2, removing present-tense capability
     claims. Scoped the "no performance calculation" statement to unauthorized
     real-data and result-bearing calculations without restricting synthetic
     fixture diagnostic accounting.
- Preserved all immutable historical files, charter bytes, and private addendum
  hash (`e327e5b5885e9da5eee1880a50eab3941061b47905940d4ffbf7b07aa46db946`).

## 2026-09-15 - Live V7.23 coordinator policy, North Star routing, English standard, and explicit STOP boundary

- Re-read live policy files under coordinator standard V7.23-draft: NORMAL lane
  has no mandatory formal review seat (coordinator verification); STANDARD and
  CRITICAL reviewer routing remains table-owned in routing_table.json. Preserved
  task lane and session no-GPT waiver.
- Preserved `docs/research_program_charter.md` byte-identical to baseline as
  formal research evidence policy, honoring the hash-pinning in
  `tests/test_ledger_track_b_v7_design.py`.
- Created `docs/north_star.md` as the single active product-goal source,
  defining automated stock selection and trading as the ultimate aspiration,
  demo-first delivery (Demo v0 vertical slice), five primary milestones, and the
  lightweight backlog of deferred imperfections.
- Enacted the durable English-only documentation standard across all newly
  authored or edited equity-factor-research documentation (public docs, AGENTS,
  skills, logs, private addenda, handoffs, and reports). User-facing chat may
  remain in the user's preferred language.
- Enacted explicit owner STOP directive: development stops after completing this
  documentation/log task, verification checks, and GitHub version management.
  Demo v0 implementation and market data execution are deferred to separate
  authorized tasks.

## 2026-09-08 - Pearson IC golden binary64 portability

- Linux Python 3.11 CI run 34259791376 failed nine `check_exact=True` Pearson
  cells in `tests/test_ablation_ic_golden.py` against macOS-captured
  `tests/fixtures/ablation/ic_baseline.json` (ULP-only, e.g.
  `0.5582304349117684` vs `0.5582304349117682`). Spearman and
  `src/features/diagnostics.py` were not implicated.
- Pearson fixture inputs and expecteds were replaced with finite binary64
  dyadics so Linux 3.11 and macOS 3.12 produce identical Pearson bits. Case
  count, NaN-mask coverage, min_periods, method split, and Spearman
  `atol=1e-12` are unchanged. Production IC arithmetic was not changed.
  Pearson tolerance was not added.
- Local macOS Python 3.12 cannot prove Linux 3.11 identity; the dyadic
  construction is the portability argument.

## 2026-09-08 - Restore eligible-row C10b batch-path guard

- Checkpoint 001 removed `assert rank_indexes and corr_indexes` from
  `test_mixed_rows_rank_only_eligible_dates`. That was not formatting: it
  let a wholesale row-loop rollback pass the remaining subset check. The
  assertion is restored unchanged from
  `runs/red_b1_eligible_rank/input_source_1.py`
  (`065354ffa35382045b597ae4deea0d1195c60610b7420a30adcb4191cad02046`).
  Baseline is expected to fail this mechanism control while still passing
  numerical/public-contract checks. No runtime algorithm change. Prior
  checkpoint source/report/manifest remain frozen.

## 2026-09-08 - B2 eligibility-local Rank IC repair of C10b tiny-fixture overhead

- Bounded FIX-B2 repair keeps C10b pair-mask then average-rank Spearman
  batching. After public validation, Spearman now ranks and correlates only
  rows that already meet the existing `min_periods` pair-count gate. All-ineligible
  panels return a NaN series without `DataFrame.rank` or `corrwith`. Pearson,
  public error ordering, axes/dtypes/names and NaN masks are unchanged. No
  public switch, size threshold, dependency or Pearson rewrite is introduced.
- New deterministic tests in `tests/test_ablation_c10b_eligible_rank.py` cover
  all-ineligible and empty-valid-pair rows, mixed eligibility, min_periods
  boundaries, tied/constant/missing data, reused Spearman goldens, and invalid
  inputs before batch work. Intended RED on frozen B1 is 6 failed / 30 passed
  (`red_b1_pythonpath`). Repair GREEN is 36 passed. Original diagnostics,
  IC golden and defensive checks remain passing.
- Isolated pytest root `repair_b2/isolated_qa` now proves
  `features.diagnostics.__file__` and loaded SHA-256 at session start, after
  collection, and in the session fixture. Earlier absolute-path runs against
  `work/tests` are retained as source-binding failures. Bound RED is frozen B1
  6 failed / 30 passed; bound GREEN is this repair 36 passed; bound baseline
  36 passed without `DataFrame.rank` on ineligible rows.
- Focused seven-triple samples and the interrupted 18-case matrix are retained
  as recorded, not quiet-window acceptance. A live host sample showed unrelated
  GUI load; fixture wall variance does not establish that the tiny regression
  is fixed. New benchmark/resource batches are held for a renewed coordinator
  QA_WINDOW_CLEAR. Conditional acceptance of any residual fixture cost belongs
  to the coordinator under owner instruction, not this producer.

## 2026-09-08: Round 2 Whole-Codebase Ablation (Historical B2 Acceptance & Initial C1 Evidence Checkpoints)

- **Status:** B2 Implementation Accepted (Plan A2); Initial C1 Integration Checkpoint QA Complete (124 Executions, 36 Triples, 7-Triple Campaign Cohort Evaluated); Three B2 Static Reviews Complete (3 Open Advisories Preserved); Gates for Later Final Candidate (Fresh Exact-Candidate QA, Fresh Static Reviews, Local Codex PR Review, Linux/Python 3.11 CI) and Owner-Authorized Separate Branch/PR Publication Pending (Live Checks Belong in Eventual PR Gate Record); Merge, auto-merge, deployment and main pushes are not authorized.
- **Baseline Commit:** `6ee193c9bb43f8290b3e09396fd241fec32df695` (439 files, manifest `70237d678616cd309632117cac062dba9d24d63f29d9fd97361b29a4b2146dc4`).
- **Review Candidate Checkpoint (B2):** `3e006260952521eac66b62dcaf4527fc867e453e04b8fbd7af180ea1e4a95392` (448 files, candidate source manifest `fdfd4d7c8533bd6190171fa679ac4acc52a61ca6cb504427c92e9d3a932a28ac`).
- **Initial Integration Checkpoint (C1):** `713bba95e393514720973ca2fcb58b70cba23d8d` (tree `359090fbca29034648307ab7740b776f0122eff6`, parent `6ee193c9bb43f8290b3e09396fd241fec32df695`, 483 tracked files, initial churn 53 files / +89,521 / -55, not final PR churn; runtime/test bytes identical to B2; documentation/evidence composition differs).
- **Executed Environment:** macOS 27 arm64, existing isolated Python 3.12.14 virtual environment, NumPy 2.5.2, pandas 3.0.5, SciPy 1.18.1, pytest 9.1.1, Ruff 0.16.6. Numerical library threads locked to 1.

### Scope & Architectural Changes
This ablation round completes the implementation and machine verification of seven accepted architectural simplifications across six runtime files:
1. `src/campaign/runner.py` (C13 + C01c): Per-execution memo of cost-independent interval return maps (`_held_map` / `_held_return` lookups, `C13`) and execution-owned anchor date indexing (`C01c`). Per-trial costs, holdings, and validation state remain strictly isolated.
2. `src/ledger/schema_registry.py` (C02): Consolidated redundant structural schema traversals within single validation calls while preserving packaged schema authority, release isolation, and transactional event validation.
3. `src/backtest/portfolio.py` (C04b): Empty-axis preserving column iteration in source provenance capture, guaranteeing exact Nx0, 0xM, and 0x0 shape invariants (`((), ())` on 2x0 input), original/current digests, and wide/nullable scalar typing.
4. `src/backtest/metrics.py` (C05): Direct array access for validated numeric episode accounting, preserving chronological episode state transitions, fees, slippage, and terminal-open exclusions. C05 retains episode loops while replacing DataFrame scalar lookups.
5. `src/features/validation.py` (C12): Canonical eligible-only label endpoint gathering after split reconstruction, batching endpoint gathering and vectorized division to eliminate repeated scalar indexing (baseline already restricted computation to eligible rows).
6. `src/features/diagnostics.py` (C10b): Vectorized Spearman Rank IC batching with eligibility-local gating (B2 repair, checking valid asset-pair counts within each date row) while keeping baseline Pearson correlation byte-exact; ONLY Spearman receives the 1e-12 gate; Pearson, public axes, dtypes, names, NaN masks, and error order stay exact in tested contracts.

### Code Churn Summary (Pre-Publication Checkpoint)
- **Production Python (`src/`):** 109 added / 52 deleted across 6 files (+57 net lines).
- **Test Python (`tests/`):** 838 added / 0 deleted across 6 files (+838 net lines).
- **Golden Fixtures (`tests/fixtures/`):** 30,325 added / 0 deleted across 3 files (+30,325 net lines).
- **Documentation & Controls:** 148 added / 2 deleted across 3 files (`AGENTS.md`, `docs/engineering_log.md`, `docs/repo_map.md`; +146 net lines) before publication material.
- **Repository Membership:** 439 baseline files → 448 candidate files (+9 added files).

### Measured Performance & Tradeoffs (Producer Matrix: 18 Cases, 126 Triples)
- **Core Speedups (Median Wall Clock):**
  - Campaign 504×100: **13.052×** speedup (18.812s → 1.441s; -17.371s, -92.34%; cProfile calls 622.5M → 34.6M).
  - Generic Backtest 504×100: **2.425×** speedup (2.217s → 0.914s; -1.303s, -58.77%); 160×12: **1.572×** (151.9ms → 96.7ms; -55.3ms, -36.37%).
  - Feature Labels 1260×100: **2.883×** speedup (99.7ms → 34.6ms; -65.1ms, -65.32%).
  - Sparse Diagnostics 504×100: **2.353×** speedup (183.3ms → 77.9ms; -105.4ms, -57.50%).
  - Research Sweep 160×12 (8 cases): **1.586×** speedup (1.243s → 0.783s; -459.1ms, -36.95%).
  - Ledger Transactions (Paths A & B): **2.237× – 2.239×** (197ms → 88ms; -109ms, -55.3%); with +1,000 extra records: **1.667× – 1.684×** (271ms → 161ms; -109ms, -40.0% to -40.6%).
  - Schema Registry (30 Validations): **2.457×** speedup (596.9ms → 242.9ms; -354.0ms, -59.30%).
- **Adverse Observations & Memory Tradeoffs Disclosed:**
  - Independent campaign repetition 1: In the single initial independent triple, B2 was +0.151737s (~+10.8%) slower than B1 in wall time (1.558791s vs 1.407054s; CPU 1.557491s vs 1.405663s; baseline wall 18.091250s). This single observation qualifies B1-preservation statements; equal runner bytes do not prove host noise; recurrence/cause remain unresolved pending final integration QA.
  - Minor B1-to-B2 shifts observed on large cases: `labels_1260x100` B2 median is +0.353ms (+1.03%) slower than B1; `sweep_160x12_eight_cases` B2 median is +8.145ms (+1.05%) slower than B1; `campaign_504x100` B2 is +9.4ms (+0.66%) slower than B1. Matched serial order mitigates confounding within pairs, but host activity varies over time; observed values are reported directly without causal speculation.
  - Vectorized allocation costs: `labels_1260x100` tracemalloc peak increased +57.9% (+1,714,822 bytes) to 4.68 MB; `diagnostics_504x100_sparse` tracemalloc peak increased to peak 14.6× baseline (+3,713,984 bytes) while process peak RSS dropped 40.2% (-65.2 MB). Mechanisms provide plausible context, not isolated causal proofs.
  - Unprofiled campaign peak RSS: In `campaign_504x100` measured executions, median process peak RSS rose slightly: baseline 309,526,528 bytes, B1 310,706,176 bytes, B2 311,394,304 bytes (+0.60% vs baseline, +0.22% vs B1), preserving the adverse finding across unprofiled and instrumented runs.
  - Fixture resolution: Committed 4×3 fixture median is 44.47 ms in B2 vs 46.24 ms in baseline and 50.92 ms in B1 (7/7 pairs faster than B1, a 1.145× speedup; 6/7 faster than baseline).

### Test Discipline, Source-Binding & Verification Lessons
1. **Source-Binding Verification:** To prevent test harness path hijacking from repository root `pyproject.toml` `pythonpath`, the producer ran under `repair_b2/isolated_qa/` using isolated `pytest.ini` and conftest hooks, while independent QA under `qa/independent_b2/` used `-p independent_binding -o pythonpath=` with postcollection hooks asserting both module `__file__` and function `__code__.co_filename` matched expected candidate paths.
2. **Restored Mechanism Assertions:** Checkpoint 001 omitted `assert rank_indexes and corr_indexes`. Checkpoint 002 restored the assertion byte-for-byte: baseline fails as an expected mechanism control (1 failed, 35 passed), B1 fails ineligible ranking (6 failed, 30 passed), and B2 passes completely (36 passed, exit 0). No assertions or tolerances in the current candidate were weakened.
3. **Independent Population Structure:** Independent execution series under `qa/independent_b2/` comprises 106 separate executions (full suites 2,573 / 2,722 / 2,758 passes with 2 platform skips; 9 rejected controls; 30 fresh triples across 18 scopes). A separate 24-process cohort (`independent_b2_imports`) verified 7 fresh import triples plus 3 warmups across 11 first-party modules (medians: baseline 0.205355s, B1 0.206648s, B2 0.205939s).
4. **Initial C1 Integration QA & Repeated Campaign Cohort:** Independent C1 execution QA, recorded in the supplemental public evidence (with raw runs preserved in local execution archive `qa/independent_c1_001`), comprised 124 separate executions (full suites 2,573 / 2,722 / 2,758 passes with 2 platform skips; 9 negative variants reproduced exact failure nodes; bound new guards baseline 1 failed/35 passed, B1 6 failed/30 passed, C1 36 passed). It evaluated 36 fresh triples across 18 scopes (7 triples each for `fixture_all_configured`, `diagnostics_504x100_sparse`, and `campaign_504x100`; 1 triple each for the other 15 scopes; campaign 7 are a subset of 36, separate from earlier populations).
   - *Repeated Campaign 504 Medians:* Baseline wall 17.828260s / CPU 17.810254s; B1 wall 1.411179s / CPU 1.409800s; C1 wall 1.414200s / CPU 1.412997s.
   - *Campaign Paired Behavior:* Ratio of wall medians is +0.214059%; CPU medians +0.226770%. C1 was slower than B1 in 5 of 7 wall pairs and 6 of 7 CPU pairs; largest observed paired wall increase was +3.858665% (rep 5: 1.470304s vs 1.415677s). All 7 samples are published in supplemental public evidence (`docs/ablation_evidence/round2_integration/summary.json`). Overlapping ranges do not prove equivalence or that regressions are eliminated; the original adverse B2 single triple (+10.8% slower; baseline wall 18.091250s) remains visible and preserved.
   - *Independent Reproduction Smoke Execution:* Documented reproduction commands were independently smoke-executed on C1 using trusted git archive baseline and HEAD, runtime-only B1 reverse patch with 6 verified source hashes, concrete path substitution with `-B`, and existing isolated interpreter/dependencies (no installation performed). Verified on `diagnostics_504x100` (all 3 CLI pair comparisons and Python alternative PASS).
   - *Source-Binding & Packaging Checks:* 3 fresh import processes (one process for each: baseline, sealed B1, and C1) verified module/function origins across 11 modules each. No-install build from trusted C1 export verified wheel (55 Python members) and sdist (137 Python members) with 20 packaged schema/checksum resources.
   - *Diff Cleanliness Check:* `git diff --check` returned 2 with 78 diagnostics bound to archived patch context, Markdown hard breaks, and test EOF blank (not a clean check; no patch/test normalized or removed).

### Current Limitations & Downstream Final Candidate Gates
- Current runtime verification is strictly limited to macOS 27 arm64 / Python 3.12.14.
- Isolated distribution build (`platform_build_002`) verified syntax compilation and Python 3.11 AST grammar parsing across 161 files, with valid wheel (55 Python members) and sdist (137 Python members) containing all 20 package resources in `src/ledger/schemas/` (JSON schemas and checksum sidecars); however, Linux / Python 3.11 **runtime CI remains pending** (prior PR202 Linux fixture failures were corrected prior to baseline, but current B2 candidate execution on Linux/3.11 is unverified).
- **Implementation & Review Status:** The coordinator has formally accepted exact frozen review candidate `3e006260952521eac66b62dcaf4527fc867e453e04b8fbd7af180ea1e4a95392` (source manifest `fdfd4d7c8533bd6190171fa679ac4acc52a61ca6cb504427c92e9d3a932a28ac`, 448 files) as the implementation input to controlled integration under accepted binding plan A2 (recorded in local coordinator archive `coord/decision_implementation_b2.md`). Three eligible mutually blind reviews (GPT-6-Astra medium normal/default, Grok-4.6 xhigh, Gemini-3.8-Flash high) reported zero MATERIAL findings. (A prior Gemini attempt was excluded for a prohibited native self-transcript read-boundary violation; metadata-only observed return, no peer-text exposure; preserved in local coordinator archive `coord/agy_b2_exclusion.json` as internal audit history, not a published repository artifact).
- **Open Advisories Preserved:** Three advisories remain OPEN: `B2-GPT-ADD-001` (original independent campaign single triple +10.8% wall time slower than B1; recurrence/cause unresolved; follow-up 7-triple cohort on C1 evaluated with wall median +0.214059% and CPU +0.226770% vs B1, 5/7 wall pairs slower, max increase +3.858665% in rep 5); `ADVISORY-B2-GROK-001` (fixture matrix002 pair 4 slower 0.897ms than baseline); and `ADVISORY-B2-GROK-002` (named B1-to-B2 slower-pair counts, medians, and allocation/RSS tradeoffs preserved).
- **Gates Applying to Later Final Candidate:** Initial clean worktree integration checkpoint (commit `713bba95...`) and initial C1 integration QA are complete. Initial C1 whole-commit QA does not imply acceptance of changed final bytes. Any later assembled final candidate (incorporating documentation updates) requires fresh exact-candidate QA before fresh reviews, followed by fresh exact-candidate static reviews, local latest/high normal Codex PR review, and Linux/Python 3.11 runtime CI. Live publication head and check verification belong in the eventual PR gate record rather than this historical checkpoint log. No integration PR acceptance, Codex PR review, Linux CI, or publication has occurred at this checkpoint. The owner has authorized a separate branch/PR after the required gates; merge, auto-merge, deployment and main pushes are not authorized.

## 2026-09-07 - Seven accepted ablation components applied as one B1 candidate

- The accepted ordered implementation changes six runtime files: registry
  traversal in `ledger/schema_registry.py`; public-preserving empty-axis/column
  snapshots in `backtest/portfolio.py`; validated episode-array access in
  `backtest/metrics.py`; per-execution return preparation and owned anchor
  indexes in `campaign/runner.py`; eligible-only label gathering in
  `features/validation.py`; and batched Rank IC with the original Pearson path
  in `features/diagnostics.py`. No authority, calendar, cost, missingness,
  provenance, canonicalization or frozen-byte policy is changed.
- The producer retained baseline, single-direction and composed checkpoints in
  the separate task's `evidence/phase_b1`. Stage checks pass: 1437 for C02;
  416 plus two unchanged platform skips for separate/composed backtest changes;
  233 for separate/composed campaign changes; and 486 for separate/composed
  feature changes. The original fresh baseline has 2573 passes and two skips.
- The added 149 deterministic regressions use committed synthetic baseline
  oracles and cover public empty axes/digests, mixed scalars, source/catalog
  mutation, canonical split and JSON checks, direct-constructor cache ownership,
  per-execution preparation and exact Pearson/numerically bounded Rank IC.
  All nine rejected controls are detected in isolated copies. Historical A1/A2
  artifacts and every original test/fixture remain unchanged.
- Full raw campaign artifacts/attempt state, reopened ledger tables, backtest
  outputs and labels match baseline in the stage comparisons. Sparse Rank IC
  differs by at most 5.551115123125783e-17 in the stage replay; the accepted
  absolute bound remains 1e-12 only for Rank IC, with exact Pearson and masks.
  In the feature stage's checked scope, C10b changes 25 constant-input warnings
  to none; this warning-frequency difference is recorded explicitly.
- Whole-candidate verification and resource distributions are recorded in the
  separate ablation task's `reports/implementation_b1.md` and
  `evidence/phase_b1`, with an exact candidate identity. This entry records the
  applied components and stage evidence; independent implementation verification,
  three fresh structural reviews and acceptance remain separate gates. No
  release readiness, publication or whole-round completion is asserted.

## 2026-09-07 - Accepted whole-project ablation B1 implementation start

- Coordinator decision accepts plan SHA-256
  15730920f183af8669f760cd606266626a2469bc6cbf60129da16fa41b99c663
  with the bound authority-attribution clarification. The coordinator, not the
  owner, issued A2's measurement-window clearance; that operational clearance
  was not an owner policy waiver. Historical reports remain unchanged.
- The accepted P1 completion-calibration and P2 public-boundary patches are now
  applied in this clean baseline-derived implementation candidate. Public C04
  remains withdrawn; independent feasibility resolved the counterexample for
  C04b only. Implementation acceptance remains a separate gate.
- Review-process lesson: report actual completed inspection and implementation
  scope. Native metadata queries, source-plan assertions, file names and partial
  reads do not establish full-source review, independent verification or scope
  completion. Record completed commands, read depth, preserved failures and
  remaining limits separately from intended work. Do not rewrite the deferred
  unrelated mainline advisory A2-GPT-001 or historical review records.
- B1 executes the accepted ordered components as one candidate, retaining
  baseline, single-direction and composed evidence under the separate ablation
  task's evidence/phase_b1. This start entry records governance/test preparation;
  subsequent implemented facts and measurements are recorded when completed.

## 2026-09-07 - P2 public provenance empty-axis ablation counterexample

- Independent QA-A-C04-EMPTY showed that the proposed C04 column iterator
  discarded empty row tuples for accepted Nx0 public provenance capture,
  changing original cells and state digest. The ordinary regression and
  mixed-scalar corpus missed the boundary; no financial corruption was shown.
- The sealed A1 artifacts and all passing/negative results remain immutable.
  C04 is withdrawn. A fresh baseline-derived C04b preserves the empty row
  tuples, with new public-boundary regression and paired feasibility evidence
  saved under evidence/phase_a2 in the separate ablation task root.
- The new regression passes baseline and C04b and fails C04. The public shape,
  scalar and mutation corpus compares original/current digests for both roles.
  The durable rule now requires testing upstream accepted shapes independently
  of downstream validation. A2 producer evidence is not independent acceptance
  or completion of implementation; correction replay and structural plan gates
  still apply. This entry is prepared externally for accepted implementation.

## 2026-09-07 - P1 whole-project ablation scope and completion correction

- The owner identified a P1 process failure: the prior pass inventoried the
  whole project but experimentally tested only five local hypotheses and
  retained seven net source-line removals. That local result did not fulfill
  the requested comprehensive code/design/efficiency/defensive-implementation
  ablation. Local QA or review success did not establish scope completion.
- The corrective second round investigates every runtime/subsystem boundary,
  ranks major alternatives, profiles synthetic end-to-end paths, and preserves
  isolated single-variable experiments, baseline results and negative evidence.
  A durable completion-claim calibration rule is recorded in AGENTS.md.
- Phase A records investigation and the binding implementation plan. Its
  PHASE_A_READY checkpoint pauses producer writes for independent plan QA and
  three-model acceptance. It does not record completion of the requested
  round; accepted implementation/ablation waves remain to follow.
- This entry and the rule were prepared as an external candidate patch during
  Phase A. Applying this patch belongs to the accepted implementation wave;
  no unrelated governance edits or original-checkout files were overwritten.

## 2026-09-07 - Common-sample fixture binary64 portability

- Ubuntu Python 3.11 CI on `4d4a0f58f5d28063d0e97f10b9a38fe357fd16b1` failed four
  exact `==` assertions: left-to-right `sum` of `0.01 + 0.0001 * i` over 60
  months is `0.012949999999999998`, while JSON `0.01295` is a different binary64.
  Local macOS Python 3.12 passed because builtin `sum` uses compensated addition.
- Fixture inputs/expected means were replaced with finite binary64 dyadics so
  naive and compensated sums match JSON. Opposite-sign common-positive versus
  all-valid-negative classification coverage is preserved. Production mean and
  classifier code were not changed.
- A first full local suite failed the existing numeric-literal conformance
  test on a `0.0` left-to-right sum seed. The helper now starts from the first
  value. That conformance test was not weakened.
- No 14-trial, D8, identity reopen, GitHub review, or real data.

## 2026-09-07 - Isolated A1 empirical code ablations

- The 439-file input snapshot was copied and hash-verified before seven
  independent, single-hypothesis ablations. Source changes were selected after
  executable comparisons using synthetic inputs and isolated HOME/TMPDIR paths.
- Retained three local simplifications: compact the identical registry profile
  initialization while retaining its explicit ten-version allowlist; return
  Alpha#012 arithmetic directly because its final missing-value mask is redundant;
  consume the existing immutable producer caveat tuple in the report registry.
  These remove 89 production-source lines in total.
- Per-ablation checks passed: 1427 ledger tests and 209 exact behavior observations;
  47 alpha/fixture/alignment tests and 251 exact observations; 10 reporting tests
  and 31 exact observations. Eight added boundary cases pass on the original
  baseline and the retained alpha variant.
- Rejected the rolling.rank substitution (first/dense and sparse-window behavior),
  cache deepcopy removal (nested mutation pollution in all ten versions), and
  Alpha#009 operator bypass (finite-input arithmetic overflow stopped raising).
  Existing tests alone missed the ranking and overflow regressions; the added
  tests kill both variants. The PIT CLI simplification remains unapplied because
  its changed package digest conflicts with the published artifact binding.
- The external EFR-ABLATION-A1 report retains all variant hashes, failed attempts,
  commands, outputs, combined-candidate QA, and coverage limits. This entry records
  local simplifications and the rejected hypotheses.

## 2026-09-06 - Public-safe Track B Path A/B first-checkpoint status

- Protected main at authoring:
  `425b7c88a6e049b63aa2ddeae8560fea08fda23e` after PR #199 Path A first
  checkpoint and PR #200 Path B first checkpoint. No open pull request at
  the verified start of this work.
- Public handoff, roadmap, and decision log now record those merged first
  checkpoints. Docs no longer say Track B runtime is undelivered.
- Evidence ceiling remains `DIAGNOSTIC_ONLY`. 14-trial remains REFUSED,
  reason `ACCEPTED_IDENTITIES_ZERO_NO_LINEAGE_CONFORMANT_PANEL`. Terminal
  refusal is disposition, not Stage 4 / PR 4 completion.
- D8, A2, identity reopen, result/performance access stay closed. Optional
  37-event completion and factor-zoo stay off the critical path.
- No private paths, tickers, prices, or performance values.

## 2026-09-06 - Extra GPT review after 2-strike fix

- Owner instruction: local GPT review-loop trigger is two completed reviews with
  remaining P1/P2, not three. After Grok+Gemini analysis and an in-scope fix,
  one additional local GPT latest review is allowed. Remaining P1/P2 go to Grok
  and Antigravity to judge whether to change code; if yes, Grok Extra High
  implements.
- Applies now to PR 200 extra GPT review on `bf14982`.

## 2026-09-06 - Retire GitHub Code Review; use local GPT latest

- Owner instruction: stop GitHub Code Review (`@codex review`, Auto, Exhaustive,
  credits-for-review). Required PR review is local Codex CLI GPT latest at
  medium, high, or xhigh. Default medium; CRITICAL/schema/runtime use high; do
  not default to xhigh. Read-only clean root, exact head.
- Two local GPT reviews with remaining P1/P2 still escalate to Grok+Gemini
  analysis then coordinator decision. CLI account rotation remains the quota
  path for this review login.

## 2026-09-06 - Cap GitHub Codex review at three finding rounds

- Owner instruction: after the same PR has more than three GitHub code reviews
  that still report P1/P2, stop `@codex review`. Dispatch fresh Grok latest and
  Gemini latest to analyze the whole PR and current state. Coordinator then
  decides: EXPERT, continue fixes, or ignore remaining reported P1/P2.
- Usage-limit bodies do not count. GitHub review quota is currently available
  again; do not treat it as a stop.
- Incident: PRs #198 and #199 ran unbounded review-and-fix loops.

## 2026-09-06 - Track B v7 Path B PR 200 extra MATERIAL remediations

- PR #200 head `bf149827e8ff5d85f4de18883212ac7dcc1b6ef4` still admitted
  noncanonical plan stream-member timestamps as sole-current, coerced
  Boolean `True` to integer `1` on relation ordinals and plan-tuple
  versions, and treated garbage `valid_until` as current for readiness,
  plan acceptance, and allocation/start authority.
- Runtime remediations only. Canonical UTC parse now covers every
  `_require_current` kind and stream member. Relation and plan-tuple
  integers use type-strict JSON equality. Producer helper members must
  match `act_<32 lowercase hex>`. Killing tests refuse the listed
  counterexamples with unchanged seal or allocated state and no EXECUTE
  capability on start refusals.
- No 14-trial, D8, identity reopen, GitHub review, or real data.

## 2026-09-06 - Rotate GitHub Codex Cloud on review usage-limit

- Owner correction: when one designated ChatGPT account is out of GitHub
  `@codex review` quota, switch immediately to the other designated account's
  Codex Cloud GitHub connector. Do not wait, and do not treat the limit as a
  stop. CLI login is a different bucket.
- Incident: PR #199 exact-head review returned a usage-limit body. Work stopped
  instead of rotating the hosted-review account.
- Continuation: rotate the exhausted hosted-review account, then one
  `@codex review` on the unchanged head. Addresses stay in private control.

## 2026-09-05 - Track B v7 Path B PR 200 P1-FIX3 remediations

- PR #200 head `81239b4c75cd968109d1cc5d74a026f06498ebd0` remaining P1s:
  plan `private_input_producer_actor_ids` still coerced missing/null to `[]`;
  plan validity timestamps compared lexically; plan omitted retained
  trial/seal/relation; allocation authority compared only plan id/hash;
  readiness omitted `ledger_id`.
- Runtime remediations only. Killing tests prove unchanged sealed or
  allocated state for omitted/null/malformed plan producers, offset and
  `not-a-timestamp` plan validity, isolated trial/seal/relation mismatches,
  complete allocation-authority plan-tuple mismatches, and
  missing/null/wrong readiness ledger_id with no EXECUTE capability.
- No 14-trial, D8, identity reopen, or real data.

## 2026-09-05 - Track B v7 Path B PR 200 P1-FIX2 remediations

- PR #200 head `24e0001ca25d168133d1bdb9a56345b68639701b` had remaining P1s:
  plan acceptance omitted plan tuple version/schema/canonicalization and
  relation; readiness coerced missing/null producer IDs to `[]`; EXECUTE
  consume compared timestamps lexically; plan currentness was not checked
  at allocation or start; plan/authorities did not bind ledger and start
  authority omitted readiness version.
- Runtime remediations only. Isolated mismatch tests roll back allocation.
  Producer missing/null/malformed/collision tests, canonical-UTC consume
  refusals, revoked/stale plan at allocation and after allocation, and
  ledger/readiness-tuple binding tests are included.
- No 14-trial, D8, identity reopen, or real data.

## 2026-09-05 - Track B v7 Path B PR 200 P1 remediations

- PR #200 head `ac25ca0001d643d991eed09729ed26719215ad98` had four P1s:
  plan acceptance did not bind plan/attempt/trial/seal/scope;
  ATTEMPT_STARTED skipped readiness role independence and missing roles;
  start-authority did not bind operation ATTEMPT_STARTED;
  EXECUTE consume ignored activation/expiry.
- Runtime remediations only. Killing tests cover wrong-subject acceptance
  with unchanged state, issuer/reviewer=executor and missing role fields,
  wrong/missing start operation with no event or capability, and consume
  before activation, at expiry, and after expiry leaving the capability
  unconsumed.
- No 14-trial, D8, identity reopen, or real data.

## 2026-09-05 - Track B v7 Path B first checkpoint

- Implemented the accepted Track B v7 Path B runtime in this worktree on
  base `e4f2545fc17cf15a6541d690d7d61ae6e302b356`, branch
  `codex/track-b-runtime-path-b`. Extends the existing stdlib sqlite3 Path A
  runtime. Caller-supplied database path outside the canonical repository.
  Synthetic catalogs only. No extra DB package.
- Path B happy path: Path A inventory/seal prerequisites, then first
  ATTEMPT_ALLOCATED and valid ATTEMPT_STARTED. EXECUTE capability is minted
  with start and consumed by the readiness executor. Retry relation and
  terminal attempt events are refused. Path B does not append
  ACCESS_COMPLETED or EXPOSURE_DECISION. Evidence ceiling remains
  DIAGNOSTIC_ONLY.
- Deterministic tests cover the Path B happy path and frozen Path B
  refusals, including unselected `WIRE_TYPE_NOT_SELECTED`, retry,
  ATTEMPT_ALLOCATED seal/trial/family/private-producer refusals, inherited
  tuple and operational-value mismatches, start/plan/allocation-authority
  currentness, executor mismatch, and EXECUTE consumer mismatch.
- No 14-trial run, D8, identity reopen, real/private market data, brokerage,
  or vendor API.

## 2026-09-05 - Do not stop after naming the next step

- Owner correction: once the next authorized step is determined, execute it.
  Answering a clarifying question does not pause that loop.
- Incident: after exact-head Codex had no new P1 and P2 was identified as
  non-blocking, work stopped at a status report instead of merging PR #198
  and starting the accepted Path A runtime PR.
- Continuation: merge #198 on that evidence, then dispatch GENERAL_EXEC for
  the runtime PR. Same-turn continue rule remains in `AGENTS.md`.

## 2026-09-05 - Track B v7 Path A exact-head P1-FIX2 remediations

- PR #199 head `86a7ca5331b6b2d174cbfe72f9c295ba3ec54cde` still had live
  catalog/authority P1s plus new identity, code, approval, resolver-tuple,
  seal-authority, and ACCESS capability-bound findings. Runtime remediations:
  catalog `get` recomputes body digest; trial definition binds experiment
  and complete `code_identity`; publication approval binds sample/projection;
  allocation authority binds operation/campaign/trial/definition; seal
  revalidates allocation authority; resolvers compare schema/owner/
  canonicalization; ACCESS capabilities carry activation/expiry.
- Killing tests cover each listed P1. No 14-trial, D8, identity reopen, or
  real data.

## 2026-09-05 - Track B v7 Path A exact-head P1 remediations

- PR #199 head `d6e1f58dea03d5edcef8203d8e1de41a5f27137e` had eight P1s and
  one P2 from exact-head Codex review. Runtime remediations only: catalog
  `get` refuses body/digest mismatch; each append snapshots the synthetic
  catalog under the writer lock through commit; SAMPLE_REGISTERED requires
  current content-bound projection; ACCESS intent authority binds operation,
  sample, and campaign; ACCESS_STARTED start-authority accessor must equal
  the capability accessor; trial allocation resolves the public projection
  tuple; trial definition binds requested `trial_family_id`; sample resolver
  compares the eight-field authority key and does not overwrite catalog
  metadata. Exact replay now returns `event_sha256`.
- Killing tests cover each P1. No 14-trial, D8, identity, real data, or
  Path B expansion.

## 2026-09-05 - Track B v7 Path A first checkpoint

- Implemented the accepted Track B v7 Path A runtime in this worktree on
  base `6a95d250b04907a4fa4296a480e08c96d4b7c183`, branch
  `codex/track-b-runtime-path-a`. Stdlib sqlite3 only. Caller-supplied
  database path outside the canonical repository. Synthetic catalogs only.
- Registry `0.10.0` promotes ACCESS_INTENT, ACCESS_STARTED, and
  ACCESS_COMPLETED payload schemas using the existing closed DSL. Releases
  `0.1.0` through `0.9.0` remain byte-immutable. Default R0 entry point is
  unchanged.
- Path A happy path: LEDGER_EPOCH_CREATED through local SAMPLE_REGISTERED,
  TRIAL_ALLOCATED, CAMPAIGN_INVENTORY_SEALED, ACCESS_INTENT, then
  ACCESS_STARTED. ACCESS_STARTED consumes the ACCESS capability in the
  same transaction. Path A stops before ACCESS_COMPLETED and does not
  append EXPOSURE_DECISION. Evidence ceiling remains DIAGNOSTIC_ONLY.
- Deterministic tests cover the Path A happy path and frozen Path A
  refusals, including unselected `WIRE_TYPE_NOT_SELECTED`, ingress commit
  fields, empty affected trials and evidence refs, ACCESS role collisions,
  seal role/parent-staleness refusals, and injected ACCESS consume rollback.
- No 14-trial run, D8, identity reopen, real/private market data, brokerage,
  or vendor API.

## 2026-09-05 - Track B v7 design P2-FIX5 exact-head remediations

- PR #198 head `c332ef02945efaa52e5b10f8c79c21da45e7353c` had two remaining
  P2s. `T-B-ACCESS-ROLE-COLLISION` isolates each prohibited equality among
  the five ACCESS_INTENT principals. `T-B-START-READY-FAM-SET` adds missing
  and extra family variants mapped to
  `ATTEMPT_STARTED_INHERITED_TUPLE_MISMATCH`.
- Unchanged: `evidence_ref_ids` `1..4096`, `T-B-SEAL-REVIEWER-TRIAL-ISSUER`,
  and the `operation_request_sha256` ingress variant. No SQLite runtime or
  14-trial run.

## 2026-09-05 - Track B v7 design P2-FIX4 exact-head remediation

- PR #198 head `b3bc1df8b05495ad29c441e58ce068b4fd45fee0` had one remaining
  P2: `T-B-INGRESS-COMMIT-FIELDS` now includes independent variant
  `operation_request_sha256`, refusing
  `OPERATION_REQUEST_COMMIT_FIELD_FORBIDDEN`.
- Evidence_ref_ids remains `1..4096`. `T-B-SEAL-REVIEWER-TRIAL-ISSUER`
  is unchanged. The 14-wire budget is unchanged. No SQLite runtime or
  14-trial run.

## 2026-09-05 - Track B v7 design P1-FIX3 exact-head remediations

- PR #198 head `e1c2953ac951b64f8fa4580e653ea42530695398` had one P1 and
  two P2s from exact-head Codex review. Design-only remediations:
  `evidence_ref_ids` is `1..4096` on ACCESS_INTENT, ACCESS_STARTED and
  ACCESS_COMPLETED, with empty-array refusals
  `{EVENT}_EVIDENCE_REF_SET_EMPTY`. External-reference readiness origin is
  `STAGE3_SAMPLE_REFERENCE_BOUND`. Isolated seal case
  `T-B-SEAL-REVIEWER-TRIAL-ISSUER` requires
  `CAMPAIGN_INVENTORY_SEALED_ROLE_COLLISION` when the inventory reviewer
  equals an included trial-definition issuer.
- The 14-wire budget is unchanged. No SQLite runtime, 14-trial run, D8,
  identity, or result access.

## 2026-09-05 - Track B v7 design P1-FIX2 exact-head remediations

- PR #198 head `ca4153880e31d79b2c6141f95c6c8fd7dbb007fe` had two P1s and
  two P2s from exact-head Codex review. Design-only remediations:
  ACCESS_INTENT and ACCESS_STARTED now bind typed `evidence_ref_ids`;
  ACCESS_COMPLETED, when later enabled, requires
  `ACCESS_STARTED.recorded_at <= started_at <= ended_at` and has killing
  test `T-B-ACCESS-COMPLETED-BEFORE-START`. Path A still stops after
  ACCESS_STARTED. Readiness retained-source set lists campaign binding and
  attempt allocation, with an external-reference specimen. Readiness entry
  IDs are owner-native `trial_family_id`/`sample_id`/`trial_id`.
- The 14-wire budget is unchanged. No SQLite runtime, 14-trial run, D8,
  identity, or result access.

## 2026-09-05 - Track B v7 design P1 exact-head remediations

- PR #198 head `1cc68fbec1241e70161b24b371648670b523f672` had two P1s and
  two P2s from exact-head Codex review. Design-only remediations: Path A
  first checkpoint now stops after ACCESS_STARTED and does not claim
  terminal ACCESS_COMPLETED, because EXPOSURE_DECISION is not selected;
  the 14-wire budget is unchanged. ACCESS_INTENT requires a nonempty
  sealed affected-trial set and refuses empty set as
  `ACCESS_INTENT_AFFECTED_TRIAL_SET_EMPTY`. The three previously empty
  finding-coverage lists now carry the complete 68-test union. Public
  design Markdown/JSON hashes are committed in
  `docs/experiment_trial_ledger_track_b_v7_design.artifacts.sha256`.
- No SQLite runtime, 14-trial run, D8, identity, or result access.

## 2026-09-05 - Rotate ChatGPT CLI accounts before Grok

- Owner correction: after one ChatGPT/Codex CLI account is exhausted, switch to
  the other designated CLI account. Do not skip that rotation and dispatch Grok
  to save a probe.
- Incident: DESIGN quota used Grok because Astra on the first CLI account had
  hit a limit, without attempting the remaining designated ChatGPT CLI login.
- Continuation: rotate all designated CLI accounts before Fable/Grok. Addresses
  stay in private control. This live Grok writer on the design worktree is not
  killed mid-run; the next DESIGN dispatch follows the rotation rule.

## 2026-09-05 - Alternate ChatGPT login on CLI quota exhaustion

- Owner instruction: when ChatGPT/Codex CLI quota is insufficient, log in with
  the designated alternate ChatGPT account. The address is private-control only.
- Observed CLI login is ChatGPT auth_mode, not the GitHub review connector.
- PR #198 hosted code-review limit remains a separate bucket until the owner
  resets that quota or accepts merge without Codex review.

## 2026-09-05 - Keep session alive for exact-head Codex review

- Owner correction: if the next wait is Codex review, do not end the process.
  Re-check until the exact-head body exists. Stopping loses the ability to read
  P1/P2 or a clean pass.
- Incident: after requesting `@codex review` on PR #197, the coordinator was
  about to stop at the external gate instead of remaining live to read the
  result.
- Continuation invariant is in `AGENTS.md`. Polling and review-comments API
  rules are in `docs/codex_long_running_controller.md`.

## 2026-09-05 - Continue authorized next steps; Antigravity session all-allow

- Owner correction: if the next step is already determined, execute it; stop only
  for owner decisions or when capable models cannot determine the next legal
  step. Antigravity child sessions are to allow all operations.
- Incident: after owner accepted Astra R1-R5, work paused on Antigravity
  per-command prompts and a status report instead of restarting those sessions
  under an all-allow flag and continuing v7 QA/review.
- Continuation: session-only `--dangerously-skip-permissions` for authorized
  Antigravity tabs; do not persist to global settings.json. Same-turn continue
  rule is in `AGENTS.md` and this controller.

## 2026-09-05 - Pre-round Herdr tab cleanup

- Owner correction: after a round finishes, inspect live Herdr tabs and close
  completed inactive execution tabs that will not be resumed. Do not stop at
  the apology.
- Incident: Track B plan/review tabs `efr-grk-tb1`, `efr-grk-tbg5`, and
  `efr-sol-tbg5`, plus later `efr-ast-gap` and `efr-ast-plan`, remained open
  after their outputs were on disk. The next round started without the
  required cleanup. This skipped the existing private cleanup instruction and
  V7 close-after-release rule.
- Closed verified-complete tabs `w3:t73`, `w3:t7C`, `w3:t7D`, `w3:t7E`,
  `w3:t7F`, and quota-dead `w3:t7K`. Kept coordinator, working v6 review
  seats, and tabs whose required outputs were still missing.
- Continuation invariant is in `AGENTS.md`. The pre-round inspection steps
  are in `docs/codex_long_running_controller.md`.

## 2026-09-04 - Live hosted-review check before merge

- Owner correction: do not claim Codex (or any provider) is quota-limited
  without a live probe in the same turn, and do not stop at the apology.
- Incident: PR #194 had an explicit Codex usage-limit reply on 2026-09-02.
  PR #195 was merged at 2026-09-04T03:23:16Z by treating that older message
  as current. Codex posted a clean exact-head review on `ca3fce465c` at
  2026-09-04T03:23:59Z. No new P1s. The merge process was wrong; the review
  was not missing for lack of quota.
- Continuation invariant is in `AGENTS.md`. Same-turn live probe, merge wait,
  and fallback rules are in `docs/codex_long_running_controller.md`.

## 2026-09-04 - Public-safe 14-trial identity fail-closed stop

- Updated `docs/current_handoff.md` and `docs/current_roadmap.md` so a
  GitHub clone sees the 14-trial run REFUSED, named reason
  `ACCEPTED_IDENTITIES_ZERO_NO_LINEAGE_CONFORMANT_PANEL`, and evidence
  ceiling `DIAGNOSTIC_ONLY`.
- Refreshed `docs/track_a_pr2_public_status.md` and
  `docs/track_a_pr2_public_status_v1.json` with owner-stop SHA
  `163b8f31d3568e460c074592c00376cf86d4f09371a6bb6a40f8d6cdd4548f5a`,
  freeze-record SHA
  `c160a3b21f359dc96eda7f1f018e3315bae79f505078ca5199ed87a8204f0ccd`,
  and protected main after PR #194
  `24bc794d0a6cbd6502a8db088008fa74acbe8752`.
- Recorded that D8, A2, and identity reopen stay closed, no performance
  values are published, and the 14-trial run did not execute.
- No runner, validator, private data, or result-bearing behavior changed.

## 2026-09-02 - Shrink campaign runner synthetic 14-trial panels

- Execution P1 campaign runner tests now use shorter synthetic calendars
  and merge shared 14-trial panel runs for scheduled costs, unscheduled
  listing dates, and Rank IC eligibility.
- `test_rank_ic_omits_ineligible_listings` compares mixed-eligible Rank IC
  cross-sections to the eligible-only panel so ineligible names are omitted
  from IC pairs rather than asserted present in `forward_returns`.
- Timing, leakage, cost, and ledger assertions remain. Evidence ceiling
  remains `DIAGNOSTIC_ONLY`. No private control-tree write, B-8 bind, or
  real 14-trial run.

## 2026-08-30 - Track A PR 4 Rank IC, schedule, and coverage P1s

- Rank IC cross-sections use eligible listings only; ineligible names are
  omitted rather than appended as missing pairs. Months below the 100-name
  floor remain invalid.
- Unscheduled listing dates are skipped in Rank IC, episode, freeze,
  continuous resets, and held-return representatives. A schema-valid
  non-month-end date cannot overwrite scheduled lineage metadata or enter
  trial calculations.
- Coverage gates and required Rank IC and episode outputs use primary
  evaluation dates. Continuous resets use primary-era scheduled rows with
  `continuous_included`, including December signals whose labels end in
  January. Fold-purged December months are retained as invalid Rank IC
  records and counted in `invalid_and_missing_summary.json`, including when
  the December listings key is omitted. A scheduled primary-era
  cutoff-boundary month with an incomplete label is retained as
  `EVALUATION_FOLD_LABEL_PURGED` when its listings key is omitted.
  Continuous resets still use that
  scheduled January execution. An empty 2018+
  calendar returns no required Rank IC/episode rows rather than scoring
  warm-up as primary. Pre-2018 missing
  labels are warm-up only and do not fail coverage.
- Evidence ceiling remains `DIAGNOSTIC_ONLY`. No private control-tree
  write, B-8 bind, or real 14-trial run.

## 2026-08-30 - Track A PR 4 cutoff and 2018 fold P1s

- Accepted cutoff is the last session date, not the latest monthly signal.
- Primary evaluation folds start in 2018; earlier complete labels are warm-up
  only and do not enter required years. Evidence ceiling remains
  `DIAGNOSTIC_ONLY`.

## 2026-08-30 - Track A PR 4 execution P1 follow-up

- The durable attempt is reserved before result-bearing trial execution.
- Equal-weight benchmark holdings are stored per factor. Continuous
  resets use only `continuous_included` signals and charge cash-to-target
  deployment at the first execution.
- Held returns require exact start and end anchors. Invalid 25 bps
  strategy paths fail hard validity. Bootstrap segments split on fold and
  missing-month gaps. Robustness required years come from the schedule.
- Decile children carry executed means, spread, and monotonicity.
  Evidence ceiling remains `DIAGNOSTIC_ONLY`.

## 2026-08-30 - Track A PR 4 execution P1 remediation

- Diagnostic classifier inputs are assembled from executed monthly Rank
  ICs, coverage, bootstrap/Holm when complete-case months exist, and
  strategy-vs-baseline paths. Constant fail-closed payload flags are
  gone.
- Required bundle children carry executed JSON artifacts with explicit
  schemas rather than two-field placeholders.
- Forward returns and episode labels use execution close `e=t+1` through
  `e+21`. Continuous paths reset at every scheduled execution.
- Rank IC is one cross-section per signal month. Evidence ceiling remains
  `DIAGNOSTIC_ONLY`. No private control-tree write, B-8 bind, or real
  14-trial run.

## 2026-08-30 - Track A PR 4 execute from an input-bearing panel

- `run_campaign` admits only an input-bearing prepared campaign:
  `prices`, `anchors`, and `listings`. Result-bearing keys such as
  `trial_outputs`, `diagnostic_payload`, returns, factor, portfolio,
  cumulative, and `bundle_children` refuse
  `PREPARED_CAMPAIGN_SCHEMA_INVALID`.
- Authorized work executes all 14 inventory trials once through existing
  PR 3 eligibility, factor, return, baseline, path, and diagnostic
  entry points, then reconciles those executed outputs and assembles the
  bundle. Status is `EXECUTED_DIAGNOSTIC_ONLY` with `trials_executed`.
- `RESULT_ACCESS` and `PERFORMANCE_ACCESS` remain unexecutable. Evidence
  ceiling remains `DIAGNOSTIC_ONLY`. No D8, A2, identity reopen,
  performance-informed selection, private control-tree write, B-8 bind,
  or real 14-trial campaign run.

## 2026-08-30 - Track A PR 4 durable ledger, bundle preflight, digest recheck

- Attempt consumption lives under the user data directory, not
  `tempfile.gettempdir()`. A missing identity file refuses
  `CAMPAIGN_ATTEMPT_STATE_ABSENT`; deleting a tmp ledger or planting a
  fresh tmp file cannot replay.
- Bundle completeness is checked before consume. Missing required
  children refuse `BUNDLE_CHILD_MISSING`. Invalid assembly is a named
  refusal, not `RECONCILED_DIAGNOSTIC_ONLY`.
- Protocol and inventory bytes consumed after `authorize()` are
  rehashed against the bound digests. A file swap refuses
  `PROTOCOL_FREEZE_BYTES_MISMATCH` or `TRIAL_INVENTORY_BYTES_MISMATCH`
  without spending the attempt.
- Evidence ceiling remains `DIAGNOSTIC_ONLY`. No D8, A2, or 14-trial
  run.

## 2026-08-29 - Track A PR 4 owner binding, cross-process cap, reserved children

- The detached owner digest is authenticated against
  `owner_authorization_file_sha256` on the independently accepted
  acceptance record. Matching RunConfig, grant-block, and binding
  values is not enough; a joint grant-and-binding mutation is refused
  `GRANT_OWNER_AUTHORIZATION_DIGEST_MISMATCH`.
- Attempt consumption uses one durable store uniquely keyed by
  campaign identity. Caller-selected `attempt_state_file` locators and
  process-local sets are not the cap. A second process with a fresh
  caller ledger is refused `CAMPAIGN_ATTEMPT_ALREADY_CONSUMED`.
- Prepared `bundle_children` that collide with runner-owned names
  refuse `PREPARED_CAMPAIGN_CHILD_COLLISION` before the attempt is
  consumed. Runner-owned children are written after prepared children.
- Evidence ceiling remains `DIAGNOSTIC_ONLY`. No D8, A2, or 14-trial
  run.

## 2026-08-29 - Track A PR 4 attempt identity and ledger count

- Attempt consumption is keyed by `campaign_identity` of the trusted
  detached bound fields, not the caller-supplied grant FILE_BYTES.
  A metadata-mutated grant with a fresh ledger still refuses
  `CAMPAIGN_ATTEMPT_ALREADY_CONSUMED`.
- Negative or inconsistent ledger `execution_count` refuses
  `CAMPAIGN_ATTEMPT_STATE_INVALID` before mutation.
- Evidence ceiling remains `DIAGNOSTIC_ONLY`. No D8, A2, or 14-trial
  run.

## 2026-08-29 - Track A PR 4 exact-head P1 replay/ledger remediation

- The attempt ledger is keyed by the bound grant digest. A second
  fresh locator for the same grant refuses
  `CAMPAIGN_ATTEMPT_ALREADY_CONSUMED`. A ledger whose grant digest does
  not match refuses `CAMPAIGN_ATTEMPT_LEDGER_MISMATCH`.
- Nested prepared payloads are reconciled before the attempt is
  consumed, so a nested wrong-type document refuses
  `PREPARED_CAMPAIGN_SCHEMA_INVALID` without spending the one-run
  limit.
- Bundle `attempt_count` comes from the consumed ledger, not the
  prepared payload.
- Evidence ceiling remains `DIAGNOSTIC_ONLY`. No D8, A2, or 14-trial
  run.

## 2026-08-29 - Track A PR 4 exact-head P1 remediation

- Bound `owner_authorization_file_sha256` through RunConfig, the
  detached binding, and the grant block. A forged grant digest now
  refuses `GRANT_OWNER_AUTHORIZATION_DIGEST_MISMATCH`.
- `run_campaign` consumes a durable attempt-state file under an
  exclusive lock so a second authorized invocation refuses
  `CAMPAIGN_ATTEMPT_ALREADY_CONSUMED`.
- Prepared-payload work is labeled `RECONCILED_DIAGNOSTIC_ONLY` with
  `trials_reconciled`. It does not claim trial execution.
- Malformed prepared documents refuse `PREPARED_CAMPAIGN_UNPARSEABLE`
  or `PREPARED_CAMPAIGN_SCHEMA_INVALID`.
- Evidence ceiling remains `DIAGNOSTIC_ONLY`. No D8, A2, or 14-trial
  run.

## 2026-08-29 - Track A PR 4 diagnostic execution path

- Split grant eligibility so `FOURTEEN_TRIAL_RUN` may appear in
  `now_eligible` when the run-authorization block is valid.
- `RESULT_ACCESS` and `PERFORMANCE_ACCESS` in `now_eligible` still
  refuse `GRANT_NOW_ELIGIBLE_AUTHORIZES_FORBIDDEN_STAGE`.
- Explicit forbiddance of both access stages is required in
  `does_not_authorize`; it is not a disqualifier.
- Revised `result_bearing_refusal_reason` branch order. Deleted the
  unconditional `RESULT_BEARING_RUN_NOT_AUTHORIZED` terminal refusal.
- Superseded by later same-day entries: authorized prepared-payload
  work returns `RECONCILED_DIAGNOSTIC_ONLY`, not
  `EXECUTED_DIAGNOSTIC_ONLY`, and `run_campaign` writes the bound
  attempt-state ledger.
- Synthetic tests cover the exact grant-v2 lists, the Lock 2 truth
  table, grant v1 schema invalidity, run-block value refusals, sentinel
  and prepared-byte mismatch, and binding v2 exact-key checks.
- Evidence ceiling remains `DIAGNOSTIC_ONLY`. No D8, A2, identity
  reopen, performance-informed selection, or 14-trial run.

## 2026-08-25 - Public-safe Stage 4 G-2 status

- Updated `docs/current_handoff.md` and `docs/current_roadmap.md` so a
  GitHub clone sees Stage 4 G-2 accepted by hash, the 14-trial run not
  executed, and evidence ceiling `DIAGNOSTIC_ONLY`.
- Refreshed `docs/track_a_pr2_public_status.md` and
  `docs/track_a_pr2_public_status_v1.json` with G-2 acceptance-file,
  frozen-plan markdown, and EXEC-2 fileset hashes on protected main
  `11a9cb8849b5239faa1081eda046d2254a12febc`.
- Recorded that Stage 4 is not fully complete beyond G-2, formal
  interpretation remains not granted, and private control-tree bodies
  stay off GitHub.
- No runner, validator, private data, or result-bearing behavior changed.

## 2026-08-24 - Public docs sync for post-PR3 resume surface

- Updated `docs/current_handoff.md` and `docs/current_roadmap.md` so protected
  `main` no longer points readers at already-closed PR2 owner gates.
- Refreshed `docs/track_a_pr2_public_status.md` and
  `docs/track_a_pr2_public_status_v1.json` with campaign `DIAGNOSTIC_READY`
  acceptance hashes, materiality exact-SHA approval, PR #187 merge identity,
  and next stage `DETACHED_PRE_RUN_BINDING`.
- Recorded that formal interpretation remains not granted, evidence ceiling
  remains `DIAGNOSTIC_ONLY`, the 14-trial run has not executed, and private
  control-tree bodies are not on GitHub.
- No runner, validator, private data, or result-bearing behavior changed.

## 2026-08-23 - Track A PR 3 FIX-12 ledger cross-product equivalence

- Implemented exact-head Codex item from card `EFR-GRK-PR3-FIX-12` on
  `codex/track-a-pr3-fix4` at start HEAD
  `be8ce63da6d96e0f364f805b0e154a4700034f18`. F-1 and F-2 stayed out of
  scope under the recorded `REFUTE_AND_DEFER` disposition.
- `first_full_rest_smoke` still collapses later representatives to one
  smoke case, but only after every representative is proven to delegate
  to the same non-null constraint kind. Mixed kinds, unknown kinds, and
  empty axes fail closed before any collapsed pairs are returned.
- Ledger registry tests now prove field groups against the packaged
  schema path before collapsing Boolean, null, length, and case cases.
  Missing-field fixture groups prove shared requiredness. Fail-closed
  `INVALID_EVENT` behavior is unchanged.
- Existing campaign modules, including `inference.py` at `be2e743c…50a130`,
  were not edited. No private panel, performance value, or 14-trial run
  was accessed.
- Focused ledger tests passed 1267. Full suite after repo-map refresh:
  2412 passed, 2 existing platform-conditional skipped.

## 2026-08-23 - Track A PR 3 FIX-11 interior included decisions

- Implemented exact-head Codex item from card `EFR-GRK-PR3-FIX-11` on
  `codex/track-a-pr3-fix4` at start HEAD
  `4d19e20db9817300e7a37cf6765187016a68d6eb`. F-1 and F-2 stayed out of
  scope under the recorded `REFUTE_AND_DEFER` disposition.
- `factor_matched_cost_free_comparison` now requires the frozen signal
  set to contain every continuously included schedule row between its
  endpoints. Supplying January and March while February is continuously
  included is refused, even when the daily path is the exact
  execution-bounded span.
- Already-closed excluded-row, signal-close, complete-span,
  prefix/suffix, execution-close reset, sparse/duplicate/reversed
  calendar, mixed-factor, grant-planning, environment, Rank IC,
  frozen-child digest, Boolean real-vector, session-identity,
  complete-root, and per-trial status gates were left in place.
- Existing campaign modules, including `inference.py` at `be2e743c…50a130`,
  were not edited except `benchmarks.py`. No private panel, performance
  value, or 14-trial run was accessed.
- Focused campaign tests passed 164. Full suite after repo-map refresh:
  2404 passed, 2 existing platform-conditional skipped.

## 2026-08-23 - Track A PR 3 FIX-10 equal-length bypass and excluded rows

- Implemented exact-head Codex items from card `EFR-GRK-PR3-FIX-10` on
  `codex/track-a-pr3-fix4` at start HEAD
  `993e66d50bad2b177c0223aff70c3d52c72f28e1`. F-1 and F-2 stayed out of
  scope under the recorded `REFUTE_AND_DEFER` disposition.
- `factor_matched_cost_free_comparison` no longer treats an equal-length
  path as a calendar exemption. A one-point strategy dated at signal
  close must match the exact execution-bounded span and therefore is
  refused. Every nonempty frozen set is checked through
  `_validated_signal_row` and `_execution_bounded_span`.
- A frozen decision on a `continuous_included=False` schedule row is
  refused. The bounded endpoint may not exceed `accepted_cutoff`. The
  committed `session_month_cutoff.json` June-excluded July 1 through
  August 1 path cannot produce a valid comparison.
- Already-closed complete-span, prefix/suffix, execution-close reset,
  sparse/duplicate/reversed calendar, mixed-factor, grant-planning,
  environment, Rank IC, frozen-child digest, Boolean real-vector,
  session-identity, complete-root, and per-trial status gates were left
  in place.
- Existing campaign modules, including `inference.py` at `be2e743c…50a130`,
  were not edited except `benchmarks.py`. No private panel, performance
  value, or 14-trial run was accessed.
- Focused campaign tests passed 163. Full suite after repo-map refresh:
  2403 passed, 2 existing platform-conditional skipped.

## 2026-08-23 - Track A PR 3 FIX-9 complete execution-bounded span

- Implemented exact-head Codex item from card `EFR-GRK-PR3-FIX-9` on
  `codex/track-a-pr3-fix4` at start HEAD
  `40469ce08b1737d20a1bd518ab250b44e75f55a6`. F-1 and F-2 stayed out of
  scope under the recorded `REFUTE_AND_DEFER` disposition.
- `factor_matched_cost_free_comparison` now requires an accepted
  `CampaignSchedule` rather than a caller-controlled session list. A
  daily path must equal the exact span from the first included execution
  through the execution following the last target. The committed
  `benchmark_membership_boundary.json` start on `2024-02-28` after a
  `2024-01-31` frozen decision is refused, as are prefix and suffix
  truncations of that span.
- Already-closed execution-close reset, sparse/duplicate/reversed
  calendar, mixed-factor, grant-planning, environment, Rank IC, frozen-
  child digest, Boolean real-vector, session-identity, complete-root, and
  per-trial status gates were left in place.
- Existing campaign modules, including `inference.py` at `be2e743c…50a130`,
  were not edited except `benchmarks.py`. No private panel, performance
  value, or 14-trial run was accessed.
- Focused campaign tests passed 161. Full suite after repo-map refresh:
  2401 passed, 2 existing platform-conditional skipped.

## 2026-08-23 - Track A PR 3 FIX-8 execution-close reset and calendar bind

- Implemented exact-head Codex items from card `EFR-GRK-PR3-FIX-8` on
  `codex/track-a-pr3-fix4` at start HEAD
  `bbcb5e1fe63df2b93ef69f6259f2d34cc7f357a7`. F-1 and F-2 stayed out of
  scope under the recorded `REFUTE_AND_DEFER` disposition.
- Daily factor-matched comparison now attaches a changed membership target
  to the execution-close interval. Old holdings earn the incoming return;
  the new equal-weight target resets after that close.
- Daily mapping now requires the strategy sessions to be an exact ordered
  contiguous slice of the supplied campaign schedule. The committed
  `2024-02-07` to `2024-03-01` jump, plus duplicate and reversed dates,
  are refused. Every frozen decision must keep the first factor identity.
- Already-closed calendar, grant-planning, environment, Rank IC, frozen-
  child digest, Boolean real-vector, session-identity, complete-root, and
  per-trial status gates were left in place.
- Existing campaign modules, including `inference.py` at `be2e743c…50a130`,
  were not edited except `benchmarks.py`. No private panel, performance
  value, or 14-trial run was accessed.
- Focused campaign tests passed 158. Full suite after repo-map refresh:
  2398 passed, 2 existing platform-conditional skipped.

## 2026-08-23 - Track A PR 3 FIX-7 daily benchmark map and per-trial status

- Implemented exact-head Codex items from card `EFR-GRK-PR3-FIX-7` on
  `codex/track-a-pr3-fix4` at start HEAD
  `e3165f4868e0622e1825b8da5d099ae81807a414`. F-1 and F-2 stayed out of
  scope under the recorded `REFUTE_AND_DEFER` disposition.
- `factor_matched_cost_free_comparison` now keeps the FIX-6 one-session
  identity check when strategy intervals match frozen decisions, and maps
  a longer daily execution path onto the latest prior monthly
  `FrozenDecisionTime`. The equal-weight benchmark target resets only
  when the daily calendar enters the next frozen factor-month.
- `assemble_evidence_bundle` now parses the bound `trial_inventory.json`
  child and requires one structured `{trial_id, status}` record for every
  reconciled inventory trial. Empty, short, duplicate, and unknown-trial
  `per_trial_status` lists are `BUNDLE_PER_TRIAL_STATUS_INVALID`.
- Already-closed calendar, grant-planning, environment, Rank IC, frozen-
  child digest, Boolean real-vector, session-identity, and complete-root
  binding gates were left in place.
- Existing campaign modules, including `inference.py` at `be2e743c…50a130`,
  were not edited except the named owners above. No private panel,
  performance value, or 14-trial run was accessed.
- Focused campaign tests passed 155. Full suite after repo-map refresh:
  2395 passed, 2 existing platform-conditional skipped.

## 2026-08-23 - Track A PR 3 FIX-6 frozen identity, bindings, and finite values

- Implemented remaining exact-head Codex items from card
  `EFR-GRK-PR3-FIX-6` on `codex/track-a-pr3-fix4` at start HEAD
  `1b9f603367e0d8d311957fbf775c19777fbd8233`. F-1 and F-2 stayed out of
  scope under the recorded `REFUTE_AND_DEFER` disposition.
- `FrozenDecisionTime` now carries `factor_id` and `signal_date`.
  `random_rank_target` hashes only those frozen fields and raises when a
  caller override disagrees. Factor-matched benchmark comparison now
  requires `DatedHeldReturns` and verifies one session identity across
  each frozen decision, held-return interval, and strategy point.
- `assemble_evidence_bundle` now invalidates a missing, null, or
  malformed detached-root binding instead of succeeding with `None`
  fields. Lineage `adjusted_close` and referenced prices that are
  Boolean or text invalidate eligibility and the simple-return gate.
  `compute_registered_factor` rejects a non-finite computed value even
  when the anchors were finite and positive.
- Already-closed calendar, grant-planning, environment, Rank IC,
  frozen-child digest, and Boolean real-vector gates were re-checked and
  left in place. The return-gate Boolean/text price hole was hardened
  because it was the same coercion Codex already exercised.
- Existing campaign modules, including `inference.py` at `be2e743c…50a130`,
  were not edited except the named owners above. No private panel,
  performance value, or 14-trial run was accessed.
- Focused campaign tests passed 153. Full suite after repo-map refresh:
  2393 passed, 2 existing platform-conditional skipped.

## 2026-08-23 - Track A PR 3 FIX-5 environment bind and planning eligibility

- Implemented exact-head Codex items from card `EFR-GRK-PR3-FIX-5` on
  `codex/track-a-pr3-fix4` at start HEAD
  `935140e3976b558e7c6be1d767d544bc56c27bc5`. F-1 and F-2 stayed out of
  scope. Rank IC, frozen bundle digests, Boolean real-vector rejection,
  calendar id/version binding, and return scalar/lineage price binding
  were not reopened.
- `authorize` now compares `RunConfig.environment_id` and
  `environment_lock_sha256` with `record["calendar"]` before
  `AUTHORIZED`. The detached binding already carries those fields and
  still refuses a field mismatch. Changing both config and binding while
  leaving the accepted record unchanged now refuses.
- `authorize` now requires `TRACK_A_PR3_PLANNING` in `grant.now_eligible`.
  Empty or unrelated eligibility returns
  `GRANT_DOES_NOT_AUTHORIZE_TRACK_A_PR3_PLANNING`. `run_campaign` still
  refuses a result-bearing bundle under the planning-only grant.
- Existing campaign modules, including `inference.py` at `be2e743c…50a130`,
  were not edited. No private panel, performance value, or 14-trial run was
  accessed.
- Focused campaign tests passed 148. Full suite after repo-map refresh:
  2388 passed, 2 existing platform-conditional skipped.

## 2026-08-23 - Track A PR 3 FIX-4 Rank IC, bundle digest fields, Boolean vectors

- Implemented owner-authorized closed set F-3, F-4, and F-5 from card
  `EFR-GRK-PR3-FIX-4` on `codex/track-a-pr3-fix4` at start HEAD
  `242c75e88d3d4ee92889c8cd7b099d5bd477bb25`. Escalation analysis
  `5729fb16…16674782` and plan bytes `237194a9…bc90d` remained the
  immutable inputs. F-1 and F-2 stayed out of scope.
- `spearman_rank_ic` now returns an invalid `RankICResult` with
  `FORWARD_RETURN_MISSING` or `FORWARD_RETURN_INVALID` when any pair
  member is missing, Boolean, or non-finite. It no longer drops those
  pairs before the distinct-value floors.
- `assemble_evidence_bundle` now treats a missing or non-64-hex
  `protocol_file_sha256` or `trial_inventory_file_sha256` field as
  `BUNDLE_CHILD_DIGEST_MISMATCH` instead of skipping the check.
- `assemble_diagnostic_inputs` rejects Boolean or non-finite members of
  `mean_rank_ics`, both active-return vectors, and
  `common_case_positive_year_fractions` before `float()` conversion.
- Existing campaign modules, including `inference.py` at `be2e743c…50a130`,
  were not edited. No private panel, performance value, or 14-trial run was
  accessed.
- Focused campaign tests passed 146. Full suite after repo-map refresh:
  3268 passed, 2 existing platform-conditional skipped.

## 2026-08-23 - Track A PR 3 FIX-3 eligibility prices and bundle child digests

- Implemented frozen binding plan v3 card `EFR-GRK-PR3-FIX-3` on
  `codex/track-a-pr3-exec1` at start HEAD
  `9705aace515e092ede229ad3f5b25096fd066f50`. Plan bytes
  `237194a9…bc90d` remained the immutable input.
- After a valid lineage check, `evaluate_decision_time_listings` now requires
  each referenced factor price to match the corresponding lineage
  `adjusted_close`. Unbound or count-mismatched prices invalidate the listing
  with `ANCHOR_PRICE_MISMATCH` instead of computing a rank from independent
  scalars.
- `assemble_evidence_bundle` now compares protocol YAML and trial-inventory
  child sha256 values with carried `protocol_file_sha256` and
  `trial_inventory_file_sha256` fields. Substituted child bytes keep the
  bundle invalid while those frozen digests remain.
- Calendar mismatch still refuses before `AUTHORIZED`. The planning-only
  grant surface still documents intended stage `TRACK_A_PR3_PLANNING` and
  still refuses result-bearing fourteen-trial assembly. Return anchors remain
  lineage-bound.
- Existing campaign modules, including `inference.py` at `be2e743c…50a130`,
  were not edited. No private panel, performance value, or 14-trial run was
  accessed.
- Focused campaign tests passed 144. Full suite after repo-map refresh:
  3266 passed, 2 existing platform-conditional skipped.

## 2026-08-23 - Track A PR 3 FIX-2 grant, anchors, prepared file, missing outputs

- Implemented frozen binding plan v3 card `EFR-GRK-PR3-FIX-2` on
  `codex/track-a-pr3-exec1` at start HEAD
  `b785ad9b95fd93d72d90a0dde6ce8858f40609ea`. Plan bytes
  `237194a9…bc90d` remained the immutable input.
- `authorize` still returns `AUTHORIZED` for the planning-only Stage 2 grant
  and still refuses a calendar mismatch. It now examines `now_eligible` and
  `does_not_authorize` so a result-bearing stage cannot authorize PR 3 and
  `TRACK_A_PR3_PLANNING` cannot be forbidden. `run_campaign` refuses a
  result-bearing bundle under that grant and does not load an unbound
  prepared campaign file.
- `simple_adjusted_close_return` now binds `start_anchor`/`end_anchor` to the
  paired `anchors[*].adjusted_close` values. Missing required trial outputs
  classify as `INVALID_DIAGNOSTIC` instead of a null final state.
- Existing campaign modules, including `inference.py` at `be2e743c…50a130`,
  were not edited. No private panel, performance value, or 14-trial run was
  accessed.
- Focused campaign tests passed 141. Full suite after repo-map refresh:
  3263 passed, 2 existing platform-conditional skipped.

## 2026-08-23 - Track A PR 3 FIX-1 calendar binding and unreadable refusals

- Implemented frozen binding plan v3 card `EFR-GRK-PR3-FIX-1` on
  `codex/track-a-pr3-exec1` at start HEAD
  `d6ec9cec3b87600a9ebea431df30c20e7ec5b5a9`. Plan bytes
  `237194a9…bc90d` remained the immutable input.
- `authorize` now refuses unless `RunConfig.calendar_id` and
  `calendar_version` match `record["calendar"]` and the detached binding.
  Missing or unreadable acceptance, grant, protocol, inventory, and binding
  locators return `Authorization(status="REFUSED", ...)` with stable
  reasons instead of raising `OSError`.
- Existing campaign modules, including `inference.py` at `be2e743c…50a130`,
  were not edited. No private panel, performance value, or 14-trial run was
  accessed.
- Focused campaign tests passed 137. Full suite after repo-map refresh:
  3259 passed, 2 existing platform-conditional skipped.

## 2026-08-23 - Track A PR 3 EXEC-5 import-boundary, conformance, docs, CI

- Implemented frozen binding plan v3 card `EFR-GRK-PR3-EXEC-5` on
  `codex/track-a-pr3-exec1` at start HEAD
  `70120dc505349b45a8dc27b22b78f3e3847b149a`. Plan bytes
  `237194a9…bc90d` remained the immutable input.
- Added import-boundary, no-default, and T-7 owner-uniqueness conformance
  tests, the public-safe runner design note, a repo-map refresh, and CI
  wiring that runs committed synthetic campaign fixtures only. Existing
  campaign modules, including `inference.py` at `be2e743c…50a130`, were
  not edited.
- Focused campaign tests passed 135. Full suite after repo-map refresh:
  3257 passed, 2 existing platform-conditional skipped.
- No private panel, performance value, or 14-trial run was accessed. This
  card does not open a PR.

## 2026-08-23 - Track A PR 3 EXEC-4 precondition, reconciliation, runner, bundle

- Implemented frozen binding plan v3 card `EFR-GRK-PR3-EXEC-4` on
  `codex/track-a-pr3-exec1` at start HEAD
  `576274055b0345e0226f68251a00b981aedfc2af`. Plan bytes
  `237194a9…bc90d` remained the immutable input.
- Added shippable `campaign.precondition`, `campaign.reconciliation`,
  `campaign.runner`, and `campaign.bundle`. Existing campaign modules,
  including `inference.py` at `be2e743c…50a130`, were not edited.
- Bound P-1 through P-5, 14-trial required-output reconciliation, bundle
  assembly without a self-hash, and the two-run determinism golden to
  committed synthetic fixtures. No private panel, performance value, or
  14-trial run was accessed.
- Focused campaign tests passed 125. Full suite after repo-map refresh:
  3247 passed, 2 existing platform-conditional skipped.
- Next card remains PR3-EXEC-5: import-boundary, no-default, and T-7
  conformance, docs, repo map, and CI wiring. This card does not open a PR.

## 2026-08-23 - Track A PR 3 EXEC-3 paths, costs, benchmarks

- Implemented frozen binding plan v3 card `EFR-GRK-PR3-EXEC-3` on
  `codex/track-a-pr3-exec1` at start HEAD
  `689640f9d44f66e73f130c3972ed907d6ecdd326`. Plan bytes
  `237194a9…bc90d` remained the immutable input.
- Added shippable `campaign.paths`, `campaign.benchmarks`, and
  `campaign.metrics`. Existing campaign modules, including `inference.py`
  at `be2e743c…50a130`, were not edited. D-1 no longer calls
  `backtest.portfolio`.
- Bound the unit-multiplier cost table, accounting-order, random-rank 10-bps
  basis, split, tied-month, three-month, comparison-gap, SPY-gap, and
  unformable-universe goldens to committed synthetic fixtures. No private
  panel, performance value, or 14-trial run was accessed.
- Focused campaign tests passed 98. Full suite after repo-map refresh:
  3219 passed, 2 existing platform-conditional skipped.
- Next card remains PR3-EXEC-4: precondition, reconciliation, runner, and
  bundle. This card does not open a PR.

## 2026-08-23 - Track A PR 3 EXEC-2 eligibility, baselines, diagnostics

- Implemented frozen binding plan v3 card `EFR-GRK-PR3-EXEC-2` on
  `codex/track-a-pr3-exec1` at start HEAD
  `d493ed626f9f8f950ff2353ff53fb5ea43f16197`. Plan bytes
  `237194a9…bc90d` remained the immutable input.
- Added shippable `campaign.eligibility`, `campaign.baselines`, and
  `campaign.diagnostics`, plus the post-`t` mutation oracle. Existing campaign
  modules, including `inference.py` at `be2e743c…50a130`, were not edited.
- Bound the three zero-target triggers, equal-weight/random-rank targets,
  episode return, Spearman Rank IC, decile curve, and turnover-predecessor
  goldens to committed synthetic fixtures. No private panel, performance
  value, or 14-trial run was accessed.
- Focused campaign tests passed 85. Full suite after repo-map refresh:
  3207 passed, 2 existing platform-conditional skipped.
- Next card remains PR3-EXEC-3: paths, costs, and benchmarks. Precondition
  and bundle code stay out of this card.

## 2026-08-23 - Track A PR 3 EXEC-1 decision-time spine

- Implemented frozen binding plan v3 card `EFR-GRK-PR3-EXEC-1` on
  `codex/track-a-pr3-exec1` at start HEAD
  `98f91acc29f7a208cca22e03b3c9b9051a140ac9`. Plan bytes
  `237194a9…bc90d` / `dc55651e…8ffca3` remained the immutable input.
- Added shippable `campaign.registry`, `campaign.lineage`,
  `campaign.schedule`, and `campaign.returns`. Existing campaign modules,
  including `inference.py` at `be2e743c…50a130`, were not edited.
- Bound T-1 through T-8 and the EXEC-1 goldens to committed synthetic
  fixtures under `tests/fixtures/campaign_runner_v1/`. No private panel,
  performance value, or 14-trial run was accessed.
- Focused campaign tests passed 70. Full suite after repo-map refresh:
  3192 passed, 2 existing platform-conditional skipped.
- Next card remains PR3-EXEC-2: eligibility, baselines, diagnostics, and
  the post-`t` mutation oracle. Path, cost, benchmark, precondition, and
  bundle code stay out of this card.

## 2026-08-23 - Public-safe Track A PR 2 validator and status

- Added `src/pit_manifest_validator_v1` with synthetic fixtures and 31
  focused tests after Codex remediations on this PR. Local full suite on
  this worktree is 3170 passed, 2 skipped.
- Published hashes and counts only: manifest
  `b9d0b1ba…3df32a`, projection `594ec932…fe1111`, decision
  `7e77a557…de1488`, freeze `c160a3b2…4f0ccd`.
- Dataset-review class is `diagnostic_only`. Identity remains 0 accepted
  of 189. Terminal-event policy deferred. Materiality proposal awaits
  exact-SHA approval. Dataset acceptance not granted.
- Raw private rows, ticker lists, private paths, and performance values
  were not published.

## 2026-08-22 - Stage 1 accepted; public-safe aggregates published

- Owner certified local retention of private data and forbade upload of raw
  private data. Later written terms: no deletion duty; aggregates, charts,
  hashes, row counts, non-sensitive metadata, and noncommercial aggregates may
  be public on GitHub.
- Existing acquisition-manifest capability conclusions were bound without a
  new probe. `HistoricalTickerComponents` is recorded available. Stage 1 is
  accepted. Track A PR 2 is eligible and not started.
- Identity evidence remains a separate fail-closed aggregate: 189 identities,
  0 accepted, 450 constraints at deficit 100, first blocking claim C01.
  Materialization was not entered. No A2. No result access.
- Public files: `docs/stage1_accepted_public_record_v1.json` and
  `docs/identity_evidence_public_aggregate_v1.json`. They contain hashes,
  counts, and capability conclusions only.

## 2026-08-22 - EDGAR-referential readjudication of 1194 primary bodies

- After index wrappers failed closed, owner authorized primary-body retrieval
  and later residual retrieval. Union corpus: 1194 filed-document bodies.
- v1 readjudication QA passed but CRITICAL 3/3 failed: C01 fail-closed was
  produced by an invented annotation grammar, not by evaluating the bodies.
- v3 runner used EDGAR-referential profiles. Production root v2 completed
  fail-closed with 6024 constructed records and 0 records covering
  [2014-01-31, 2026-07-01). QA 22/22. This is an evidence-class gap, not a
  runner defect. A2 listing events cannot cover C01 primitives.

## 2026-08-20 - Residual primary-body retrieval completed

- Owner authorized a new residual root after v2's non-503 timeout hard-stop.
  Residual execute retrieved 940/940 HTTP 200, including the previously timed
  out target. Union 254+940=1194. Dead v2 root was not reused.

## 2026-08-20 - Primary-body retrieval v2 hard-stop on non-503 timeout

- Owner authorized one SEC primary-body evidence-extension stage. Discovered
  link only from frozen v5 index pages. v1 pre-gate rejected: review hashes
  were not byte-verified. v2 closed that defect, enumerated 1194 targets, and
  passed shell QA plus a 3/3 pre-network gate.
- Execute retrieved 254 bodies then hard-stopped on TRANSPORT_TIMEOUTERROR
  with zero response bytes. Dead root frozen. No timeout retry. No A2.

## 2026-08-20 - Identity adjudication fail-closed on v5 index wrappers

- Owner authorized adjudication-only on frozen Phase-B v5. The corpus is Atom
  locators plus EDGAR index.htm wrappers, not primary filed document bodies,
  so no C01-C12 claim can cover [2014-01-31, 2026-07-01).
- 189/189 identities REJECTED_FAIL_CLOSED, accepted count 0, all 450 deficits
  exactly 100, first blocking claim C01. Raw retrieval is not acceptance.

## 2026-08-20 - Phase B v5 raw acquisition completed

- Live core_v18 / v5 execute finished with 567 queries, 189 identities, and
  1761 HTTP 200 responses. Acquisition integrity is not identity acceptance.
  Accepted identity coverage remained 0.

## 2026-08-02 - Frozen Dataset-Independent Protocol Core

- Began in a fresh linked worktree on
  `codex/protocol-core-extraction` after verifying the worktree `HEAD`, cached
  `origin/main`, and live GitHub `main` all equalled PR #182's protected merge
  `d48d294a71829e790922a0b61023ef436bf04084`; ahead/behind was `0/0`, the
  tree was clean, and no pull request was open.
- Resolved the historical extraction blueprint against live source, frozen
  campaign artifacts, and committed golden/mutation assertions before editing.
  The resulting function inventory is binding for this change:

| Function or binding | Classification | Reuse or extraction decision |
| --- | --- | --- |
| `encode_listing_lineage_key_v1` | genuinely missing production logic | Extract the test-local validated encoding into shippable code; no production equivalent exists. |
| `is_valid_price_anchor` | genuinely missing production logic | Add the exact campaign scalar gate; panel and private backtest gates remain layer-specific. |
| `mom_12_1_from_anchors` | thin campaign-specific adapter | Bind the frozen scalar gate and formula while leaving the pandas `calculate_12_1_momentum` panel API unchanged. |
| `rev_1m_from_anchors` | thin campaign-specific adapter | Bind the frozen scalar gate and formula while leaving the pandas `calculate_short_term_reversal` panel API unchanged. |
| `low_vol_3m_from_anchors` | genuinely missing production logic | Add the exact 64-anchor, 63-simple-return, negative `ddof=1` computation with fixture-preserving arithmetic; the panel volatility API is not adapted. |
| `order_eligible` | genuinely missing production logic | Add high-to-low factor ordering with ascending canonical-byte tie breaks; pandas rank and portfolio selection semantics differ. |
| `assign_deciles` | genuinely missing production logic | Add the frozen high-to-low remainder-first assignment and explicit `D1` through `D10` output labels; pandas `qcut` is incompatible. |
| `top_decile_count` | genuinely missing production logic | Add the exact `N//10 + bool(N%10)` count used by the frozen rank baseline. |
| `factor_target_turnover` | genuinely missing production logic | Add target-to-target diagnostic turnover in a dedicated module, structurally separate from drift-aware strategy turnover. |
| `holm_adjust` | genuinely missing production logic | Add the fixed three-factor, alpha-0.05 Holm procedure with frozen tie order and original-factor mapping. |
| `draw_segment_indices` | genuinely missing production logic | Add one circular within-segment draw using the frozen long/short block rules and one RNG call. |
| `bootstrap_mean_rank_ic` | genuinely missing production logic | Add joint bootstrap distributions over already-prepared numeric three-factor segments only; no calendar, fold, purge, or dataset construction. |
| `rank_ic_robustness` | genuinely missing production logic | Add a public common-complete-case-only API; factor-all-valid comparison remains a private test oracle, never a runtime switch. |
| `classify_diagnostic` | genuinely missing production logic | Add the ordered five-state campaign tree; the existing two-state feature-coverage classifier remains unchanged. |
| Strategy-turnover conformance tests | conformance test binding to existing production logic | Call `run_long_only_backtest` and bind drifted-pretrade turnover at `0.4`, `1.0`, and `2.0`; add no campaign accounting helper. |
| Fixed-cost conformance tests | conformance test binding to existing production logic | Call `run_long_only_backtest` and bind every fixed-bps table value plus `0.0055/0.0945` and `0.0022/0.0978`; add no cost implementation. |

- The public inference surface fixes factor order as `MOM_12_1`, `REV_1M`,
  `LOW_VOL_3M` and uses named `FactorVector` bindings. Bootstrap matrices also
  carry that explicit `factor_order`; no anonymous positional result is exposed
  without the binding.
- Moved or production-bound the existing listing, factor, decile-count,
  factor-turnover, Holm, bootstrap, final-state, robustness, strategy-turnover,
  and fixed-cost fixture assertions. An AST-based boundary test permits only
  standard-library, NumPy, and local campaign imports and checks that public
  parameters are not dataset-shaped; it does not pin classification prose in
  docstrings.
- Added only `src/campaign` to the deterministic repo-map generator and
  regenerated `docs/repo_map.md` through `python scripts/repo_map.py`. Frozen
  contracts, preregistration, trial inventory, feature/backtest production
  modules, CI, private data, and all dataset-bound or result-bearing behavior
  remain unchanged.
- Focused campaign and structure validation passed 112 tests. The full suite
  passed 3,139 tests with two existing platform-conditional `longdouble`
  skips. Ruff, compileall for `src`, `tests`, `research`, and `lean`, the
  isolated package build, deterministic repo-map regeneration, and whitespace
  checks passed.

## 2026-08-01 - Protocol-Core Parallel-Lane Roadmap Correction

- Began from a clean worktree at verified protected baseline
  `c178d16d84a455774bcde73f21a9e3ff39ea7b2c`, the merge of PR #180; GitHub
  also verified PR #181 merged at
  `12e280d9afa2f23aa2850b13a08f7e8447c4b89e` and that no PR was open at the
  start of this work.
- Amended the active roadmap to permit a separately bounded, golden-backed,
  dataset-independent protocol-core lane while keeping the owner EODHD gate,
  Track A PR 2, Track A PR 3, and every dataset-bound or result-bearing action
  blocked. The roadmap now owns four binding PR 3 acceptance criteria.
- Refreshed the active handoff and marked three retained private EODHD dry-run
  checkpoints historical. Each now discloses that referenced private summaries
  without a tracked producer came from private-side tooling not retained in the
  public repository.
- Added focused conformance tests for the verified correction checkpoint,
  historical provenance, the three-condition parallel boundary, the exact
  blocked inventory, and the operative relations and negations in the four PR 3
  criteria.
- Independent P1/P2 review surfaced and remediated an incorrect PR #181 merge
  SHA, ambiguous use of `Stage 1`, and tests that initially checked policy nouns
  without binding their relationships. Independent re-review found no remaining
  P1/P2 issue.
- Project-structure validation passed 77 tests. The full suite passed 3,104
  tests with two platform-conditional `longdouble` skips. Ruff, compileall, the
  isolated package build, and whitespace checks passed.
- No research runtime, frozen fixture value, campaign contract,
  preregistration, 14-trial inventory, `PROJECT_SPEC.md`, charter factor count,
  repo map, hardcoded path, Track B, liquidity, plotting, LEAN, WorldQuant,
  additional factor, private data, or empirical result changed.

## 2026-08-01 - Same-PR Protected Lifecycle Authorization

- At the owner's explicit direction, root `AGENTS.md` now interprets an
  instruction to create or publish one PR as authorization for that same PR's
  normal protected lifecycle unless the owner narrows or revokes it. The
  controller owns the procedural sequence; neither source authorizes another
  PR, scope expansion, auto-merge, protection bypass, deployment, sensitive
  data, brokerage, or destructive action.
- Review-required PRs remain blocked until Codex review completes cleanly on the
  exact current head, required CI and formal reviews pass, and no review thread
  remains unresolved. A verified in-scope remediation may be published and its
  addressed thread replied to and resolved; unverified or disputed findings
  remain open and stop the lifecycle.
- Exact-head review `4836054644` of `d3375f6` found that thread resolution was
  missing from the lifecycle grant. Commit `0f432ae` added that bounded action.
  Re-review `4836073605` then required this durable engineering record.
- Re-review `4836085616` of `26de916` found that the eligibility wording could
  miss actionable PR-level or independent-audit findings without inline threads.
  The general no-unresolved-actionable-finding gate now covers every review
  channel, whether or not GitHub exposes a resolvable thread.
- Project-structure validation passed 74 tests. The full suite passed 3,101
  tests with two platform-conditional `longdouble` skips. Ruff, compileall,
  Skill audit, deterministic repo-map regeneration, whitespace checks, and
  independent P1/P2 diff review passed.
- No research method, runtime, factor, strategy, campaign, private data, vendor
  access, performance interpretation, deployment, brokerage, paper, or live
  behavior changed.

## 2026-08-01 - Active Handoff Compaction And Permanent Resume Routing

- PR #178 merged as `3e1f30db0aa3019d67300283ad55e89ac62d64a7`
  from final head `bcbe2a5c654e229ad16cef0be291a8313e9394c8`.
  Draft PR #148 head `6ac11c2ef2d99d0d9216e2cc4fa669a2c2c96469`
  was then closed without merge because PR #178 absorbed its valid intent.
- Compressed `docs/current_handoff.md` from 837 to 91 lines. The handoff now
  owns the timestamped operational checkpoint and next-action routing; the
  roadmap owns program status, dependencies, and gate/completion criteria.
- Restored permanent handoff-first resume routing across AGENTS, controller,
  charter, generated repo map, and relationship tests without changing the
  20-line Staged Quant Workflow Skill.
- Mapped every retired handoff section to canonical contracts or durable logs.
  The exact identifiers below were the only historical audit details without a
  separate durable-log copy and are retained here before deletion.
- PR #177 completed at merge `f50b6e77b0c3a0226e246459e2a394d1489210ac`
  from final head `c04133315911c74c96e77984b5968792434aee8f`.

### Preserved PR #177 Intermediate Exact-Head CI

| Head | CI run | Head | CI run | Head | CI run |
| --- | ---: | --- | ---: | --- | ---: |
| `6a7445f` | `30684864773` | `e5d72c2` | `30685562719` | `0179ebb` | `30686127537` |
| `b8149c2` | `30686852275` | `1f6c801` | `30687469154` | `86f6929` | `30687930346` |
| `a5b6695` | `30688393600` | `bc4c201` | `30689003562` | `d2ac8cd` | `30689676655` |
| `12cacaa` | `30690253765` | `fc561e4` | `30690874955` | `e9c2707` | `30691526104` |
| `46679c4` | `30692101398` | `5b08be6` | `30692981109` | `242f373` | `30693611292` |
| `3aeeb5a` | `30694138955` | `e6c7ad5` | `30694731334` | `5869193` | `30695127750` |
| `9bbc2c3` | `30696026141` | `93adce5` | `30696493027` | `2c6b827` | `30697181943` |

### Preserved Registry Exact-Head CI

| Stage | CI run | Stage | CI run |
| --- | ---: | --- | ---: |
| R1C | `30470068227` | R1D | `30474619015` |
| R1E | `30478013476` | R1F | `30481526688` |
| R1G | `30485367220` | R1H | `30489229758` |

- Project-structure validation passed 74 tests. The full suite passed 3,101
  tests with two platform-conditional `longdouble` skips. Ruff, compileall,
  isolated package build, Skill audit, deterministic repo-map regeneration, and
  unstaged whitespace checks passed.
- No campaign protocol, Skill, research runtime, factor, strategy, private data,
  performance interpretation, brokerage, paper, or live behavior changed.

## 2026-08-01 - Governance Source-Of-Truth Convergence

- Reduced `AGENTS.md` from 165 to 80 lines, the long-running controller from 468
  to 120 lines, and the current roadmap from 261 to 120 lines while preserving
  research-safety, alignment, validation, review, and stop boundaries.
- Removed duplicated review, polling, push, and merge policy from the roadmap
  and research charter. Corrected the roadmap to PR #177's protected merge,
  marked the old handoff narrative as superseded pending its dedicated
  compaction, and regenerated the repo map with the new responsibility index.
- Replaced cross-document prose and review-history assertions with canonical
  owner, reference, authorization, predecessor-gate, and review-lifecycle
  checks. Contract, registry, preregistration, and golden-fixture semantics
  remain tested only at their authoritative sources.
- Acceptance follow-up removed the remaining authorization action inventories
  from the controller and tests; only `AGENTS.md` enumerates those actions. The
  repo map now references the canonical CI workflow instead of maintaining
  another command list and gives a portable Skill-audit invocation.
- Exact-head Codex review found that assigning latest-snapshot ownership to the
  still-historical handoff left a contradictory startup path. Until the
  dedicated compaction PR, the roadmap now owns the latest snapshot and startup
  sources treat only the handoff's top supersession notice as current.
- The 20-line routing Skill remains unchanged. It reads `AGENTS.md` first and
  grants no contrary authority, so the transitional roadmap-first startup rule
  applies without duplicating temporary ownership inside the Skill.
- Project-structure validation passed 73 tests. The full suite passed 3100 tests
  with two platform-conditional `longdouble` skips. Ruff, compileall, isolated
  package build, Skill audit, deterministic repo-map regeneration, and all
  whitespace checks passed.
- No research runtime, campaign contract, Skill, factor, strategy, accounting,
  private data, vendor access, performance interpretation, brokerage, paper, or
  live behavior changed.

## 2026-07-31 - PR 177 Twenty-Fourth-Review Circular-Bootstrap Remediation

- Exact-head Codex review `4834551495` of `2c6b827` completed with one P1:
  non-circular length-six blocks plus tail truncation assigned unequal expected
  row weights when segment length was not divisible by six, invalidating the
  intended globally centered null expectation.
- Replaced the long-segment rule with circular starts drawn uniformly from all
  positions. Each block wraps only within its own segment; the concatenated
  draw is still truncated to `n`, but every local row now has expected
  inclusion weight exactly one. Short segments retain their frozen one-row
  resampling and singleton behavior.
- Updated the seeded shared-draw fixture and added a 63-record exhaustive
  golden over nine length-seven segments. It proves circular unit weights and
  centered-null expectation while rejecting the former
  `[1,1.5,1,1,1,1,0.5]` weights and nonzero MOM/LOW_VOL expected null means.
- Focused project-structure validation passed 71 tests. The full suite passed
  3098 tests with two platform-conditional skips. Full Ruff, compileall, Skill
  audit, safe YAML/JSON parsing with exact 14-trial reconciliation,
  deterministic repo-map regeneration, isolated sdist/wheel build, `git diff
  --check`, privacy, non-ASCII, and hidden-Unicode/control scans passed.
- No vendor API, credential, private row, performance value, purchase, review-
  thread reply/resolution, merge, brokerage, paper, or live behavior was
  accessed or performed.

## 2026-07-31 - PR 177 Twenty-Third-Review Baseline-Episode Remediation

- Exact-head Codex review `4834522202` of `93adce5` completed with one P2: the
  two required baseline episode series did not bind how a 21-row diagnostic
  behaves when the next monthly execution precedes its endpoint.
- Added `frozen_target_execution_to_e_plus_21_v1` to the preregistration and
  exact trial inventory. Equal-weight and random-rank targets freeze at signal
  close, start at execution, and hold static initial weights through `e+21`.
  Their gross cost-free episode is the weighted sum of target constituent
  simple adjusted-close returns, not a continuous-path slice.
- Required any invalid targeted constituent to invalidate and retain the whole
  episode without survivor renormalization, fill, cash/zero substitution, or
  alternate rows. Added a short-month fixture where a row-20 reset produces
  the forbidden `0.10` path while the row-21 frozen episode remains `0.01`.
- Focused project-structure validation passed 70 tests. The full suite passed
  3097 tests with two platform-conditional skips. Full Ruff, compileall, Skill
  audit, safe YAML/JSON parsing with exact 14-trial reconciliation,
  deterministic repo-map regeneration, isolated sdist/wheel build, and `git
  diff --check` passed.
- No vendor API, credential, private row, performance value, purchase, review-
  thread reply/resolution, merge, brokerage, paper, or live behavior was
  accessed or performed.

## 2026-07-31 - PR 177 Twenty-Second-Review Held-Return Remediation

- Exact-head Codex review `4834496727` of `9bbc2c3` completed with one P2: the
  continuous holdings path did not bind the strategy and primary benchmark to
  one held-return price field, adjacent-return formula, and anchor policy.
- Added `adjusted_close_simple_held_return_v1` for factor strategies, both
  long-only baselines, and the factor-matched primary benchmark. It uses exact
  adjacent common-calendar adjusted-close simple returns, strict positive
  real non-Boolean anchors, the frozen lineage policy, and no repair or raw-
  close fallback. Strategy anchor failures invalidate the trial; primary-
  benchmark failures trigger the required hard-invalid comparison route.
- Added a two-security 2-for-1 split fixture. The required adjusted path keeps
  gross return, turnover, cost, and active return at zero; the forbidden raw
  path produces `-0.25` gross return, `1/3` turnover, and `0.00025` 10-bps
  cost impact. Separate corporate-action cash flows cannot be added to the
  adjusted proxy.
- Focused project-structure validation passed 69 tests. The full suite passed
  3096 tests with two platform-conditional skips. Full Ruff, compileall, Skill
  audit, safe YAML/JSON parsing with exact 14-trial reconciliation,
  deterministic repo-map regeneration, isolated sdist/wheel build, and `git
  diff --check` passed.
- No vendor API, credential, private row, performance value, purchase, review-
  thread reply/resolution, merge, brokerage, paper, or live behavior was
  accessed or performed.

## 2026-07-31 - PR 177 Twenty-First-Review Factor-Lineage Remediation

- Exact-head Codex review `4834461569` of `5869193` completed with one P2:
  factor price anchors were numerically gated but not bound to the resolved
  permanent-security/listing lineage, leaving rename and ticker-reuse behavior
  implementation-dependent.
- Added `factor_anchor_lineage_v1`. Every factor anchor carries accepted
  normalized permanent-security, listing, listing-episode, alias-interval, and
  lineage-evidence fields and must match the signal target identity exactly.
  Only a contiguous, nonoverlapping, evidenced same-identity symbol rename may
  traverse aliases; ticker-only joins and identity/episode changes fail closed.
- Added executable accepted-rename and equal-ticker/different-issuer fixtures.
  The former retains momentum `0.25`; the latter proves a ticker-only `0.25`
  calculation exists but is rejected before decision-time eligibility. The
  shared target helper now consumes the lineage gate.
- Focused project-structure validation passed 68 tests. The full suite passed
  3095 tests with two platform-conditional skips. Full Ruff, compileall, Skill
  audit, safe YAML/JSON parsing with exact 14-trial reconciliation,
  deterministic repo-map regeneration, isolated sdist/wheel build, and `git
  diff --check` passed.
- No vendor API, credential, private row, performance value, purchase, review-
  thread reply/resolution, merge, brokerage, paper, or live behavior was
  accessed or performed.

## 2026-07-31 - PR 177 Twentieth-Review Prospective-Append Remediation

- Exact-head Codex review of `e6c7ad5` completed with one P2: binding a single
  exact accepted-data manifest would require rebinding on every future batch
  and reset the prospective anchor indefinitely.
- Split prospective data identity into an immutable historical seed/cutoff and
  a succession policy frozen in the detached binding. Future batches use a
  content-addressed append record with consecutive sequence, previous hash,
  batch hash, nonoverlapping increasing session bounds, and UTC ingestion time;
  appends never reset the original anchor.
- Required corrections to append an audit record without overwriting prior
  artifacts or retroactively recomputing frozen signals.
- Added a two-batch chain fixture that starts after a pre-binding seed cutoff,
  preserves hash succession, and matures/counts February and March while a
  forbidden per-batch reanchor counts neither.
- Focused project-structure validation passed 67 tests. The full suite passed
  3094 tests with two platform-conditional skips. Full Ruff, compileall, Skill
  audit, safe YAML/JSON parsing with exact 14-trial reconciliation,
  deterministic repo-map regeneration, isolated sdist/wheel build, `git diff
  --check`, and added-line privacy, non-ASCII, and hidden-Unicode/control scans
  passed.
- No vendor API, credential, private row, performance value, purchase, review-
  thread reply/resolution, merge, brokerage, paper, or live behavior was
  accessed or performed.

## 2026-07-31 - PR 177 Nineteenth-Review Run-Binding Remediation

- Exact-head Codex review of `3aeeb5a` completed with one P2: prospective
  counting could begin after runner-code freeze but before the complete
  detached run binding fixed configuration and environment identity.
- Added detached-run-binding completion to the maximum normalized UTC anchor.
  Completion requires exact protocol, inventory, accepted data, code, config,
  and environment identity binding before any result-bearing job; incomplete
  binding forbids prospective counting.
- Added a staggered fixture where code freezes before an August signal but the
  detached binding completes afterward, forcing the prospective start to the
  next qualifying September signal.
- Focused project-structure validation passed 66 tests. The full suite passed
  3093 tests with two platform-conditional skips. Full Ruff, compileall, Skill
  audit, safe YAML/JSON parsing with exact 14-trial reconciliation,
  deterministic repo-map regeneration, isolated sdist/wheel build, `git diff
  --check`, and added-line privacy, non-ASCII, and hidden-Unicode/control scans
  passed.
- No vendor API, credential, private row, performance value, purchase, review-
  thread reply/resolution, merge, brokerage, paper, or live behavior was
  accessed or performed.

## 2026-07-31 - PR 177 Eighteenth-Review Prospective-Time Remediation

- Exact-head Codex review of `242f373` completed with two P2 findings: freeze
  timestamps and signal dates lacked one comparable instant, and the 12/24
  counter could authorize opening before the threshold observation matured.
- Required timezone-aware RFC 3339 freeze instants normalized to UTC and
  official XNYS close instants from the frozen calendar converted to UTC. A
  same-day signal qualifies only when its close is strictly after the latest
  normalized freeze instant.
- Made threshold counter increment operational only. Protected opening must be
  strictly after the later of the threshold signal's `e+21` label close and
  following monthly execution close, after outputs are persisted and all
  separate authorization/Track B access gates pass.
- Added same-day before/at/after-close and 12/24 label-versus-strategy maturity
  fixtures, including rejection of naive timestamps and exact-maturity access.
- Focused project-structure validation passed 65 tests. The full suite passed
  3092 tests with two platform-conditional skips. Full Ruff, compileall, Skill
  audit, safe YAML/JSON parsing with exact 14-trial reconciliation,
  deterministic repo-map regeneration, isolated sdist/wheel build, `git diff
  --check`, and added-line privacy, non-ASCII, and hidden-Unicode/control scans
  passed.
- No vendor API, credential, private row, performance value, purchase, review-
  thread reply/resolution, merge, brokerage, paper, or live behavior was
  accessed or performed.

## 2026-07-31 - PR 177 Seventeenth-Review Cutoff And Path Remediation

- Exact-head Codex review of `5b08be6` completed with one P1 and one P2: a
  diagnostic label could finish at the accepted cutoff while its continuous
  target lacked the next monthly execution, and invalid-month exclusion left
  economic-path treatment undefined.
- Defined a calendar-only continuous schedule before target freeze. A boundary
  signal whose label is complete but whose next monthly execution exceeds the
  cutoff remains in factor diagnostics and creates no strategy target,
  turnover, cost, invalid output, or hard-validity failure.
- Kept sparse/tied zero-target months in the single continuous strategy and
  invested-benchmark path. Filtering, direct target bridges, segment restarts,
  turnover/cost omission, and separate annualization are forbidden.
- Added a 22-session July 2024 cutoff fixture and a valid/tied/valid classifier
  fixture that distinguishes the required continuous economic path from a
  false-positive filtered path.
- Focused project-structure validation passed 63 tests. The full suite passed
  3090 tests with two platform-conditional skips. Full Ruff, compileall, Skill
  audit, safe YAML/JSON parsing with exact 14-trial reconciliation,
  deterministic repo-map regeneration, isolated sdist/wheel build, `git diff
  --check`, and added-line privacy, non-ASCII, and hidden-Unicode/control scans
  passed.
- No vendor API, credential, private row, performance value, purchase, review-
  thread reply/resolution, merge, brokerage, paper, or live behavior was
  accessed or performed.

## 2026-07-31 - PR 177 Sixteenth-Review Benchmark And Classifier Remediation

- Exact-head Codex review of `46679c4` completed with two P2 findings: the
  invalid-factor-month rule reused factor cash for the equal-weight primary
  benchmark, and final-state classification did not consume bootstrap-support
  coverage.
- Kept the equal-weight baseline and primary benchmark invested in every
  nonempty unique decision-time eligible universe on sparse/tied factor
  months. The factor and random-rank targets still liquidate to cash, while
  their active returns are retained descriptively and excluded from final-
  state support. Duplicate or empty benchmark targets remain unformable rather
  than being replaced by cash.
- Added an integrated tied-factor fixture covering both portfolio paths and
  exact 10/25-bps active returns. Added nondegenerate bootstrap support for all
  three factors as an explicit coverage input to the ordered classifier, plus
  false-support and hard-validity-precedence boundary cases.
- Focused project-structure validation passed 61 tests. The full suite passed
  3088 tests with two platform-conditional skips. Full Ruff, compileall, Skill
  audit, safe YAML/JSON parsing with exact 14-trial reconciliation,
  deterministic repo-map regeneration, isolated sdist/wheel build, `git diff
  --check`, and added-line privacy, non-ASCII, and hidden-Unicode/control scans
  passed.
- No vendor API, credential, private row, performance value, purchase, review-
  thread reply/resolution, merge, brokerage, paper, or live behavior was
  accessed or performed.

## 2026-07-31 - PR 177 Fifteenth-Review Bootstrap And Key Remediation

- Exact-head Codex review of `e9c2707` completed with one P1 and one P2: short
  bootstrap segments were copied unchanged, and key freeze scope across
  staggered factor eligibility was ambiguous.
- Changed lengths two through six to one-row within-segment draws with
  replacement, retained length-six blocks for longer segments, and added a
  nondegenerate resampling-support coverage gate.
- Froze keys campaign-wide at earliest any-factor decision-time eligibility,
  with every later factor reusing the same bytes.
- Added a deterministic 60-record/ten-segment resampling fixture and a
  staggered factor-eligibility key fixture. Focused project-structure
  validation passed 61 tests. The full suite passed 3088 tests with two
  platform-conditional skips. Full Ruff, compileall, Skill audit, YAML and JSON
  parsing, deterministic repo-map regeneration, `git diff --check`, added-line
  privacy and Unicode/control scans, and isolated sdist/wheel build passed.
- No vendor API, credential, private row, performance value, purchase, review-
  thread reply/resolution, merge, brokerage, paper, or live behavior was
  accessed or performed.

## 2026-07-31 - PR 177 Fourteenth-Review Common-Clock Baseline Remediation

- Exact-head Codex review of `fc561e4` completed with two P2 findings:
  prospective eligibility lacked a cross-factor predicate, and random-rank
  behavior on sparse, tied, or duplicate-key months was unspecified.
- Froze the prospective clock to all three decision-time-valid factor
  rebalances, retaining but not counting subset-valid signals.
- Applied the same three factor invalid-month triggers to both baselines:
  retained invalid output, zero target, full cash, invalid/missing episodic
  return, continuous liquidation/cash path with invalid flag, and no random
  seed or permutation consumption.
- Added subset-factor and sparse/tied/duplicate integrated fixtures. Focused
  project-structure validation passed 59 tests. The full suite passed 3086
  tests with two platform-conditional skips. Full Ruff, compileall, Skill
  audit, YAML and JSON parsing, deterministic repo-map regeneration, `git diff
  --check`, added-line privacy and Unicode/control scans, and isolated sdist/
  wheel build passed.
- No vendor API, credential, private row, performance value, purchase, review-
  thread reply/resolution, merge, brokerage, paper, or live behavior was
  accessed or performed.

## 2026-07-31 - PR 177 Thirteenth-Review Eligibility And Freeze Remediation

- Exact-head Codex review of `12cacaa` completed with two P2 findings: a
  generic complete-history flag contradicted endpoint-only MOM/REV eligibility,
  and the prospective start rule omitted code and dataset-policy freezes.
- Replaced the generic gate in both machine-readable policy and the integrated
  decision-time helper with factor-specific lookback-position and required-
  anchor validity. Interior non-input prices cannot alter targets or benchmark
  membership.
- Anchored prospective counting to the maximum protocol, runner-code, and
  dataset-policy freeze timestamp, with a strict-after boundary and no
  backfill.
- Added a two-factor 100-listing target/benchmark fixture and a staggered-
  timestamp prospective-start fixture. Focused project-structure validation
  passed 58 tests. The full suite passed 3085 tests with two platform-
  conditional skips. Full Ruff, compileall, Skill audit, YAML and JSON parsing,
  deterministic repo-map regeneration, `git diff --check`, added-line privacy
  and Unicode/control scans, and isolated sdist/wheel build passed.
- No vendor API, credential, private row, performance value, purchase, review-
  thread reply/resolution, merge, brokerage, paper, or live behavior was
  accessed or performed.

## 2026-07-31 - PR 177 Twelfth-Review Interior-Missing Remediation

- Exact-head Codex review of `d2ac8cd` completed with one P2: the MOM/REV
  lookback counts could be interpreted as either common-calendar position
  spans or contiguous observed-price requirements.
- Replaced the ambiguous price-anchor counts with explicit 253/22 inclusive
  common-calendar position spans, two required observed formula anchors, and a
  rule that unreferenced interior missing or invalid prices have no factor-
  value or eligibility effect and receive no repair.
- Added both-factor interior-missing fixtures that preserve momentum `0.25`
  and reversal `0.10` while proving a forbidden full-window validity gate
  would reject the same inputs.
- Focused project-structure validation passed 56 tests. The full suite passed
  3083 tests with two platform-conditional skips. Full Ruff, compileall, Skill
  audit, YAML and JSON parsing, deterministic repo-map regeneration, `git diff
  --check`, added-line privacy and Unicode/control scans, and isolated sdist/
  wheel build passed.
- No vendor API, credential, private row, performance value, purchase, review-
  thread reply/resolution, merge, brokerage, paper, or live behavior was
  accessed or performed.

## 2026-07-31 - PR 177 Eleventh-Review Factor-Anchor Remediation

- Exact-head Codex review of `bc4c201` completed with one P2: momentum and
  reversal lacked the strict price-anchor validation already frozen for low
  volatility and forward returns.
- Required every referenced MOM/REV numerator and denominator anchor to be a
  present, finite, strictly positive real non-Boolean scalar before division.
  An invalid anchor retains an invalid/missing factor value, excludes and
  counts the factor-specific listing, and permits no repair path.
- Added `0.25` momentum and `0.10` reversal golden values plus mutations of
  every anchor position through missing, Boolean, non-finite, zero, and
  negative values.
- Focused project-structure validation passed 56 tests. The full suite passed
  3083 tests with two platform-conditional skips. Full Ruff, compileall, Skill
  audit, YAML and JSON parsing, deterministic repo-map regeneration, `git diff
  --check`, added-line privacy and Unicode/control scans, and isolated sdist/
  wheel build passed.
- No vendor API, credential, private row, performance value, purchase, review-
  thread reply/resolution, merge, brokerage, paper, or live behavior was
  accessed or performed.

## 2026-07-31 - PR 177 Tenth-Review Return And Bootstrap Remediation

- Exact-head Codex review of `a5b6695` completed with two P2 findings: the
  diagnostic forward return had no simple/log formula or anchor validity, and
  centered versus uncentered bootstrap draw reuse was unspecified.
- Froze the 21-row diagnostic endpoint return to adjusted-close simple return
  with both anchors present, finite, strictly positive, real, and non-Boolean.
  Invalid anchors retain an invalid factor-month outcome and counted reason,
  with every repair and log fallback forbidden.
- Froze one block-start draw per replicate/segment and shared its exact row
  indices across all factors and both uncentered interval and null-centered
  p-value tables. A second RNG pass is forbidden.
- Added endpoint-price and three-replicate segmented-bootstrap fixtures that
  distinguish log returns, invalid anchors, separate RNG passes, index vectors,
  and both resampled mean distributions.
- Focused project-structure validation passed 55 tests. The full suite passed
  3082 tests with two platform-conditional skips. Full Ruff, compileall, Skill
  audit, YAML and JSON parsing, deterministic repo-map regeneration, `git diff
  --check`, added-line privacy and Unicode/control scans, and isolated sdist/
  wheel build passed.
- No vendor API, credential, private row, performance value, purchase, review-
  thread reply/resolution, merge, brokerage, paper, or live behavior was
  accessed or performed.

## 2026-07-31 - PR 177 Ninth-Review LOW_VOL Return Remediation

- Exact-head Codex review of `86f6929` completed with one P2: the low-
  volatility input did not distinguish simple from log returns or freeze
  invalid price-anchor behavior.
- Replaced the alias formula with the exact adjacent adjusted-close simple-
  return calculation over `d=t-62..t` and explicitly forbade log returns.
- Required 64 present, finite, strictly positive real non-Boolean anchors.
  Invalid anchors produce a retained invalid/missing factor value, factor-
  specific eligibility exclusion, and counted reason with no repair path.
- Extended the existing off-by-one fixture to distinguish the frozen simple
  negative sample standard deviation `-0.01833030277982336` from the forbidden
  log value `-0.017765781758667692` and cover missing, Boolean, non-finite,
  zero, negative, and short anchor inputs.
- Focused project-structure validation passed 53 tests. The full suite passed
  3080 tests with two platform-conditional skips. Full Ruff, compileall, Skill
  audit, YAML and JSON parsing, deterministic repo-map regeneration, `git diff
  --check`, added-line privacy and Unicode/control scans, and isolated sdist/
  wheel build passed.
- No vendor API, credential, private row, performance value, purchase, review-
  thread reply/resolution, merge, brokerage, paper, or live behavior was
  accessed or performed.

## 2026-07-31 - PR 177 Eighth-Review Holm-Index Remediation

- Exact-head Codex review of `1f6c801` completed with one P2: the adjusted-p
  formula did not define whether `k` was zero- or one-based.
- Froze `k=1..3`, Python access at `k-1`, running maxima over all sorted
  positions through `k`, capping at 1, stable factor-order tie breaking,
  sequential stop behavior, and mapping adjusted values back to factor order.
- Added a three-p-value golden fixture whose sorted multipliers are
  `0.03,0.06,0.04`, sorted adjusted values are `0.03,0.06,0.06`, factor-order
  adjusted values are `0.06,0.03,0.06`, and only `REV_1M` is rejected.
- Focused project-structure validation passed 53 tests. The full suite passed
  3080 tests with two platform-conditional skips. Full Ruff, compileall, Skill
  audit, YAML and JSON parsing, deterministic repo-map regeneration, `git diff
  --check`, added-line privacy and Unicode/control scans, and isolated sdist/
  wheel build passed.
- No vendor API, credential, private row, performance value, purchase, review-
  thread reply/resolution, merge, brokerage, paper, or live behavior was
  accessed or performed.

## 2026-07-31 - PR 177 Seventh-Review Random-Selection Remediation

- Exact-head Codex review of `b8149c2` completed with one P2: the random-rank
  baseline did not map its frozen permutation uniquely to a top-decile target.
- Froze the seed's date token to strict signal date `t`, the canonical input to
  ascending listing-key bytes, the permutation to high-to-low rank, selection
  to the first remainder-aware top-decile chunk, weights to equal weight, and
  target serialization back to ascending canonical-key order.
- Added a valid non-divisible 103-key golden fixture. It asserts the SHA-256
  preimage digest, uint64 seed, complete `PCG64DXSM` permutation, 11 selected
  canonical keys, weights, serialization, and a discriminating last-chunk
  rejection.
- The random baseline remains one semantic trial and the frozen inventory
  remains exactly 14.
- Focused project-structure validation passed 52 tests. The full suite passed
  3079 tests with two platform-conditional skips. Full Ruff, compileall, Skill
  audit, YAML and JSON parsing, deterministic repo-map regeneration, `git diff
  --check`, added-line privacy and Unicode/control scans, and isolated sdist/
  wheel build passed.
- No vendor API, credential, private row, performance value, purchase, review-
  thread reply/resolution, merge, brokerage, paper, or live behavior was
  accessed or performed.

## 2026-07-31 - PR 177 Sixth-Review Cost-Accounting Remediation

- Exact-head Codex review of `0179ebb` completed with one P1 and one P2: the
  fixed-bps formula omitted post-return growth, and the random-rank baseline's
  continuous return had no frozen cost basis.
- Aligned portfolio and security-level costs to the accepted execution timing:
  held incoming return, gross multiplier, drifted turnover, post-return equity
  charge, then beginning-period net-return impact.
- Froze the equal-weight baseline as cost-free and the random-rank continuous
  baseline as net at primary 10 bps while keeping both 21-row episode outputs
  gross and cost-free. The random baseline remains one semantic trial and the
  inventory remains exactly 14.
- Added discriminating nonzero-return fixtures: 10% gross return and turnover
  2.0 produce 0.0055 cost impact at 25 bps and 0.0022 at the random baseline's
  10 bps. A forbidden pre-return-equity computation produces a different
  value.
- Focused project-structure validation passed 51 tests. The full suite passed
  3078 tests with two platform-conditional skips. Full Ruff, compileall, Skill
  audit, YAML and JSON parsing, deterministic repo-map regeneration, `git diff
  --check`, added-line privacy and Unicode/control scans, and isolated sdist/
  wheel build passed.
- No vendor API, credential, private row, performance value, purchase, review-
  thread reply/resolution, merge, brokerage, paper, or live behavior was
  accessed or performed.

## 2026-07-31 - PR 177 Fifth-Review Benchmark Routing Remediation

- Exact-head Codex review of `e5d72c2` completed with one P2: invalid primary
  factor-matched and secondary SPY comparisons had no unique route through the
  deterministic final-state tree.
- Made any required primary factor-matched comparison gap a campaign hard-
  validity failure and therefore `INVALID_DIAGNOSTIC`. Interval omission,
  filling, and false-economic-predicate treatment are forbidden.
- Kept a SPY-only comparison gap descriptive with no final-state effect while
  retaining its invalid output and missing-date count as required evidence.
- Added separate final-state fixtures for matched-universe and SPY gaps and
  reconciled the protocol, preregistration, handoff, decision log, changelog,
  and troubleshooting record.
- Focused project-structure validation passed 50 tests. The full suite passed
  3077 tests with two platform-conditional skips. Full Ruff, compileall, Skill
  audit, YAML and JSON parsing, deterministic repo-map regeneration, `git diff
  --check`, added-line privacy and Unicode/control scans, and isolated sdist/
  wheel build passed.
- No vendor API, credential, private row, performance value, purchase, review-
  thread reply/resolution, merge, brokerage, paper, or live behavior was
  accessed or performed.

## 2026-07-31 - PR 177 Fourth-Review And Persistent-Wait Remediation

- Exact-head Codex review of `6a7445f` completed with two new P2 findings:
  factor turnover lacked an exact predecessor after an outcome-invalid middle
  month, and the handoff still described the third-round commit/push as
  pending.
- Froze factor turnover to the immediately preceding scheduled frozen
  decision-time target regardless of later outcome validity. The outcome-
  invalid flag remains separate and cannot skip the predecessor back to the
  last outcome-valid month.
- Added a three-month mutation oracle whose middle target later becomes
  outcome-invalid. The required immediate-target path retains turnover 2.0;
  the forbidden last-outcome-valid path would report 0.0.
- Corrected the handoff to record committed/pushed/CI-passed head `6a7445f`
  and identify current-head CI plus review as the actual remaining gate.
- Replaced the review-monitor exhaustion rule with the owner's latest terminal
  condition: keep the task active through current-head review and every safe
  remediation until no actionable finding remains. The four-run critical
  owner-decision wait remains unchanged.
- Focused project-structure validation passed 49 tests. The full suite passed
  3076 tests with two platform-conditional skips. Full Ruff, compileall, Skill
  audit, YAML and JSON parsing, deterministic repo-map regeneration, `git diff
  --check`, added-line privacy and Unicode/control scans, and isolated sdist/
  wheel build passed.
- No vendor API, credential, private row, performance value, purchase, review-
  thread reply/resolution, merge, brokerage, paper, or live behavior was
  accessed or performed.

## 2026-07-31 - PR 177 Third-Review Protocol Remediation

- Deleted the prior bounded PR review monitor as soon as the new findings were
  confirmed. The former temporary worktree had disappeared while its Git
  metadata remained prunable, so a fresh isolated worktree was recreated at
  `4d832c7` without editing or cleaning the stale dirty root checkout.
- Thread-aware GitHub inspection confirmed two new current P2 findings: the
  bundle inventory was not bound to the frozen 14-trial JSON, and final-state
  robustness did not freeze its Rank IC sample or year denominator.
- Added an exact byte/hash/semantic relation from bundle
  `trial_inventory.json` to the committed frozen inventory. A mutation oracle
  changes one cost field and proves the detached hash no longer matches.
- Froze final-state yearly and leave-one-year-out Rank IC robustness to the
  primary common complete-case monthly table. Required years are derived from
  the outcome-independent bounded evaluation schedule, grouped by signal year,
  all remain in the yearly fraction denominator, and are each omitted exactly
  once. Missing-year, exact-zero, and empty-after-omission cases fail
  robustness.
- Added a discriminating fixture where common-case robustness produces
  `POSITIVE_DIAGNOSTIC` while the forbidden factor-all-valid sample would
  produce `MIXED_DIAGNOSTIC`.
- Focused project-structure validation passed 48 tests. The full suite passed
  3075 tests with two platform-conditional skips. Full Ruff, compileall, Skill
  audit, YAML and JSON parsing, deterministic repo-map regeneration, `git diff
  --check`, added-line privacy and Unicode/control scans, and isolated sdist/
  wheel build passed.
- No vendor API, credential, private row, performance value, purchase, review-
  thread reply/resolution, merge, brokerage, paper, or live behavior was
  accessed or performed.

## 2026-07-29 - PR 177 Second-Review And Bounded-Wait Remediation

- Thread-aware GitHub inspection at `97425c0` confirmed three new current P2
  findings: `LOW_VOL_3M` used a Python half-open slice with only 62 returns;
  the strategy did not enumerate which invalid rebalances create a zero target;
  and the private evidence bundle required an unbound JSON preregistration
  instead of the exact frozen YAML bytes.
- Updated the protocol and machine-readable preregistration to use
  `[t-62:t+1]`, exactly 63 one-day returns ending at `t` from 64 price anchors.
- Limited zero-target construction to three decision-time states: fewer than
  100 eligible securities, fewer than 10 distinct finite factor values, or
  duplicate canonical listing-key bytes. Later missing outcomes for unselected
  securities may invalidate the factor-month or comparison but cannot mutate
  the frozen strategy target, create a liquidation, or change the cash path.
  Missing selected execution or held-return values invalidate the strategy
  trial without rewriting its target to zero.
- Replaced `preregistration.json` in the required bundle children with an exact
  byte-for-byte `eodhd_sp500_three_factor_diagnostic_v1.yaml` child whose
  SHA-256 must equal the detached protocol-freeze hash.
- Added deterministic off-by-one, decision-time trigger, future-missingness,
  cash-path, and tampered-hash oracles to the project-structure suite.
- Added the owner-directed `AGENTS.md` policy: safe actionable findings inside
  the authorized scope are fixed without a confirmation round; pending Codex
  review uses one five-minute thread schedule capped at eight runs; a critical
  owner decision uses one thirty-minute follow-up capped at four runs.
- Reconciled the controller, roadmap, handoff, decision log, and changelog.
  Draft PR #148 remains untouched but now overlaps `AGENTS.md` and must be
  rebased and compared before future use.
- Focused validation passed 46 project-structure tests. The full suite passed
  3073 tests with two platform-conditional skips. Full Ruff, compileall, Skill
  audit, YAML and trial-inventory parsing, deterministic repo-map regeneration,
  `git diff --check`, privacy and Unicode/control scans, and isolated sdist/
  wheel build passed.
- No vendor API, credential, private row, performance value, purchase, thread
  resolution, merge, brokerage, paper, or live behavior was accessed or
  performed.

## 2026-07-29 - EODHD Diagnostic Campaign Scope Reset

- Verified PR #176 merged at `6386c59` and exact merge-head CI run
  `30492542975` succeeded. The root checkout was stale and had 43 modified or
  untracked entries, so it was not switched, reset, cleaned, or used for PR 1.
  Work was isolated in a temporary linked worktree on
  `codex/eodhd-diagnostic-scope-reset` from exact `origin/main`.
- The clean protected-main baseline passed 3064 tests with two
  platform-conditional skips and compiled `src`, `tests`, `research`, and
  `lean`.
- Seven bounded read-only audits covered repository/PR state, EODHD
  license/entitlement, constituent and delisted coverage, field adjustment
  semantics, protected-main code capability, minimum statistical design, and
  adversarial survivorship/identity/publication risk. No credential, vendor
  API, private market-data row, expanded-data performance value, or purchase
  was accessed.
- The supplied owner prompt hashed to
  `deff30a98216f2e7fd3ea02a38fbaac263606d6d74f9838b529ab45010451959`;
  the supplied draft preregistration hashed to
  `830c125be53b31be2683af954ae333093765373f6f668b5ef3856d34d434a197`.
  The repository protocol records the reviewed corrections rather than
  pretending the draft placeholders were already frozen.
- Added the canonical Track A/Track B campaign contract, machine-readable
  preregistration, and exact 14-trial JSON inventory. The protocol freezes the
  three factors, higher-is-better directions, monthly after-close/next-close
  timing, execution-anchored common-calendar 21-return endpoint with
  signal-axis 22-row purge, continuous monthly-rebalanced strategy paths, zero
  embargo, 0/10/25-bps undivided-turnover costs, deterministic random-baseline
  seed derivation, exact common-complete-case six-month moving-block bootstrap,
  one-sided Holm family, diagnostic metrics, and allowed final states.
- Replaced the preregistration's open research-choice placeholders with exact
  values. Cutoff/data/calendar identity move to a blinded dataset-acceptance
  record; code/config/environment are linked after the runner merges in a
  detached pre-run binding. The protocol uses a detached hash and does not try
  to hash itself.
- Reconciled the roadmap, handoff, specification, and controller so R1I is
  complete, the 37-event work is optional `full_ledger_profile_v1`, Track A is
  unblocked without the formal runtime, and Track B becomes the bounded
  post-Track-A priority.
- Final validation passed 3065 tests with two platform-conditional skips, the
  38-test project-structure suite, Ruff, compilation, the Skill audit,
  standard-library YAML parsing, the exact 14-trial JSON inventory check,
  deterministic repo-map regeneration, diff checks, and added-content privacy
  and hidden-Unicode scans.
- An independent adversarial review identified and prompted correction of the
  execution-anchored label/purge boundary, the continuous strategy-return
  contract, bootstrap specification, deterministic baseline outputs, and
  license-gated public projection. The final read-only rereview found no
  actionable P1 or P2 issue.
- The later GitHub final review of PR #177 at `3df9a21` found two P1 and two P2
  issues that the local rereview missed: future-conditioned eligibility,
  subjective final-state assignment, unspecified listing-key bytes, and
  ambiguous cost composition. The remediation freezes a decision-time-only
  universe and mutation invariance, exact byte encoding with golden fixtures,
  all-in costs with hand-calculated fixtures, and an exhaustive ordered
  classification oracle covering every allowed state and boundary.
- Review-fix validation passed 42 focused project-structure tests and the full
  3069-test suite with two platform-conditional skips, plus Ruff, compilation,
  standard-library YAML parsing, exact 14-trial JSON validation, the Skill
  audit, deterministic repo-map regeneration, package sdist/wheel build,
  diff checks, and added-line privacy and Unicode/control scans.
- This change adds no data acquisition, factor calculation, strategy runtime,
  performance output, formal evidence, brokerage, order, paper, or live
  behavior.

## 2026-07-29 - Stage 4B-R1I Attempt Start Schema

- Started from protected `main` merge `b42b911` (PR #174) in the isolated
  `codex/ledger-attempt-start-schema` worktree. Exact merge-head CI run
  `30489691309` succeeded. The clean startup baseline passed 2838 tests with
  two platform-conditional skips, Ruff, compilation, exact-base status, and
  immutable R0-R7 hash inspection.
- A read-only dependency/risk graph over all 27 incomplete events selected
  `ATTEMPT_STARTED` as the unique smallest strict compute-path successor.
  Campaign amendment remains optional, protected-access intent remains an
  independent higher-risk capability root, and terminal/artifact/closure
  events remain downstream. The owner selected bundle `R1I-A`.
- Added a design-first R1I contract, an independent positive start fixture,
  and a separate immutable registry `0.9.0` artifact/digest under unchanged
  schema-language `0.2.0`. R1I promotes only `ATTEMPT_STARTED`, preserves
  R0-R7, and leaves the other 26 events
  `SCHEMA_INCOMPLETE_DIAGNOSTIC_ONLY`.
- The event binds exact attempt/trial/campaign/allocation identity, a complete
  external readiness record, separate current start authority, and one
  ledger-owned `cap_<32 lowercase hex>` one-shot execution-capability identity
  with complete private external record. Stateful rules require role
  independence, durable append plus atomic capability mint, exact lost-ack
  replay, exactly one start, and one successful atomic consumption before any
  executor begins.
- Added literal release, payload, namespace, scope, source, readiness,
  authority, capability, duplicate/unknown/private-field, incomplete-event,
  and unpublished-promotion oracles. Initial R1I-focused validation passed 225
  tests.
- This release adds no resolver, authority/currentness/capability service,
  append/storage backend, executor, terminal/artifact/access event, private
  data, research attempt, brokerage, order, paper, or live behavior.
- Final focused R0/R1/R1C/R1D/R1E/R1F/R1G/R1H/R1I registry and structure
  validation passed 2229 tests. The full suite passed 3064 tests with two
  platform-conditional wide-`longdouble` skips. Ruff, compileall for
  `src`/`tests`/`research`/`lean`, deterministic repo-map regeneration, and
  the Skill audit passed.
- No-isolation source/sdist/wheel validation reproduced byte-identical R0
  through R8 package resources and identical R1I digest,
  supported/incomplete partitions, default-R0 selection, and conformance
  outcomes. No dependency was installed or added. The check reused
  `build==1.5.0`, `setuptools==83.0.0`, `wheel==0.47.0`, and
  `packaging==26.2` from the existing project environment at
  `<home>/Documents/Codex/projects/equity-factor-research/.venv`;
  its purpose was package-resource parity, and it changed no dependency file
  or persistent environment. Build metadata and artifacts remained in an
  external temporary copy that was removed after validation.
- JSON parsing, exact immutable prior-release hashes, exact bounded v8-to-v9
  succession, privacy/credential, added-line hidden-Unicode/control-character,
  cleanup, and diff gates passed. Generated compile caches were removed. A
  self-adversarial read-only review corrected one ambiguous sentence so the
  contract now states the required allocation-then-validation-then-start
  ordering explicitly; it found no remaining actionable P1/P2 issue.
- Before final exact-head gates, protected `main` advanced to `26bc9a8` through
  one independent README-only change. The R1I branch rebased cleanly onto that
  exact protected base; no R1I file overlapped the intervening change.
- Post-rebase validation re-passed 2229 focused tests and the full 3064-test
  suite with the same two platform skips, plus Ruff, compileall, deterministic
  repo-map, Skill audit, added-line Unicode/control, cleanup, and diff checks.
  The rebased `src` tree and `pyproject.toml` object IDs remained exactly
  `e3308a5` and `044f02b`, identical to the already package-validated R1I head,
  so the no-isolation source/sdist/wheel evidence was not invalidated or
  needlessly rebuilt.

## 2026-07-29 - Stage 4B-R1H Attempt Allocation Schema

- Started from protected `main` merge `520ed65` (PR #173) in the isolated
  `codex/ledger-attempt-allocation-schema` worktree. Exact merge-head CI run
  `30485940985` succeeded. The clean startup baseline passed 2496 tests with
  two platform-conditional skips, Ruff, compilation, exact-base status, and
  immutable R0-R6 hash inspection.
- A read-only dependency/risk graph over all 28 incomplete events selected
  `ATTEMPT_ALLOCATED` as the smallest strict prerequisite before attempt
  start, protected access, terminal evidence, and artifact disposition. The
  owner selected bundle `R1H-A`.
- Added a design-first R1H contract, independent first-attempt and retry
  fixtures, and a separate immutable registry `0.8.0` artifact/digest under
  unchanged schema-language `0.2.0`. R1H promotes only
  `ATTEMPT_ALLOCATED`, preserves R0-R6, and leaves the other 27 events
  `SCHEMA_INCOMPLETE_DIAGNOSTIC_ONLY`.
- The event uses exact attempt identity and singleton campaign scope; binds
  earlier trial allocation and initial inventory seal; pins a complete
  external attempt plan, independent acceptance, current allocation-actor
  authority, and expected-output digest; and uses closed first/retry branches
  with policy-bounded monotonic ordinals.
- Added literal release, payload, namespace, scope, source, authority,
  acceptance, relation, ordinal, duplicate/unknown-field, incomplete-event,
  and unpublished-promotion oracles. Initial focused R1H validation passed
  341 tests after advancing the older R1 compatibility test to accept
  published `0.8.0` while retaining rejection of unknown future `0.9.0`.
- This release adds no resolver, authority/currentness runtime, append/storage
  backend, attempt start/execution, protected access, artifact production,
  private data, research trial, brokerage, order, paper, or live behavior.
- Final focused R0/R1/R1C/R1D/R1E/R1F/R1G/R1H registry and structure
  validation passed 2003 tests. The full suite passed 2838 tests with two
  platform-conditional wide-`longdouble` skips. Ruff, compileall for
  `src`/`tests`/`research`/`lean`, deterministic repo-map regeneration, and
  the Skill audit passed.
- No-isolation source/sdist/wheel validation reproduced byte-identical R0
  through R7 package resources and identical R1H digest, supported/incomplete
  partitions, default-R0 selection, and conformance outcomes. No dependency
  was installed or added. The check reused `build==1.5.0`,
  `setuptools==83.0.0`, `wheel==0.47.0`, and `packaging==26.2` from the
  existing project environment at
  `<home>/Documents/Codex/projects/equity-factor-research/.venv`;
  its purpose was package-resource parity, and it changed no dependency file
  or persistent environment. Build metadata and artifacts remained in an
  external temporary copy.
- JSON parsing, exact immutable prior-release hashes, exact bounded v7-to-v8
  succession, privacy/credential, hidden-Unicode/control-character, cleanup,
  and diff gates passed. Generated compile caches were removed. A
  self-adversarial read-only review corrected one stale handoff claim that
  still called completed local gates pending and one roadmap list-grammar
  defect; it found no remaining actionable P1/P2 issue.

## 2026-07-29 - Stage 4B-R1G Initial Campaign Inventory Seal Schema

- Started from protected `main` merge `d9ac67e` (PR #172) in the isolated
  `codex/ledger-campaign-inventory-seal-schema` worktree. Exact merge-head CI
  run `30482706983` succeeded. The clean startup baseline passed 2198 tests
  with two platform-conditional skips, Ruff, compilation, exact-base status,
  and immutable R0-R5 hash inspection.
- A read-only dependency/risk graph over all 29 incomplete events selected
  `CAMPAIGN_INVENTORY_SEALED` as the unique smallest prerequisite after trial
  allocation and before attempt allocation or protected-access intent. The
  owner selected bundle `R1G-A`.
- Added a design-first R1G contract, independent standard-count and
  maximum-count fixtures, and a separate immutable registry `0.7.0`
  artifact/digest under unchanged schema-language `0.2.0`. R1G promotes only
  `CAMPAIGN_INVENTORY_SEALED`, preserves R0-R5, and leaves the other 28 events
  `SCHEMA_INCOMPLETE_DIAGNOSTIC_ONLY`.
- The event pins exact campaign allocation, a complete external canonical
  inventory record, separate independent acceptance, seal-actor authority,
  singleton scope, a 4096-trial schema/review bound, and the exact
  nonrecursive pre-seal head. Local constraints enforce campaign membership,
  nested ledger equality, and previous-hash equality; all-and-only
  completeness, retrieval, role independence, currentness,
  predecessor/sequence truth, unique seal, and atomic append remain stateful
  fail-closed requirements.
- Added literal release, payload, campaign/scope, authority, acceptance,
  count, pre-seal, duplicate/unknown-field, incomplete-event, and
  unpublished-promotion oracles. Initial focused registry validation passed
  after advancing the older R1 compatibility test from published `0.6.0` to
  published `0.7.0` while retaining rejection of unknown future `0.8.0`.
- This release adds no resolver, authority/currentness runtime, append/storage
  backend, campaign seal operation, trial execution, attempt, protected
  access, private data, brokerage, order, paper, or live behavior.
- Final focused R0/R1/R1C/R1D/R1E/R1F/R1G registry and structure validation
  passed 1661 tests. The full suite passed 2496 tests with two
  platform-conditional wide-`longdouble` skips. Ruff, compileall for
  `src`/`tests`/`research`/`lean`, whitespace validation, deterministic
  repo-map regeneration, and the Skill audit passed.
- No-isolation source/sdist/wheel validation reproduced byte-identical R0
  through R6 package resources and identical R1G digest, supported/incomplete
  partitions, and conformance outcomes. No dependency was installed or added.
  The check reused `build==1.5.0`, `setuptools==83.0.0`, `wheel==0.47.0`, and
  `packaging==26.2` from the existing project environment at
  `<home>/Documents/Codex/projects/equity-factor-research/.venv`;
  its purpose was package-resource parity, and it changed no dependency file
  or persistent environment. Generated egg-info was removed and temporary
  package artifacts remained outside the repository.
- JSON parsing, exact immutable prior-release hashes, exact bounded
  v6-to-v7 succession, privacy/path/hidden-Unicode/control-character,
  cleanup, and diff gates passed. Self-adversarial read-only review corrected
  two documentation-currentness mismatches, documented the closed-enum
  encoding of the finite count bound, and found no remaining actionable P1/P2
  issue.

## 2026-07-29 - Stage 4B-R1F Semantic Trial Allocation Schema

- Started from protected `main` merge `814bf02` (PR #171) in the isolated
  `codex/ledger-trial-allocation-schema` worktree. Exact merge-head CI run
  `30478870434` succeeded. The clean startup baseline passed 1760 tests with
  two platform-conditional skips, Ruff, compilation, exact-base status, and
  immutable R0/R1/R2/R3/R4 hash checks.
- The owner selected bundle `R1F-A`, freezing
  `trl_<32 lowercase hex>`, singleton campaign scope, exact earlier
  campaign/experiment/family/sample evidence, a complete canonical external
  trial definition with separate acceptance/publication/actor-authority
  records, closed relation and code-identity unions, and fail-closed
  parent/currentness/independence/uniqueness/order rules.
- Added a design-first R1F contract, independent clean-original and
  dirty-rerun fixtures, literal child/clone cases, and a separate immutable
  registry `0.6.0` artifact/digest under unchanged schema-language `0.2.0`.
  R1F promotes only `TRIAL_ALLOCATED`, preserves R0/R1/R2/R3/R4, and leaves
  the other 29 events `SCHEMA_INCOMPLETE_DIAGNOSTIC_ONLY`.
- Added literal release, payload, namespace, scope, parent, definition,
  acceptance, projection, authority, relation, code-identity,
  duplicate/unknown-field, incomplete-event, and unpublished-promotion
  oracles. The initial focused R1F/R1 registry run passed 525 tests before
  canonical-document structure tests were added.
- This release adds no resolver, authority/currentness runtime, append/storage
  backend, private data, research trial, execution attempt, protected access,
  brokerage, order, paper, or live behavior.
- Final focused R0/R1/R1C/R1D/R1E/R1F registry and structure validation passed
  1363 tests. The full suite passed 2198 tests with two
  platform-conditional wide-`longdouble` skips. Ruff, compileall for
  `src`/`tests`/`research`/`lean`, and whitespace validation passed.
- No-isolation source/sdist/wheel validation reproduced byte-identical R0,
  R1, R2, R3, R4, and R5 package resources and identical registry digests,
  supported sets, and conformance outcomes. No dependency was installed or
  added. The check reused `build==1.5.0`, `setuptools==83.0.0`,
  `wheel==0.47.0`, and `packaging==26.2` from the existing project
  environment at
  `<home>/Documents/Codex/projects/equity-factor-research/.venv`;
  its purpose was package-resource parity, and it changed no dependency file
  or persistent environment. Generated egg-info was removed and temporary
  package artifacts remained outside the repository.
- Deterministic repo-map regeneration, Skill audit, JSON parsing, immutable
  prior-release hashes, exact bounded v5-to-v6 succession,
  privacy/path/hidden-Unicode/control-character, cleanup, and diff gates
  passed. A self-adversarial read-only review separated shape-valid
  self-source syntax from the mandatory stateful pre-append rejection and
  found no remaining actionable P1/P2 issue.

## 2026-07-29 - Stage 4B-R1E Binding Schemas

- Started from protected `main` merge `8d02e5a` (PR #170) in the isolated
  `codex/ledger-campaign-entity-stage3-reference-bindings` worktree. Exact
  merge-head CI run `30475306672` succeeded. The clean startup baseline passed
  1404 tests with two platform-conditional skips, Ruff, compilation,
  exact-base status, and immutable R0/R1/R2/R3 hash checks.
- The owner selected bundle `R1E-A`, freezing closed trial-family/sample and
  local-registration/external-reference campaign-binding branches, singleton
  campaign scope, exact source event ID/hash, one campaign-scoped external
  Stage 3 sample-origin event, stable cross-campaign external sample identity,
  and fail-closed prior-allocation/source/currentness/path/anti-reset rules.
- Added a design-first R1E contract, four independent positive fixtures, and a
  separate immutable registry `0.5.0` artifact/digest under unchanged
  schema-language `0.2.0`. R1E promotes only `CAMPAIGN_ENTITY_BOUND` and
  `STAGE3_SAMPLE_REFERENCE_BOUND`, preserves R0/R1/R2/R3, and leaves the other
  30 events `SCHEMA_INCOMPLETE_DIAGNOSTIC_ONLY`.
- Added literal release, outer/nested-union, field, namespace,
  singleton-scope, source-reference, authority, acceptance, privacy,
  duplicate/unknown-field, incomplete-event, and unpublished-promotion
  oracles. The initial focused R1E registry run passed 336 tests before
  canonical-document structure tests were added.
- This release adds no source resolver, external retrieval,
  authority/currentness runtime, append/storage backend, private data,
  research trial, protected access, brokerage, order, paper, or live behavior.
- Final focused registry/structure validation passed 925 tests. The full suite
  passed 1760 tests with two platform-conditional wide-`longdouble` skips.
  Ruff and compileall for `src`/`tests`/`research`/`lean` passed.
- No-isolation source/sdist/wheel validation reproduced byte-identical R0, R1,
  R2, R3, and R4 package resources and identical `0.5.0` conformance
  outcomes. No dependency was installed or added. The check reused
  `build==1.5.0`, `setuptools==83.0.0`, `wheel==0.47.0`, and
  `packaging==26.2` from the existing project environment at
  `<home>/Documents/Codex/projects/equity-factor-research/.venv`;
  its purpose was package-resource parity, and it changed no dependency file
  or persistent environment. Generated egg-info was removed and temporary
  package artifacts remained outside the repository.
- Deterministic repo-map regeneration, Skill audit, JSON parsing, immutable
  prior-release hashes, v4-to-v5 mechanical succession, privacy/path,
  hidden-Unicode/control-character, cleanup, and diff gates passed. A final
  self-adversarial read-only review tightened literal duplicate-envelope
  killing evidence and found no remaining actionable P1/P2 issue. It verified
  that the v4-to-v5 registry delta is limited to release metadata, two closed
  event schemas, and five conformance vectors; that the Stage 3 tuple and
  binding envelopes exactly inherit R1D; and that no runtime, private-data, or
  research behavior entered the release.

## 2026-07-29 - Stage 4B-R1D Local Sample Registration Schema

- Started from protected `main` merge `68a4c4f` (PR #169) in the isolated
  `codex/ledger-sample-registration-schema` worktree. Exact merge-head CI run
  `30471505290` succeeded. The clean startup baseline passed 1171 tests with
  two platform-conditional skips, Ruff, compilation, exact base/status, and
  immutable R0/R1/R2 hash checks.
- The owner selected bundle `R1D-A`, freezing
  `smp_<32 lowercase hex>`, exact external Stage 3 sample-record authority,
  separate acceptance and publication approval, reviewer independence,
  mutually exclusive local/global/external paths, stable lineage identity,
  monotonic single-current generations, anti-reset/overlap rules, private
  complete records, allowlisted public projections, and the shared
  32-campaign direct-scope maximum.
- Added a design-first R1D contract and separate immutable registry `0.4.0`
  artifact/digest under unchanged schema-language `0.2.0`. R1D promotes only
  `SAMPLE_REGISTERED`, preserves R0/R1/R2, and leaves the other 32 events
  `SCHEMA_INCOMPLETE_DIAGNOSTIC_ONLY`.
- Added independent global/direct fixtures and literal release, payload,
  namespace, scope, public-ID, version/generation, digest, authority,
  acceptance, privacy, duplicate/unknown-field, incomplete-event, and
  unpublished-promotion oracles. The initial focused R1D registry run passed
  232 tests before canonical-document structure tests were added.
- Final focused R0/R1/R1C/R1D registry and structure validation passed 569
  tests. The full suite passed 1404 tests with two platform-conditional
  wide-`longdouble` skips. Ruff and compileall for
  `src`/`tests`/`research`/`lean` passed.
- No-isolation source/sdist/wheel validation reproduced byte-identical R0, R1,
  R2, and R3 package resources and identical `0.4.0` conformance outcomes.
  No dependency was installed or added. The check reused
  `build==1.5.0`, `setuptools==83.0.0`, `wheel==0.47.0`, and
  `packaging==26.2` from the existing project environment at
  `<home>/Documents/Codex/projects/equity-factor-research/.venv`;
  its purpose was package-resource parity, and it changed no dependency file
  or persistent environment. Generated egg-info and temporary package
  artifacts were removed or kept outside the repository.
- Deterministic repo-map regeneration, Skill audit, JSON parsing, immutable
  registry hashes, privacy/path, hidden-Unicode/control-character, cleanup,
  and diff gates passed. A final self-adversarial read-only review verified
  that the v3-to-v4 registry delta is limited to release metadata, `sample_id`,
  `SAMPLE_REGISTERED`, and its vectors; it found no actionable P1/P2.
- This release adds no external retrieval, acceptance/publication-currentness
  runtime, binding event, append/storage backend, private data, research trial,
  protected access, brokerage, order, paper, or live behavior. Final full,
  package, privacy, and review evidence is recorded above without claiming
  external authority enforcement or formal sample use.

## 2026-07-28 - Stage 4B-R1C Trial-Family Registration Schema

- Started from protected `main` merge `a6f7d43` (PR #167) in the isolated
  `codex/ledger-trial-family-registration-schema` worktree. Exact merge-head CI
  run `30424903896` succeeded. The clean startup baseline passed 1002 tests
  with two platform-conditional skips, Ruff, compilation, exact base/status,
  and immutable R0/R1 hash checks.
- While the first R1C head was being published, independent thin-router PR
  #168 advanced protected `main` to `4ac5adb`. R1C overlapped only the generated
  repo map, its generator, and structure tests. The R1C commit was normally
  rebased without conflict, both scopes were verified present, the repo map was
  regenerated, and every local gate was rerun before the remote head update.
- The owner selected bundle `R1C-A`, freezing
  `fam_<32 lowercase hex>`, an exact retrievable external family-definition
  authority tuple, separate acceptance with reviewer independence, stable
  global family identity, monotonic current generations, anti-reset rules,
  closed `supersedes`/`depends_on` relations, and a common direct-scope maximum
  of 32.
- Added a design-first R1C contract and a separate immutable registry `0.3.0`
  artifact/digest under unchanged schema-language `0.2.0`. R1C promotes only
  `TRIAL_FAMILY_REGISTERED`, preserving R0/R1 and leaving the other 33 events
  `SCHEMA_INCOMPLETE_DIAGNOSTIC_ONLY`.
- Added independent global/direct fixtures and literal release, payload,
  namespace, scope, public-ID, version/generation, digest, literal-version,
  duplicate/unknown-field, incomplete-event, and unpublished-promotion
  oracles. The final rebased focused registry/structure run passed 336 tests.
- Final rebased full validation passed 1171 tests with two platform-conditional
  wide-`longdouble` skips, plus Ruff and compileall for
  `src`/`tests`/`research`/`lean`.
- No-isolation source/sdist/wheel validation reproduced byte-identical R0, R1,
  and R2 package resources and identical conformance outcomes. No dependency
  was installed or added. The check reused `build==1.5.0`,
  `setuptools==83.0.0`, `wheel==0.47.0`, and `packaging==26.2` from the
  existing project environment at
  `<home>/Documents/Codex/projects/equity-factor-research/.venv`;
  its purpose was package-resource parity, and it changed no dependency file or
  persistent environment. Generated egg-info and temporary package artifacts
  were removed.
- This release adds no external retrieval, acceptance/currentness runtime,
  append/storage backend, private data, research trial, protected access,
  brokerage, order, paper, or live behavior. Final privacy/determinism/review
  evidence will be appended only after those gates have actually completed.
- Self-adversarial review caught one methodology drift before commit: the draft
  had strengthened strictly monotonic acceptance generations to mandatory
  `+1` steps while weakening exactly-one-current to at-most-one-current. The
  contract, decision log, handoff, and literal oracle were corrected to the
  owner-selected rule: strictly increasing generations and exactly one current
  accepted generation for registration and later formal use.
- The same review removed two further unauthorized extrapolations: the direct
  campaign-scope maximum 32 is not reused as a `depends_on` graph bound, whose
  finite maximum belongs to the digest-pinned external authority schema; and
  currentness uses the selected explicit supersession rule without inventing a
  separate revocation mechanism.

## 2026-07-28 - Stage 4B-R1B Campaign/Experiment Allocation Schemas

- Started from protected `main` merge `9cf5325` (PR #166) in the isolated
  `codex/ledger-campaign-experiment-allocation-schemas` worktree. Exact
  merge-head CI run `30377401789` succeeded. The clean startup baseline passed
  913 tests with two platform-conditional skips, Ruff, compilation, and exact
  base/status checks.
- The owner selected namespace option `E1`, making
  `exp_<32 lowercase hex>` the sole authority for `experiment_id` syntax.
  Existing helpers, narrative examples, and rejected fixtures were not used as
  authority.
- Added a separate immutable registry `0.2.0` artifact and digest while
  retaining the R0 JSON, sidecar, default loader, canonical digest, and
  validation behavior. Explicit release selection is required for R1.
- R1 supports exactly `LEDGER_EPOCH_CREATED`, reservation-only
  `CAMPAIGN_ALLOCATED`, and reservation-only `EXPERIMENT_ALLOCATED`; the other
  34 event types remain `SCHEMA_INCOMPLETE_DIAGNOSTIC_ONLY`.
- Added the closed schema-language `0.2.0` implementations for
  `tagged_union`, `array_contains_path`, and `safe_public_id`. Independent
  fixtures and literal tests cover both promoted schemas, namespace and scope
  attacks, missing/unknown/null/type failures, duplicate raw properties,
  arbitrary unpublished promotion, union branches, public-ID boundaries, and
  path/schema compatibility.
- Final exact-head review found one P2 malformed-registry recursion path. The
  fix propagates visited named-type state through every constraint-path schema
  wrapper/branch and adds an exact nullable-cycle regression oracle.
- Post-fix validation passed 167 focused registry/structure tests and 1002 full
  tests with two platform-conditional skips, plus Ruff, compilation,
  deterministic repo-map, Skill audit, source/sdist/wheel R0/R1 package
  parity, privacy/Unicode/control-character, cleanup, and diff gates.
- No dependency was installed or added. The no-isolation package build reused
  `build==1.5.0`, `setuptools==83.0.0`, `wheel==0.47.0`, and
  `packaging==26.2` from the existing project environment at
  `<home>/Documents/Codex/projects/equity-factor-research/.venv`.
  Their purpose was package-resource parity validation; they changed no
  dependency declaration or tracked repository file. Generated ignored
  egg-info metadata was removed after validation.
- No private data, research result, campaign, trial, attempt, protected access,
  append/storage runtime, brokerage, order, paper, or live behavior was
  introduced.

## 2026-07-28 - Stage 4B-R1A Allocation/Registration Architecture

- Started from protected `main` merge `4c874eb` (PR #165) in the isolated
  `codex/ledger-allocation-registration-schemas` worktree. The clean starting
  baseline had 912 passing tests and two platform-conditional skips; Ruff,
  compilation, and exact merge-head GitHub CI were successful.
- Six non-overlapping read-only audits covered campaign/experiment allocation,
  family/sample registration, binding and external references, schema-language
  evolution, independent vectors, and adversarial evidence/privacy risks. They
  made no edits, installed no dependency, accessed no private data, and ran no
  research or GitHub mutation.
- The audits agreed that none of the six events could be promoted safely from
  narrative fields or non-append test helpers. The owner selected architecture
  A: immutable R0 plus a separately versioned minimal R1 path.
- Added a design-only R1A contract that retains the 37-event vocabulary,
  freezes reservation-only campaign/experiment allocation, entity subjects,
  explicit campaign scope, prior allocation for every shared direct-scope
  campaign, closed schema-language additions, and future family-definition
  and Stage 3 sample reference-authority requirements. No concrete family or
  Stage 3 sample authority is accepted.
- R1A intentionally does not modify packaged registry JSON, digest sidecars, or
  validator code. Epoch remains the sole supported event; the other 36 remain
  fail-closed. Trial, attempt, protected-access, dependency, backend,
  private-data, and trading impacts remain zero.
- Three independent post-edit reviews initially found no P1 implementation
  defect but identified incomplete byte guards, under-specified registry
  succession and DSL evidence, overstated authority completion, and two
  owner-choice leaks: unaccepted non-campaign ID prefixes and an unselected
  family-review architecture. The integration owner pinned raw R0 bytes and
  exact tables/lists, made every registry release immutable, required complete
  DSL `0.2.0` meta-tests, deferred the owner choices, and clarified Stage 3
  decision currentness at trial, attempt, and access boundaries. All three
  read-only re-reviews then reported zero actionable P1/P2.
- Final validation passed 78 focused structure/R0-registry tests and the full
  913-test suite with two platform-conditional skips. Ruff, compilation,
  deterministic repo-map generation, Skill audit, raw/package resource
  parity, Unicode/privacy, cleanup, and diff checks passed.
- The no-isolation sdist/wheel build reused, without installing,
  `build==1.5.0`, `setuptools==83.0.0`, `wheel==0.47.0`, and
  `packaging==26.2` from
  `<home>/Documents/Codex/projects/equity-factor-research/.venv`.
  Both artifacts reproduced raw R0 JSON SHA-256
  `4b78c36647621deaec15114558d827c17dae2bfa29918f4cbf2ceb2aa6b6e6d9`
  and sidecar SHA-256
  `dc870da2958a107998d3939350edb20d3a9185e13a4edb48664befcb89e79d51`.
  Temporary build outputs were removed; no dependency declaration, lock file,
  project environment, or persistent environment changed.

## 2026-07-28 - Stage 4B-R0 Ledger Schema Registry Foundation

- Started from protected `main` merge `27f0497` (PR #164) in the isolated
  `codex/experiment-trial-ledger-schema-registry` worktree. The clean starting
  baseline had 863 passing tests and two platform-conditional skips.
- Six non-overlapping read-only audits covered canonical state, all 37 event
  semantics, registry format/dependencies, deterministic vectors, adversarial
  schema risks, and owner-architecture boundaries. They did not edit files,
  access GitHub/private data, install dependencies, or run research.
- The audits agreed that only the common envelope and
  `LEDGER_EPOCH_CREATED` are exact enough to validate. Promoting synthetic
  checkpoint facts, the rejected trial stub, generic objects, or free strings
  would launder incomplete semantics into false schema coverage.
- Added a separate standard-library `ledger` namespace with a packaged,
  self-contained ASCII canonical JSON registry. Its closed meta-contract
  validates the exact 37-event vocabulary, unique version/event keys, disjoint
  supported/incomplete partitions, schema nodes, type references, local
  constraints, and digest-bound vectors.
- Added duplicate-aware raw JSON parsing before mapping, I-JSON safe-integer
  enforcement, deterministic canonical registry bytes and external SHA-256
  verification, exact epoch validation, and fail-closed rejection of every
  incomplete or unknown event before action.
- The registry remains `SCHEMA_INCOMPLETE_DIAGNOSTIC_ONLY`: epoch is the sole
  `FROZEN_SUPPORTED` event and the other 36 event types are explicitly
  incomplete. No append, storage, lifecycle, access, closure, checkpoint,
  review, promotion, private-data, or trading behavior was added.
- Added a dedicated registry test module with an independent literal
  37-event oracle, fixed digest, reorder/mutation checks, duplicate-key raw
  vectors, meta-contract attacks, non-I-JSON number attacks, and epoch
  missing/unknown/null/type/timing/scope/subject failures. Independent
  post-edit reviewers then identified an unpublished-registry authority
  bypass, an unhandled oversized-integer parser exception, a canonical
  int/string object-key alias, a chronology error, and one confounded
  ledger-ID-prefix test. The integration owner bound event execution to the
  packaged sidecar, made integer/key failures stable, added direct killing
  attacks, corrected the dates, and isolated the ID-prefix mutation.
- Final focused validation passed 49 registry tests and 28 structure tests.
  The full suite passed 912 tests with two platform-conditional skips; Ruff,
  compilation, deterministic repo-map generation, package-resource inspection,
  Unicode/privacy, cleanup, and diff checks passed. Independent security and
  evidence and documentation/package re-reviews reported no remaining
  actionable P1/P2.
- No project dependency was installed or added. Validation reused the existing
  project environment. The final PEP 517 build installed
  `setuptools==83.0.0`, `wheel==0.47.0`, and transitive `packaging==26.2` only
  inside automatically removed `build-env-*` directories under the operating
  system temporary directory; the first sandboxed attempt failed DNS and the
  identical approved-network retry succeeded. No dependency declaration, lock
  file, project environment, or persistent environment changed.

## 2026-07-27 - Experiment And Trial Ledger Contract

- Started from protected `main` merge `a6c147e` (PR #163) in the isolated
  `codex/experiment-trial-ledger-contract` worktree. The clean starting baseline
  had 854 passing tests, two platform-conditional skips, successful
  compilation, and successful exact merge-head GitHub CI.
- Eight non-overlapping read-only audits covered legacy writers/callers,
  identity/lifecycle semantics, storage/atomicity, protected access,
  canonical-document conformance, adversarial program risks, and deterministic
  failure tests. No audit edited files, opened private data or performance
  values, ran a research campaign, or added a dependency.
- The audits agreed that current schema-v1 logs are overwrite-capable
  post-success sidecars, not an append-only all-trial ledger. Failed-before-
  write, abandoned, retried, or overwritten history cannot be proven complete.
- Added a backend-neutral Stage 4a contract that separates semantic trials from
  execution attempts; freezes allocation-before-action, campaign inventory,
  lifecycle, artifact, protected-access, canonical-event, chain/checkpoint,
  review/promotion, and private/public projection semantics; and defines
  deterministic `LEDGER-001` through `LEDGER-015` later-runtime cases.
- Added a tiny synthetic event fixture with exact canonical UTF-8, SHA-256,
  source-key reorder invariance, and identity-mutation vectors. The fixture and
  documentation assertions are contract evidence, not a production serializer
  or append-only implementation.
- Four independent post-edit reviewers found that the first draft
  self-invalidated review decisions through its global-head rule, allowed
  result-informed reseal/promotion, omitted the exact idempotency-request
  preimage, left access capability/classification/public-projection behavior
  ambiguous, and prematurely called the unmerged contract accepted. The
  integration owner, not the reviewers, fixed those findings.
- The revised contract uses a nonrecursive campaign-scoped pre-freeze evidence
  projection plus separately anchored freeze event; forbids same-sample
  result-informed promotion; freezes exact request/event preimages and hashes;
  makes capability consumption plus access-start one atomic pre-open barrier;
  defines an explicit atomic-interval exposure transition graph; and freezes an
  exact safe public projection schema. Final targeted re-reviews from all four
  reviewers reported no remaining actionable P1/P2.
- The first stable-head GitHub review then identified one P2 omitted case:
  complete `SOME` observation under a frozen design-purpose access had no
  deterministic classification absent separately confirmed influence. A
  separate fixer mapped that case directly to `development` and added the
  corresponding `LEDGER-015` conformance assertion; a separate reviewer
  rechecked the narrow fix before the head was republished.
- The fixed-head re-review identified a second P2: the original canonical
  `TRIAL_ALLOCATED` vector incorrectly occupied sequence zero with no parent
  chain. A separate fixer replaced the positive vector with a valid
  sequence-zero `LEDGER_EPOCH_CREATED`, retained the orphan trial as rejection
  evidence, and added test-only exact parent-order checks. A separate reviewer
  independently recomputed the request/event hashes and found no remaining
  actionable P1/P2 in the narrow fix.
- The next current-head review identified two further P2s: the documented
  global-family/sample registration and campaign-binding alternatives did not
  agree on one legal parent order, and the contract claimed exact payload
  schemas for the whole event vocabulary without freezing those schemas. A
  separate fixer made campaign allocation and ledger-global registration
  independent siblings in one exact partial order, defined direct,
  ledger-global-plus-binding, and accepted external Stage 3 sample-reference
  paths, closed the vocabulary at 37 event types, and narrowed exact Stage 4a
  payload schemas to `LEDGER_EPOCH_CREATED` and `TRIAL_ALLOCATED` plus the
  common identity envelope. Full Stage 4b conformance now requires a separately
  reviewed complete machine-readable payload-schema registry; an incomplete
  prototype remains `SCHEMA_INCOMPLETE_DIAGNOSTIC_ONLY`.
- Independent pre-publication re-review then found three documentation-fact
  P2s: mixed path fields were not rejected, tests imposed an undocumented
  registration-before-campaign total order, and direct shared-campaign scope
  was rejected despite the contract allowing it. The separate fixer added
  exact per-path key sets and source bindings, validated both global sibling
  interleavings, and required direct scopes to be sorted, unique, and contain
  the applicable campaign. Compact positive and negative vectors cover mixed
  paths, identities, campaigns, source event IDs/hashes, external references,
  scope membership/order/uniqueness, and both legal interleavings. The
  canonical and integrity reviewers independently reran focused validation and
  reported no remaining actionable P1/P2.
- The next current-head GitHub review found one timestamp P2: the
  documentation-fact validator accepted impossible numeric calendar/time
  ranges while rejecting every normalized nonzero fractional second allowed by
  the inherited `pit_canonical_json_v1` RFC 3339 profile. A separate fixer
  replaced the whole-second regular expression with exact ASCII UTC syntax,
  proleptic-Gregorian month/day and year-zero leap rules, ordinary time ranges,
  normalized arbitrary-precision fractions, and bounded structural
  leap-second handling at UTC June/December month ends. Primary RFC 3339
  verification and independent re-review exposed and closed the initial
  all-leap-second rejection plus year-zero and fractional-leap coverage gaps.
  Positive vectors now include leap day, year `0000`, a known RFC leap second,
  and long fractional precision; negative vectors cover invalid dates/times,
  misplaced leap seconds, zero/trailing-zero fractions, empty fractions, and
  noncanonical offsets. The golden fixture and its canonical bytes/hashes did
  not change, and the independent reviewer reported no remaining actionable
  P1/P2.
- The following current-head review found one P1 and one P2. The P1 showed that
  Stage 4a's supposedly exact `TRIAL_ALLOCATED` payload omitted many immutable
  bindings that the same contract requires, so an accepted event could not
  prove the trial configuration, code, data, environment, sample, timing,
  execution, and policy identity. The P2 showed that "every entity ID is
  globally unique" had been encoded as if a later lifecycle record could not
  reuse the already allocated entity as its subject, contradicting the
  lifecycle and supersession model.
- A separate read-only remediation audit rejected two unsafe shortcuts:
  inventing unreviewed trial fields merely to satisfy the narrative and
  weakening the required trial bindings to match the incomplete fixture. It
  recommended that Stage 4a freeze only the exact epoch payload, retain the
  full trial bindings as normative semantic requirements, and defer their
  field placement/types/nullability/unions/nested schemas to the complete
  Stage 4b registry. It also distinguished one-time logical-entity allocation
  from legal later typed references and from event/operation/sequence
  uniqueness.
- A different fixer applied that narrow remediation. The fixture now labels the
  trial object as `incomplete_trial_allocation_stub` and proves rejection both
  at sequence zero and after repairing sequence/previous-hash fields. The
  documentation validator accepts only the exact epoch event; trial-parent
  alternatives and entity allocation/reference/idempotency checks are
  explicitly non-append semantic facts. Exact operation replay adds no record,
  while second allocation, reference-before-allocation, wrong-type reference,
  changed-request replay, and event/sequence conflicts fail closed. The epoch
  canonical bytes and request/event hashes remain unchanged.
- The first independent post-remediation integrity review found one P2 in the
  documentation-fact helper: it treated input-list order as sufficient proof
  that an entity reference followed allocation, even when the reference's
  authoritative ledger sequence was earlier. A separate non-reviewing fixer
  retained the allocation sequence with the entity type, required every
  reference sequence to be strictly greater, and added a deterministic
  allocation-at-2/reference-at-1 rejection vector. The focused and full suites
  then passed.
- The next exact-head GitHub review found one genesis P1: sequence-zero
  `LEDGER_EPOCH_CREATED` already carried an `actor_id`, but the one-time entity
  allocation wording required every typed reference to follow an in-ledger
  allocation and the closed vocabulary had no prior actor-registration event.
  The golden epoch therefore could not satisfy its own authorization model.
- A separate read-only audit compared external-principal binding, atomic actor
  bootstrap, and a detached bootstrap fact. It selected external-principal
  binding because an actor allocated by its own epoch is circular and a
  detached fact is substitutable unless the epoch preimage binds it. That first
  candidate scoped one-time allocation to ledger-owned entities and attempted
  to bind registry, record, review, authority, scope, and validity evidence.
- Independent review of that first external-principal candidate found that its
  record, decision, reviewer-authority, and producer fields were all supplied
  by the caller and could be replaced together with freshly computed hashes.
  The same review demonstrated that string ordering of normalized RFC 3339
  timestamps misorders whole and fractional seconds, and that a later actor
  could switch to an internally consistent foreign registry or replay a stale
  snapshot. The candidate therefore did not pass current-remediation review.
- A second read-only audit proposed one acyclic, provider-agnostic trust graph:
  principal record -> authorization decision -> owner-pinned authority
  manifest -> producer intent -> trusted-adapter producer context -> operation
  request -> committed event. The manifest digest is fixed outside the request;
  the context binds the authenticated producer to the intent rather than the
  final request, avoiding a context/request hash cycle. Exact temporal checks
  parse arbitrary-precision fractional seconds rather than comparing strings.
  Concrete IdP, signature, key, adapter, rotation, revocation, and storage
  choices remain Stage 4b owner decisions.
- Independent canonical, integrity, and adversarial reviews rejected that
  second candidate. Fully rehashed vectors could admit malformed/private
  nested values, and a validation-time pin could not prove that the owner had
  activated it before the event or had not later revoked it. More
  fundamentally, the exact manifest/context DAG selected a material identity
  architecture while claiming those owner choices were deferred.
- The final narrow resolution retains the only invariant required to close the
  genesis-allocation contradiction: ledger allocation rules apply only to
  ledger-owned logical entities; the epoch atomically introduces `ledger_id`;
  and `actor_id` is external claimed attribution whose syntax is hash-bound but
  neither authenticated nor authorized. Authority-dependent behavior remains
  fail closed until a separately approved Stage 4b mechanism can preserve
  historical activation, replacement, and revocation evidence. The rejected
  trust-DAG candidate was not adopted.
- Independent canonical, integrity, and adversarial reviews found no remaining
  actionable P1/P2 in that narrow resolution. They separately confirmed the
  ledger-owned/external boundary, epoch genesis semantics, exact epoch payload
  rejection, actor grammar and hash sensitivity, unchanged golden hashes,
  absence of an adopted identity architecture, and the fail-closed Stage 4b
  authority gate. Two final wording-only clarifications were re-reviewed after
  they narrowed all remaining allocation/reference language to ledger-owned
  entities.
- Commit `2e65eee` carried that narrow remediation to PR #164. Exact-head
  GitHub CI run `30327521020` completed successfully before the single final
  review request. Review `4793622375` then found two P2s: the inventory seal's
  "current ledger checkpoint" was circular or ambiguous because the only
  defined checkpoint was created at later campaign closure, and the canonical
  handoff/roadmap still called the already completed commit/push steps pending.
- A separate non-reviewing fixer replaced that phrase with a semantic
  `campaign_inventory_preseal_head_v1` anchor. Its ledger ID and immediate
  predecessor sequence/hash are included in the seal request/event preimage;
  the anchor never names the seal itself. At one serialized atomic boundary,
  the implementation must compare the retained head and assign the seal
  sequence/envelope previous hash, so a concurrent winning append conflicts
  rather than silently rebasing. The v1 path forbids an empty-stream anchor,
  and the pre-seal anchor has no independent trust/retention role or checkpoint
  claim.
- The first independent integrity review of that fix found one P2 in its
  documentation-fact model: it did not bind the retained ledger ID or the seal
  envelope's actual previous hash, and it lacked a forward head-drift vector.
  The same separate fixer added typed retained-ledger/head checks, exact
  envelope previous-hash equality, and independent forward-drift, wrong-
  previous-hash, cross-ledger, epoch-empty, sequence/order, and atomicity
  negatives. This remains documentation-contract evidence; runtime
  compare-and-swap, replay, concurrency, and durability proof stay in Stage 4b.
- Integrity and adversarial re-reviews of the completed P2 fix reported no
  remaining actionable P1/P2. The final P2-remediation snapshot passed 22
  focused structure tests and the full 857-test suite with the same two
  platform-conditional wide-`longdouble` skips, Ruff, compilation of `src`,
  `research`, `tests`, and `lean`, sdist and wheel build, the Skill audit,
  three identical repo-map hashes across two regenerations, JSON parsing,
  privacy/path and hidden-Unicode scans, generated-artifact cleanup, and diff
  checks.
- Exact-head review `4793725387` on the later `30bbc82` snapshot found a P1
  because the independently retained checkpoint ended at the evidence freeze:
  closure, review, promotion/disposition, and adjudication remained a
  replaceable or deletable suffix. It also found a P2 because the timestamp
  fact validator accepted structurally plausible but historically unannounced
  leap seconds.
- A separate timestamp fixer narrowed ledger v1 to ordinary UTC seconds
  `00`-`59`, retained proleptic-Gregorian year `0000` and normalized
  arbitrary-precision nonzero fractions, and exercised both event timestamp
  fields. An independent reviewer found and closed one omitted greater-than-
  nanosecond positive vector. The existing epoch fixture and all four canonical
  hashes remained unchanged.
- Two independent checkpoint-design audits selected a separate exact,
  version-linked `campaign_adjudication_checkpoint_v1` rather than changing
  the evidence checkpoint into a phase union or selecting signatures. Any
  later same-campaign event makes the old generation non-current; an external
  monotonic latest/pending-generation authority is a fail-closed Stage 4b owner
  gate because a local old ledger/checkpoint cannot detect an entirely hidden
  successor.
- The first test-only adjudication model was rejected before commit after a
  scope reviewer found a 1,397-line pseudo-runtime and no independent literal
  hash oracle. A compact replacement split chain, schema, terminal binding,
  lineage, and currentness checks into short helpers and table-driven vectors.
  Subsequent independent adversarial reviews found and separate fixers closed:
  historical-generation coordinated rehash/reset, an unknown event used as a
  positive suffix, an opaque rather than recomputed evidence checkpoint, and a
  freeze-to-closure interval that admitted new same-campaign evidence.
- The final contract freezes exact canonical evidence and adjudication
  checkpoint preimages, hard-coded bytes/hashes, all-and-only scoped prefix,
  cutoff/freeze/reference relations, four flat trial/attempt counts with exact
  fixed-set evidence, one-to-one adjudication generations, terminal tail
  anchoring, and pending/currentness semantics. Full event payload/scope/set
  extraction, storage, provider, authorization, signatures, anti-rollback,
  concurrency, and recovery remain fail closed for Stage 4b owner decisions.
  Final independent integrity and scope reviewers reported no actionable
  P1/P2.
- One noncanonical validation attempt used `/opt/homebrew/bin/python3.14`
  (Python 3.14.6) with a Python 3.9 pytest-tool path and failed 33 tests because
  that interpreter had no SciPy. No dependency was installed. The canonical
  project interpreter `.venv/bin/python` (Python 3.12.13, SciPy 1.18.0) then
  passed 863 tests with the same two platform skips.
- Final validation of the evidence/adjudication checkpoint remediation passed
  seven focused contract tests, all 28 structure-contract tests, and the full
  863-test suite with the same two platform-conditional wide-`longdouble`
  skips. Ruff, compilation of `src`, `research`, `tests`, and `lean`, the Skill
  audit, JSON parsing, three identical repo-map hashes across two
  regenerations, privacy/path and hidden-Unicode scans, generated-artifact
  cleanup, and diff checks also passed. The first PEP 517 build attempt failed
  only because the sandbox could not resolve the package index; the identical
  approved-network retry built both artifacts. It installed
  `setuptools==83.0.0`, `wheel==0.47.0`, and `packaging==26.2` only in
  automatically removed disposable `build-env-*` directories under the
  operating-system temporary directory. No project environment, dependency
  declaration, lock file, tracked artifact, trial, or research result changed.
- Exact-head review `4794514495` on `094f00b` then found two test-contract P2s:
  the synthetic retained chain did not require its sole empty-scope epoch at
  sequence zero, and the terminal-bundle check admitted coherently rehashed
  duplicate review or promotion-decision events. A separate fixer required the
  exact genesis invariant and the all-and-only target-campaign
  closure/review/decision/adjudication projection while preserving
  other-campaign and genuinely global interleaving. Coherently rebuilt
  missing, replaced, moved, duplicate, and wrong-scope epoch vectors plus
  duplicate review/decision vectors now fail for those exact invariants. An
  independent integrity reviewer confirmed both fixes and found no actionable
  P1/P2.
- Final validation after those two P2 fixes again passed seven focused contract
  tests, all 28 structure-contract tests, and the full 863-test suite with the
  same two platform skips, plus Ruff, compilation, the Skill audit,
  deterministic repo-map regeneration, JSON, privacy/path, hidden-Unicode,
  artifact-cleanup, and diff gates. The PEP 517 rebuild again used only
  `setuptools==83.0.0`, `wheel==0.47.0`, and `packaging==26.2` in automatically
  removed disposable build environments; it changed no project environment,
  dependency declaration, lock file, tracked artifact, trial, or result.
- Reconciled Stage 3 acceptance and the Stage 4a/4b split in the specification,
  roadmap, handoff, repo-map generator, decision log, changelog, and
  documentation-contract tests. PR #148 remains an independent draft; this
  stage does not edit `AGENTS.md`.
- The physical backend, locking/journaling/recovery policy, private storage
  location, external checkpoint provider, and cross-platform durability claims
  remain explicit Stage 4b decisions.
- The pre-remediation stable-head local validation passed 856 tests with two
  platform-conditional
  wide-`longdouble` skips, Ruff, compilation, sdist/wheel build, the Skill
  audit, deterministic repo-map regeneration, JSON parsing, privacy/Unicode
  checks, and diff checks.
- Validation of the `db323ed` pre-genesis-authority remediation passed 856
  tests with the same two platform-conditional wide-`longdouble` skips, 21
  focused structure tests, Ruff, compilation of `src`, `research`, `tests`,
  and `lean`, sdist and wheel build, the Skill audit, three identical repo-map
  hashes across two regenerations, JSON parsing, privacy/Unicode scans,
  cleanup, and diff checks.
  The default shell still had no `python` command, so validation reused the
  existing isolated interpreter at
  `<home>/Documents/Codex/projects/equity-factor-research/.venv`;
  nothing was installed into or changed in that environment.
- Final validation of the narrow external-attribution remediation passed 21
  focused structure tests and the full 856-test suite with the same two
  platform-conditional wide-`longdouble` skips, Ruff, compilation of `src`,
  `research`, `tests`, and `lean`, sdist and wheel build, the Skill audit,
  three identical repo-map hashes across two regenerations, JSON parsing,
  privacy/path and hidden-Unicode scans, generated-artifact cleanup, and diff
  checks.
- The PEP 517 builds, including the final P2-remediation rebuild, installed
  `setuptools==83.0.0`, `wheel==0.47.0`, and `packaging==26.2` only inside
  automatically removed disposable build
  environments under
  `/private/var/folders/5r/vgv5b5gs3s91w6gp1mtbgnnc0000gn/T/build-env-*`.
  They were used only to validate the sdist and wheel; no project environment,
  dependency declaration, lock file, or tracked artifact changed. The final
  external-attribution rebuild first failed because the sandbox could not
  resolve the package index; the identical approved-network retry succeeded.
  The temporary failed and successful isolated environments and build outputs
  were removed.
- During the second review fix, one `uv run` invocation unintentionally
  created the ignored worktree environment
  `/private/tmp/equity-factor-research-stage4a-trial-ledger-contract/.venv`
  and an untracked `uv.lock`. The environment contained the local project
  `ai-equity-factor-research==0.1.0` plus `Pygments==2.20.0`, `build==1.5.0`,
  `iniconfig==2.3.0`, `numpy==2.5.1`, `packaging==26.2`, `pandas==3.0.5`,
  `pluggy==1.6.0`, `pyproject_hooks==1.2.0`, `pytest==9.1.1`,
  `python-dateutil==2.9.0.post0`, `ruff==0.16.0`, `scipy==1.18.0`, and
  `six==1.17.0`; it was used only for focused fixture validation. The untracked
  lock and entire environment were removed before commit, so no repository,
  persistent environment, dependency declaration, or lock-file impact
  remains.
- This stage adds no factor, strategy, trial, generated research evidence,
  provider, data access, private artifact, credential, dependency, paper/live
  path, brokerage connection, or order behavior.

## 2026-07-27 - Point-In-Time Data Methodology Contract

- Started from protected `main` merge `8a352d3` (PR #162) in the isolated
  `codex/point-in-time-data-methodology-contract` worktree. The clean starting
  baseline had 849 passing tests, two platform-conditional skips, successful
  compilation, and successful exact merge-head GitHub CI.
- Five non-overlapping read-only audits covered canonical documentation,
  point-in-time universe and corporate actions, field/calendar/benchmark
  semantics, provenance/privacy/holdout exposure, and adversarial contract
  failure modes. No private source file, private performance value, vendor API,
  credential, or holdout result was opened.
- The audits confirmed that current loaders, inventory metadata, and EODHD
  diagnostics support only scope-limited intake and static-cohort diagnostics.
  They do not prove permanent identity, historical membership, delistings,
  corporate actions, field availability or revisions, license entitlement,
  immutable lineage, calendar alignment, or formal benchmark/risk-free
  suitability.
- Added a provider-agnostic Stage 3 contract that separates
  `methodology_contract_accepted`, `dataset_manifest_reviewed`, and
  `formal_interpretation_eligible`; specifies immutable provenance/license,
  canonicalization/environment, non-self-issued dataset review, bitemporal
  identity/universe/field, adjustment, calendar, missingness,
  benchmark/risk-free, privacy, and exposure-ledger records; and freezes
  deterministic `PIT-001` through `PIT-014` documentation cases.
- Classified the previously examined 2025-05-01 through 2026-05-31 interval as
  `historical_evaluation`, never a pristine holdout. Stage 4 owns append-only
  enforcement; Stage 3 does not backfill or claim that enforcement.
- Reconciled the canonical roadmap, handoff, project specification, README,
  readiness audit and Skill, local-CSV checklist/report, legacy experiment
  template, changelog, decision log, and generated repo map. The new contract
  and updated forward-looking templates require private-manifest IDs and
  redacted public logical IDs rather than private absolute paths; legacy
  diagnostic scripts and historical records still require separate path
  hardening.
- Added documentation-contract tests before implementation. The focused suite
  initially failed seven assertions for the intentionally missing contract and
  stale canonical status, then served as the acceptance gate for the docs-only
  implementation.
- Initial independent review found that general `known_at` was absent from the
  usability predicate, outcome-reconstructible raw inputs were absent from
  exposure downgrade rules, dataset review could be self-declared, tracked
  templates could solicit restricted hashes/license evidence/private metrics,
  environment/canonicalization identity was underspecified, and several
  canonical/test assertions were incomplete. The main integration owner fixed
  those findings; the reviewers did not edit their own findings.
- Final canonicalization review found that the named scheme still omitted
  complete JSON byte rules. The contract now applies exact RFC 8785/JCS after
  typed preprocessing, rejects ambiguous inputs, and carries a tiny synthetic
  canonical-text/SHA-256 golden fixture. This is contract evidence, not a
  production manifest implementation or private data fingerprint.
- This stage adds no research trial, factor, strategy, provider, data download,
  private-data artifact, dependency, generated performance evidence, paper/live
  trading path, brokerage connection, order behavior, or credential handling.
- The initial PR head passed GitHub CI, but its required final current-head
  Codex review found one P1: `ordered_manifest_sha256` and
  `public_projection_sha256` named digests without freezing their exact
  projection fields and canonical byte preimages. The integration owner
  defined exact versioned projections, JCS/UTF-8 byte envelopes, ordering,
  duplicate/unknown-field rejection, and noncircular decision binding, then
  added synthetic base, reorder, and exact identity-mutation byte/hash vectors.
- First-round fix re-review found that allowed public fields could still carry
  path/URI values, physical component splitting was not tied one-to-one to the
  manifest, and `PIT-003` overstated hash mutation behavior. The second-round
  fix added a bounded opaque `safe_public_id` grammar plus allowed-key privacy
  negatives, made `physical_components` an all-and-only retained manifest
  projection, and limited the mutation claim to canonical-preimage change,
  recomputation, and the frozen golden cases. Two independent read-only
  re-reviewers reported no remaining actionable P1/P2 and did not edit their
  own findings.
- The first focused run after the review fix passed 18 tests and failed one
  direct Markdown phrase assertion because a normative sentence wrapped across
  lines. The test now evaluates normalized document text; the semantics and
  golden hashes were unchanged. Focused documentation tests then passed all 19
  cases.
- The first final full run passed 853 tests and failed one stale Stage 2
  documentation assertion that still expected the pre-fix Stage 3 roadmap
  status. The assertion now requires the accurate new-head GitHub-gate status;
  no research behavior or evidence classification changed.
- Final Python 3.12/pandas 2 local validation passed 854 tests with the same two
  platform-conditional wide-`longdouble` skips. Ruff, compilation, PEP 517
  sdist/wheel build, Skill audit, deterministic repo-map equality,
  privacy/path/digest, Markdown-table, Unicode/control-character, and diff
  checks passed.
- A Python 3.11/pandas 3 CI-aligned run reused the isolated Stage 2 environment
  and cached pytest overlay and also passed 854 tests with the same two
  platform-conditional skips. No repository dependency or lock file changed.
- Four pre-PR independent, non-overlapping read-only re-reviews and the two
  post-review digest re-reviews were separated from integration-owner edits.
  No review opened private data, generated performance values, vendor APIs,
  credentials, or network data.
- The digest-fix head passed its complete GitHub CI cycle before the permitted
  re-review. That current-head review found one further P2: the bitemporal
  predicate did not define a currently active listing or membership whose end
  was not known in the frozen dataset version.
- The integration-owner fix made `effective_to` always present and paired it
  with `FINITE` or `OPEN_IN_VINTAGE`, separated the manifest knowledge cutoff
  from per-role coverage, rejected sentinel/end substitutions, selected only a
  unique decision-time-knowable vintage, prohibited later closure
  back-propagation, and added the dated `PIT-015` boundary case. A follow-up
  read-only review caught and removed one remaining ambiguity between nullable
  schema values and absent required properties. Two independent reviewers then
  reported no actionable P1/P2; neither edited the fix.
- The open-interval fix head passed its complete GitHub CI cycle before the
  required current-head re-review. That review found one further P2: the
  readiness Skill treated an absent dataset-review decision as an
  unconditional stop even though the Stage 3 scope matrix permits a bounded
  `diagnostic_ready` outcome without formal dataset acceptance.
- The integration owner scoped the dataset-review decision identity, reviewer,
  and finding-disposition requirements to formal interpretation across the
  readiness Skill, audit, legacy experiment log, and both local-CSV forms.
  Diagnostic scope now records `dataset_manifest_reviewed = false`,
  `formal_interpretation_eligible = false`, and the limitation without
  fabricating formal decision fields. Protected-sample access-record and
  exposure-decision requirements remain scope-applicable so diagnostic access
  still downgrades classification and remains auditable. Documentation tests
  positively require that split and reject the old unconditional wording. Two
  independent read-only re-reviewers found no remaining actionable P1/P2 and
  did not edit their own findings.
- Workflow continuity correction: returning control while the asynchronous
  re-review was pending made the task appear stopped. The owner clarified that
  pending CI/review/merge gates must retain a five-minute scheduled heartbeat.
  The active task automation now persists through review, protected merge,
  exact merge-head CI, and automatic startup of the next roadmap stage without
  weakening any gate.
- The existing project environment lacked repository gate tools, so the owner-
  authorized isolated install added Ruff 0.16.0 and build 1.5.0 plus packaging
  26.2 and pyproject-hooks 1.2.0. The PEP 517 build used a disposable
  setuptools/wheel environment. Its first post-review run failed because the
  sandbox could not resolve the package index; the same isolated build
  succeeded with approved network access. These installs changed no tracked
  dependency declaration or lock file.

## 2026-07-26 - Signal, Execution, And Metric Timing Implementation

- Started from protected `main` merge `275982f` (PR #161) in the isolated
  `codex/signal-execution-timing-implementation` worktree. Verified the exact
  merge, successful merge-head GitHub CI, clean 638-test/Ruff/compilation
  baseline, current roadmap, and the unrelated Draft PR #148 before editing.
- Five non-overlapping read-only audits mapped portfolio timing/leakage,
  metric anchors, caller and serialization scope, deterministic tests, and
  adversarial contract risks. No private report or holdout value was opened.
- Changed `run_long_only_backtest` to require exact inclusive
  `evaluation_start`/`evaluation_end` timestamps. Full-source price/signal axes
  are validated without silent repair; bounded signals are then validated
  cell-by-cell and lagged only inside the accounting slice. Lag is a
  non-Boolean integer of at least one.
- Removed execution-close price filtering from selection. Targets are frozen
  from the bounded lagged final-signal matrix, while held incoming-price
  endpoints and intended nonzero buy/sell legs are validated later with
  distinct stable reasons and precedence.
- Replaced full-panel `pct_change` with row-aware held-asset accounting. Each
  row now advances incoming return, gross solvency, drift, frozen target
  feasibility, trade/turnover, cost, net/equity solvency, and post-trade
  holdings in the accepted order. The initialization anchor cannot trade or
  incur cost; the terminal observed bucket may trade and incur cost without
  inventing a future return.
- Formal benchmark input now uses the exact accounting axis. Explicit
  zero-return price and benchmark policies remain diagnostic-only; diagnostic
  benchmark output does not create formal benchmark-relative metrics.
- Added typed timing metadata and a deterministic dataclass ledger over the
  initialization-anchor/resolved-rebalance union. Current synthetic momentum,
  combined-score, and all eight sweep cases serialize their timing metadata
  and ledger with ISO timestamps and explicit null endpoints.
- Unified annualized return, volatility, zero-risk-free unadjusted Sharpe,
  benchmark total/excess return, tracking error, and average turnover on the
  common post-anchor measured dates. Total return, total turnover, and costs
  retain every accounting row. Drawdown now seeds its running peak with
  validated initial capital.
- Added deterministic TIMING-001 through TIMING-014 behavior coverage,
  including the hand-calculated four-row case, irregular and monthly lag,
  exact axes/bounds, signal mutation isolation, held/trade price precedence,
  mid-bucket anchor ledger, gross/post-cost failure reasons, strict benchmark,
  terminal execution, and serialized evidence. Legacy zero-lag fixtures now
  assert a zero initialization anchor and first legal post-anchor execution.
- The owner selected mandatory source provenance after independent review
  demonstrated that snapshot-only provenance cannot distinguish a pre-start
  `1+0j` write from a bounded `1+0j` write when pandas produces identical
  `complex128` frames. Every backtest caller now declares a role-bound,
  immutable baseline at capture. Enforcement begins there and does not prove
  pre-capture history. A controlled coordinate ledger chains later
  before/after state; untracked post-capture writes, stale source
  identity/axes, role swaps, malformed records, and replay inconsistency fail
  closed.
- Lossless recovery is limited to bounded cells in originally real columns
  with a tracked complex write outside the current bounds. Untouched
  coordinates must match their original snapshot; controlled bounded
  coordinates must match their latest tracked semantic assignment. A latest
  real assignment may recover, while a latest complex assignment remains
  invalid. Native complex inputs, lossy large-integer conversion, and
  moved-bound evidence are not recovered. Direct and nested provenance objects
  are rejected by experiment-log serialization; current committed logs are
  scanned for private field names and contain only the allowlisted policy/status
  strings. Extracted primitive values remain a caller responsibility.
- Generated outputs are refreshed in dependency order for momentum,
  combined-score, and the eight-case sweep, followed by the registry and repo
  map. The current implementation checkpoint has 849 passing tests in both
  the local project environment and a Python 3.11/pandas 3 CI-aligned
  environment. Two wide-`longdouble` provenance regressions skip on macOS
  arm64 because its `longdouble` mantissa is not wider than float64; they are
  retained to execute on Ubuntu CI. Two final dependency-order regenerations
  were byte-identical. Full Ruff, compilation, build, Skill, JSON, privacy,
  Unicode/control-character, and diff gates passed.
- Independent review exposed and the implementation fixed four final boundary
  classes: out-of-window complex dtype propagation, gross-solvency ordering,
  benchmark equity/return anchor and per-period multiplier consistency, and
  numeric conversion overflow. TIMING-012/014 now also reconcile terminal
  cost/turnover and the complete typed metadata/ledger against accounting
  arrays.
- A later adversarial re-review found that custom subclasses of otherwise
  accepted numeric types could hide mutable conversion behavior, and that
  control scalars could be converted again after validation. Source cells and
  backtest controls now use exact immutable built-in/NumPy/Fraction type
  allowlists; numeric subclasses fail before conversion. Position-cap input is
  canonicalized once. Stateful regression fixtures prove that provenance,
  capital, selection, costs, lags, annualization, and position constraints do
  not call attacker-controlled numeric conversions.
- The same review found a Linux-specific provenance collision risk: NumPy
  `longdouble` and `clongdouble` may contain more precision than Python
  `float`, so downcasting them could make distinct sources share a digest or
  falsely label recovery as lossless. Provenance now rejects exact NumPy
  floating/complex scalar types whose mantissa exceeds float64 before
  conversion. Conditional `nextafter` regressions execute only on platforms
  where that wider precision exists.
- Pre-PR independent read-only review reported no remaining actionable P1/P2
  finding after the scalar, metric-helper, wide-precision, and canonical
  documentation fixes. Its focused review suite passed 310 tests with the same
  two expected macOS precision skips; the initial full local suite passed 847
  tests with those two skips.
- Final JSON SHA-256 hashes are
  `8213abbad4dcebaf76cbb0e5e4b2335b65c89ff752a1776131b3b62d4b4beb70`
  (momentum),
  `efd0482d4e28509d94a2fcd903ce4b4dc0790a6cb8bca6389af28517db5d229c`
  (combined score), and
  `f07238493562e6c56445e1f00298d5303cc98eed4f7883de4815236cfbcf0c3a`
  (eight-case sweep).
  Removing only the two allowlisted provenance policy/status keys reconstructs
  the pre-provenance Stage 2b JSON hashes exactly, so the provenance addition
  did not alter numerical, holding, cost, or date evidence. JSON parsing and
  scans found no internal provenance cells, axes, identities, mutation
  ledgers, or digests in committed evidence.
- After the first GitHub CI passed on commit `8611e54`, the required
  stable-head Codex review found one P2 sequence gap. An outside complex write
  can upcast a column; a later controlled bounded real write is then stored as
  `x+0j`. Recovery incorrectly compared that coordinate only with its original
  snapshot and rejected the new valid real value. Extraction now derives the
  latest tracked semantic assignment per bounded coordinate: latest real
  assignments recover only when the stored value matches, and latest complex
  assignments remain invalid. A deterministic complex-to-real-to-complex
  sequence protects both outcomes.
- The first focused run of that new regression failed because the test tried
  to inspect a non-public `target_weights` result attribute. The backtest had
  already completed successfully; the test was corrected to assert the public
  post-trade `holdings` evidence. Both local and pandas 3 focused reruns then
  passed 214 tests with the two expected macOS precision skips.
- Follow-up independent review then found a second P2 in the same chain. An
  outside complex upcast followed by an outside string write changes the
  current column to object while untouched bounded values remain `x+0j`;
  recovery had required a currently complex dtype and rejected those bounded
  cells. A real-origin column with a tracked outside complex write may now
  recover matching bounded semantics from either a complex or object
  container. Latest bounded non-real/complex assignments remain invalid. The
  mixed outside-write regression passes in both local and pandas 3 focused
  suites, which now pass 215 tests with two expected macOS precision skips.
- Final independent re-review exercised 777 mutation sequences spanning real,
  integer, Fraction, IEEE `NaN`, complex, Boolean, string, missing, and object
  promotion cases and reported no remaining actionable P1/P2 finding. The full
  local and Python 3.11/pandas 3 suites each pass 849 tests with the same two
  expected macOS precision skips. Ruff, compilation, build, Skill audit, JSON
  parsing, privacy/path scanning, hidden-Unicode scanning, and diff checks
  pass; new-head GitHub CI and Codex re-review remain protected-merge gates.
- The default `python` alias remains absent and alternate system interpreters
  lack the repository test stack. Local tests reused the existing project
  `.venv` with `PYTHONPATH=src`. A disposable, ignored worktree `.venv` was
  created through `uv` solely for CI-aligned compatibility checks. It contains
  Python 3.11.15, project 0.1.0, NumPy 2.4.6, pandas 3.0.5, SciPy 1.17.1,
  pytest 9.1.1, python-dateutil 2.9.0.post0, six 1.17.0, iniconfig 2.3.0,
  packaging 26.2, pluggy 1.6.0, and Pygments 2.20.0. The environment and uv
  cache are not project artifacts; no dependency declaration or lockfile is
  changed.
- The existing project environment did not contain the `build` frontend. A
  separate transient `uv --no-project` build environment installed build
  1.3.0, packaging 26.2, and pyproject-hooks 1.2.0; its disposable PEP 517
  environments installed setuptools 83.0.0, wheel 0.47.0, and packaging
  26.2. They existed only in the uv cache and operating-system temporary
  directories. The successful sdist/wheel outputs are ignored validation
  artifacts; project dependency declarations and lockfiles remain unchanged.
- Trial-count impact is zero. All changed reports are deterministic synthetic
  implementation evidence. No factor formula, private diagnostic, provider,
  credential, LEAN runtime, brokerage, order, paper, or live behavior changed.

## 2026-07-26 - Signal, Execution, And Metric Timing Contract

- Started from protected `main` merge `202273b` (PR #160) in the isolated
  `codex/signal-execution-timing-contract` worktree. Verified the exact merge,
  successful post-merge GitHub CI, and a clean 637-test/Ruff/compilation/build
  baseline before editing; the unrelated local checkout remained untouched.
- Four non-overlapping read-only audits mapped backtest timing, metric anchors,
  callers, canonical documentation, and adversarial leakage risks. No private
  result or holdout value was opened.
- Distinguished the full source index `s[0..M]` from bounded accounting dates
  `a[0..N]`. Each scheduled execution row `a[j]` uses source signal `a[j-L]`;
  pre-anchor history may support feature calculation but cannot satisfy
  execution lag. Under daily rebalancing, lag one maps fixture `d0`/`a[0]` to a
  target reset after the return ending at `d1`/`a[1]`, with the target's first
  earned return ending at `d2`/`a[2]`. The existing Stage 1 `d0`-to-`d1` label
  is therefore diagnostic and not that strategy return.
- Recorded three high-risk Stage 2b gaps: zero lag is accepted even though
  signals are declared available after close; signals are silently reindexed;
  and execution-close price validity can change target membership.
- Recorded metric-anchor gaps: full feature warm-up can enter reported
  strategy/benchmark metrics, volatility and Sharpe include the initialization
  row while tracking error excludes it, and drawdown does not seed its peak
  from initial capital.
- Added `docs/signal_execution_timing_contract.md` with the sole current policy
  `after_close_signal_next_observed_close_v1`, exact row/event ordering,
  non-Boolean integer lag of at least one, decision-time target freezing,
  bounded evaluation anchors, common metric dates, benchmark and terminal
  rules, typed metadata, a hand-calculated accounting case, and a 14-case
  Stage 2b behavior matrix.
- Kept the close-reset model explicitly idealized. Next-open, same-close,
  auction, intraday, exchange-calendar, partial-fill, capacity, LEAN, real-data,
  and empirical interpretation decisions remain deferred.
- Reconciled the specification, roadmap, handoff, decision record, historical
  metric design wording, changelog, repository map, and documentation-contract
  tests. The repo-map generator only adds the new canonical document to its
  important-file index; no source, research script, LEAN file, generated
  evidence, workflow Skill, or `AGENTS.md` changed.
- Independent semantic and canonical-document reviewers found one P1 and
  several P2 contract gaps in the first draft. The integration owner fixed
  decision-time ambiguity, scheduled-row mapping, buy/sell feasibility,
  annualization, no-op and terminal ledger states, mutation tests, and the
  repo-map scope wording.
- The first stable-head GitHub review then found three P2 ambiguities in the
  intervening-close invariant, non-daily anchor ledger cardinality, and
  evaluation-bound test matrix. A separate executor fixed them. A fresh
  read-only review caught the remaining full-source-versus-accounting lag
  ambiguity, non-executable pandas boundary pseudocode, and no-op incoming
  interval distinction; those were also corrected before the next stable head.
- The first repair-head GitHub re-review found a P1 measured-date omission in
  the displayed tracking-error formula and a P2 missing insolvency policy.
  A separate executor corrected the formula and added typed failure policy.
  Adversarial read-only follow-up then separated gross failure before pretrade
  division from post-cost net/equity failure, preserved the public helper's
  zero benchmark anchor, closed signal, held-price, execution-price, benchmark,
  and direct-return Boolean/complex/string type holes, and added direct
  metric-equity safeguards.
- The next stable-head review caught signal-value validation occurring before
  the exact accounting slice. The contract now validates full-source axes
  structurally, selects exact bounded rows, and only then validates signal
  values; deterministic mutations prove pre-start and post-end bad values
  cannot change bounded results or exceptions.
- Final local validation passes with 638 tests, Ruff, compilation of
  `src`, `research`, `tests`, and `lean`, sdist and wheel build, reproducible
  repo-map generation, Unicode/control scan, and branch diff checks.
- The default `python` alias was absent, Homebrew Python 3.14 lacked pytest,
  and the standalone pytest used Python 3.9 without `tomllib`. Tests therefore
  reused the existing repository `.venv` with the current worktree `src` first
  on the import path; no test dependency was installed.
- Package validation used a disposable `/private/tmp` uv environment with
  `build==1.5.0`, `pyproject-hooks==1.2.0`, `packaging==26.2`,
  `setuptools==83.0.0`, and `wheel==0.47.0`. These packages were not installed
  into the project environment, and no dependency declaration or lock file
  changed.
- Trial-count impact is zero. This design stage changes no factor, label,
  strategy, portfolio, cost, benchmark, execution, report, or research result
  and authorizes no paper or live behavior.

## 2026-07-26 - Purged And Bounded Split Implementation

- Started from protected `main` merge `12e0e86` in the isolated
  `codex/purged-bounded-split-implementation` worktree. The unrelated local
  checkout remained untouched.
- Verified the exact merge SHA, successful post-merge GitHub CI, and a clean
  595-test/Ruff/compilation baseline before editing.
- Implemented the accepted six-bound contract in
  `src/features/validation.py`: exact source-index retention, typed label
  kinds, deterministic per-candidate ledger, row-horizon endpoints,
  per-window purge, gap-aware embargo, feature warm-up, in-window label
  warm-down, hard bounded test suffix, JSON-ready metadata, and raw-axis target
  masking.
- Added a label-aware slicer that rejects unmasked structurally excluded
  values. Price labels are calculated only for eligible intervals; no raw
  cross-boundary or post-test label value is exposed to diagnostics.
- Added consumer availability accounting for eligible target cells,
  valid/missing target cells, usable factor-label pairs,
  `no_eligible_labels`, and `no_usable_label_pairs`.
- Migrated all four current split consumers. EODHD and local-fixture paths use
  the same price-label mask for assets and benchmark. Both synthetic consumers
  now declare `synthetic_same_row_response`, horizon zero, exact `[t, t]`
  intervals, and no forward-price-return wording.
- The tiny four-row local fixture now records one feature warm-up row and three
  one-row horizon-one windows. All are honestly retained as `INVALID` with
  zero eligible labels instead of borrowing values across split boundaries.
- Added deterministic post-test append/mutation, cross-edge mutation,
  asset/benchmark parity, zero-eligible, partial-missing, all-missing,
  irregular-calendar, purge/embargo-overlap, and strict-alignment tests. The
  full suite currently passes with 637 tests.
- Independent review found and the integration owner fixed three P2
  hardening gaps: canonical revalidation now rejects mutated ledgers and
  window schedules, the raw feature slicer requires an explicit feature role,
  and configured-case evidence preserves structural label invalidity instead
  of replacing it with a generic metric-observation reason.
- Regenerated only the affected synthetic local-fixture and robustness
  Markdown/JSON evidence, then regenerated the experiment registry. JSON
  parsing and secret/private-path scans passed; the registry was
  semantically unchanged.
- Built the sdist and wheel successfully. The build tool created disposable
  isolated environments and installed `setuptools==83.0.0`, `wheel==0.47.0`,
  and transitive `packaging==26.2`; these were not installed into the project
  environment, and no dependency or lock file changed.
- PR #160 CI run `30234375203` exposed one pandas-version-sensitive test
  expectation: pandas 3.0.5 constructs an empty literal `DatetimeIndex` at
  second precision while the implementation correctly preserves the source
  index's microsecond precision. The test now derives its expected empty set
  from the source index and passes under both local pandas 2.2.3 and CI-matched
  pandas 3.0.5 without changing implementation behavior.
- The CI reproduction used a disposable `uv run` Python 3.11 environment with
  `numpy==2.4.6`, `pandas==3.0.5`, `scipy==1.17.1`, `pytest==9.1.1`,
  `python-dateutil==2.9.0.post0`, `six==1.17.0`, `iniconfig==2.3.0`,
  `packaging==26.2`, `pluggy==1.6.0`, and `pygments==2.20.0`. Nothing was
  installed into the project environment, and no dependency or lock file
  changed.
- The final Codex review on commit `b0269a1` found one P2 classification gap:
  an EODHD split with usable pairs but no valid IC, Rank IC, or quantile-spread
  dates remained `DIAGNOSTIC_ONLY`. The split summary now preserves structural
  invalid reasons first and otherwise records
  `no_valid_factor_diagnostic_dates` / `INVALID` when every diagnostic is
  empty. A one-asset sparse-universe regression test covers the case.
- The next Codex review on commit `60d7b7f` found the same P2 classification
  gap in the synthetic IC/Rank-IC consumer and local CSV fixture consumer.
  Classification is now centralized in `features.validation`; EODHD,
  synthetic split, and local fixture summaries preserve availability failures
  first and otherwise mark all-metric-empty splits
  `no_valid_factor_diagnostic_dates` / `INVALID`. Two deterministic sparse
  coverage tests reproduce the findings and also verify that the local
  configured-case JSON summary agrees with its split summary. A shared-helper
  contract test preserves availability precedence and confirms that one
  non-empty diagnostic remains `DIAGNOSTIC_ONLY`.
- Independent review then found a pandas 3 compatibility P2 in the robustness
  consumer: a missing availability reason can materialize as `NaN`, so an
  `is not None` check marked valid train rows `INVALID`. The robustness path
  now uses the shared classifier for missing-reason normalization and
  structural precedence while preserving its stricter one-metric failure
  reasons. A CI-aligned pandas 3 regression keeps valid train rows
  `DIAGNOSTIC_ONLY`, constant-signal rows invalid for absent metrics, and
  zero-eligible validation/test rows structurally invalid.
- Regenerating the scoped local-fixture and robustness Markdown/JSON outputs
  plus the experiment registry after the classification fixes reproduced
  their exact prior SHA-256 hashes; no generated evidence changed.
- The review-fix package rebuild reused a disposable `uvx`
  `build==1.5.0` frontend. Its isolated sdist and wheel environments each
  installed `setuptools==83.0.0`, `wheel==0.47.0`, and transitive
  `packaging==26.2`; no project environment, dependency declaration, or lock
  file changed.
- The first narrowed pandas 3 review-fix check omitted the declared SciPy
  runtime dependency and stopped at pandas' Spearman import. The same
  disposable Python 3.11 check passed all six EODHD tests after adding
  `scipy==1.17.1`; no repository environment or dependency file changed.
- The first direct generator invocation could not import `backtest` because a
  one-off Python process did not include the repository `src` directory. The
  same reviewed generator functions succeeded after explicitly placing the
  worktree `src` directory first on that process's import path. No dependency
  was installed and no dependency file changed.
- Assumption: the private EODHD default bounded test ends on 2025-04-30, before
  the already-exposed 2025-05-01 onward interval. No private file, output, or
  performance value was opened or interpreted.
- No factor formula, strategy, portfolio, cost, execution, data-provider, or
  LEAN behavior changed. Trial-count impact is zero because this stage changes
  validation plumbing and deterministic diagnostic evidence only.

## 2026-07-26 - Purged And Bounded Split Contract

- Started from protected `main` merge `57f3db3` in the isolated
  `codex/purged-bounded-split-contract` worktree and preserved the unrelated
  local checkout.
- Verified the 594-test baseline, Ruff, compilation, and package build before
  editing. The first isolated build lacked sandbox network access; the same
  declared build passed when allowed to resolve its temporary build
  requirements.
- Mapped the shared split helper, all four Python consumers, their tests, and
  the duplicated full-panel forward-return calculations. Confirmed that
  repairing only the split dictionary would leave the local fixture's unsplit
  diagnostics unsafe.
- Added `docs/purged_bounded_split_contract.md` with six explicit inclusive
  bounds, hard bounded-test semantics, exact row-horizon label intervals,
  per-window purge, optional embargo, feature warm-up, in-window label
  warm-down, ignored suffix, and deterministic metadata.
- Chose raw-axis target masking so purged and embargoed rows remain visible as
  all-`NaN` targets. Zero-eligible windows remain explicit `INVALID` evidence
  rather than borrowing cross-boundary labels.
- Added a 22-case Stage 1b matrix including hand-calculated ownership,
  irregular calendars, explicit gaps, purge/embargo overlap, asset/benchmark
  parity, synthetic-label honesty, and post-test/cross-edge mutation
  invariance.
- Used one independent read-only timing/leakage reviewer. No private files or
  performance values were opened.
- Kept this stage documentation/test-contract only. No `src/`, `research/`,
  generated research evidence, dependency declaration, factor, backtest,
  benchmark, cost, execution, or LEAN behavior changed. Trial-count impact is
  zero.

## 2026-07-26 - Research Charter Reset

- Verified `origin/main` at `a1486ea`, latest merged PR #157, successful
  exact-head GitHub CI, and a local 591-test baseline with Ruff, compilation,
  and package build passing.
- Preserved a dirty, 47-commit-behind local checkout by creating the isolated
  `codex/research-program-charter-reset` worktree from `origin/main`.
- Ran six non-overlapping read-only audits covering repository state,
  timing/leakage, data/universe, statistical validation,
  factor/strategy/portfolio scope, and adversarial program risks.
- Confirmed two high-priority timing defects: forward labels can cross split
  boundaries, and after-close signals still permit zero lag. Also confirmed
  that the proposed 2025-05-01 through 2026-05-31 interval is inside an
  already-calculated and reviewed diagnostic test tail.
- Added `docs/research_program_charter.md` and reconciled the specification,
  canonical roadmap/handoff, controller, staged workflow Skill, public method
  routing, documentation contracts, and generated repo map.
- Reconciled the active real-data readiness Skill/checklist so static or
  otherwise unverified historical membership can support diagnostics only,
  and marked `EXPERIMENT_LOG.md` as a diagnostic/legacy record rather than the
  future immutable all-trial ledger.
- Fixed a post-publication CI toolchain drift: the unbounded development
  requirement installed Ruff 0.16.0, whose expanded defaults surfaced 95
  repository-wide findings after local Ruff 0.15.18 passed. Added an explicit
  `E4`, `E7`, `E9`, and `F` rule baseline and a configuration contract test;
  both Ruff versions pass without changing unrelated source or tests.
- Addressed the final-head Codex review P1 that auto-merge eligibility could
  precede the required review. Controller, workflow Skill, roadmap, and tests
  now require stable checks and a completed current-head Codex review with no
  unresolved actionable findings before either merge path is eligible.
- An independent documentation review found and then verified fixes for the
  readiness bypass, experiment-log authority, and broad unrelated-PR stop
  clauses. The final contract suite covers those cross-document constraints.
- Final local validation reached 594 passing tests; Ruff, both compilation
  gates, package build, generated repo-map determinism, the equivalent two-Skill
  audit, Unicode/control-character scan, and diff checks passed. PowerShell was
  unavailable for the official Skill-audit entrypoint.
- Kept this stage documentation/workflow-control only. No feature, backtest,
  data loader, statistical calculation, generated research evidence, private
  result, or LEAN behavior changed. Trial-count impact is zero.
- Classified Draft PR #148 as an independent older governance PR that changes
  only `AGENTS.md`; this stage avoids that file and does not alter the PR.

## 2026-07-11 - Full Conformance Audit Closure

- Merged the read-only full repository audit at
  `docs/full_repository_conformance_audit_2026-07-11.md`.
- Verified 591 tests, Ruff, compilation, package build, deterministic generated
  evidence, JSON logs, repository hygiene, privacy boundaries, and LEAN scope.
- Recorded no actionable P1/P2 findings and retained real-data interpretation,
  plotting, broader constraints, calibrated impact, and LEAN execution as
  explicit blocked or out-of-scope work rather than claiming project completion.

## 2026-07-11 - Holding-Episode Metric Implementation

- Exposed signed target-minus-pretrade weights alongside existing absolute
  trade weights and retained exact turnover reconciliation.
- Added completed continuous-positive-weight episode attribution, including
  prior-holding return timing, cumulative deployed weight, and applied trading
  costs allocated pro rata by absolute signed trades.
- Added episode hit rate, average holding-period return, terminal-open and
  completed counts, audit metadata, and deterministic synthetic evidence.
- Preserved terminal-open positions without invented exits and kept zero-cost
  outputs labeled as diagnostics under existing policy.

## 2026-07-11 - Holding-Episode Metric Design

- Defined continuous positive post-trade weight as the episode boundary, with
  resizing retained inside an episode and re-entry after zero starting another.
- Required signed trade weights so deployed capital, turnover, and applied
  costs can reconcile without reconstructing direction from closing holdings.
- Defined net episode contribution over cumulative positive deployed weight,
  equal weighting across completed episodes, and exclusion of terminal-open
  episodes with explicit counts.
- Kept this checkpoint design-only; no source, accounting, metric, or generated
  report behavior changed.

## 2026-07-11 - Position-Cap Implementation

- Added strict target-weight validation and clip-without-renormalization logic
  in `src/risk/constraints.py`.
- Integrated the optional cap after selection and before drift-aware trade
  calculation, so constrained targets drive turnover, costs, holdings, and net
  returns while residual exposure remains non-interest-bearing cash.
- Preserved default backtest behavior when no cap is supplied and emit the
  approved audit metadata only when active.
- Added focused helper and integration tests; default synthetic reports remain
  byte-stable because they do not enable the optional constraint.

## 2026-07-11 - Position-Cap Constraint Design

- Defined the first constraint as an optional long-only per-position cap after
  ranking and selection but before drift-aware trade calculation.
- Chose clipping without redistribution or renormalization; residual exposure
  remains non-interest-bearing cash, including infeasible fully invested
  targets.
- Fixed validation, audit metadata, liquidity ordering, turnover/cost
  interaction, and focused implementation-test requirements.
- Kept `src/risk/constraints.py` unchanged and deferred every other constraint,
  episode metric, plotting feature, and strategy-selection change.

## 2026-07-11 - Tracking-Error Implementation

Stage: Stage 2 benchmark-relative evaluation implementation.

Implementation:

- Added `calculate_tracking_error()` for exact-index daily active returns using
  population `ddof=0`, annualization by `sqrt(252)`, synthetic-anchor exclusion,
  and terminal-window inclusion.
- Added explicit benchmark returns to `BacktestResult`; strategy returns remain
  net of applied transaction costs and slippage, while benchmark returns remain
  cost-free. The diagnostic benchmark `zero_return` fallback is ineligible for
  tracking error and does not emit the metric or its metadata.
- Added strict type, finite-value, date-order, duplicate-date, timezone,
  frequency, benchmark-anchor, and minimum-window validation.
- Refreshed deterministic synthetic reports, experiment logs, and the registry
  with tracking error and its audit metadata. These remain synthetic
  diagnostics, not profitability or investment evidence.

No portfolio selection, holdings, turnover, cost calculation, real-data access,
vendor integration, brokerage, or trading-execution behavior changed.

---

## 2026-07-11 - Tracking-Error Contract Design

Stage: Stage 2 benchmark-relative evaluation design.

Decision:

- Define `tracking_error` as the annualized population volatility of aligned
  active daily close-to-close returns, using `ddof=0` and `sqrt(252)`.
- Use strategy returns net of every cost actually applied by the backtester and
  a cost-free benchmark price-return series. Require exact daily index and
  timezone alignment, reject missing or non-finite inputs, exclude the
  synthetic first row, and include the terminal observed return window.
- Keep this checkpoint documentation-only. The implementation PR must add the
  metric, focused alignment tests, audit metadata, and generated evidence only
  after this contract is accepted.

No portfolio selection, accounting, cost, benchmark, data-access, execution,
or generated-output behavior changed in this design checkpoint.

---

## 2026-07-10 - Strict Input Contract Hardening

Stage: shared panel and local CSV input validation.

Observed defects:

- Shared numeric panel validation reached column dtype inspection before
  detecting duplicate asset labels, so selecting a duplicated label returned a
  DataFrame and produced an unclear `AttributeError`.
- The same validator accepted positive and negative infinity even though those
  values are not meaningful finite research observations.
- Strict long-price CSV loading checked explicit source-cell missingness before
  pivoting, but a sparse date-symbol grid could introduce `NaN` during the
  pivot and pass the default `allow_missing=False` contract.

Implementation:

- Duplicate asset labels are rejected explicitly before per-column dtype
  validation. Numeric panels now require each cell to be finite or a real
  `NaN`, preserving the existing missing-data behavior used by rolling factor
  calculations.
- Strict long-price loading now checks the completed pivoted panel and reports
  the first missing date, value field, and asset. `allow_missing=True` remains
  the explicit permissive path for intentionally sparse panels.
- Focused regressions cover duplicate labels, both signs of infinity, preserved
  `NaN`, strict sparse-pivot rejection, and explicit sparse-pivot preservation.

No feature formulas, signal dates, execution timing, portfolio accounting,
private-data boundaries, vendor access, or live-trading behavior changed.

---

## 2026-07-10 - Drift-Aware Portfolio Accounting

Stage: simulated backtester correctness repair.

Observed defect:

- The backtester forward-filled target weights between rebalance dates. When
  assets earned different returns, this held weights constant without recording
  trades, which was economically equivalent to free daily rebalancing.
- The benchmark `zero_return` fallback filled both a missing date and the first
  valid post-gap return with zero, so `[100, missing, 102]` ended at `1.00`
  instead of `1.02`.
- Review of the first repair found that close-time fixed costs were still
  charged as a fraction of beginning-period value. After a positive held-asset
  return, this understated both transaction-cost and fixed-slippage impacts.
- The backtester allowed net period growth of zero after trading costs, leaving
  a zero-valued equity curve with positive holdings instead of failing.

Implementation:

- Portfolio weights now drift through close-to-close asset returns. On a
  scheduled rebalance, turnover is the sum of absolute changes between drifted
  pre-trade weights and the new target; on other dates turnover is zero.
- The existing turnover convention remains undivided, so a complete switch
  between two assets has turnover `2.0`.
- The benchmark diagnostic fallback forward-fills only from observations
  already available, preserves a prior observation outside the strategy index,
  then recognizes the cumulative move when data resumes.
- Fixed-bps transaction costs and slippage are charged against post-return
  portfolio value and converted to beginning-period return impacts before they
  are deducted. Precomputed volume-aware impact remains an already-scaled
  return-impact input and is not rescaled.
- Net growth at or below zero after all trading-cost components now raises with
  the first exhausted date before an equity curve is produced.
- A two-asset divergent-return regression test distinguishes the corrected
  `2.50` buy-and-hold path from the prior `2.25` constant-weight path and checks
  the `0.60` rebalance turnover against drifted weights.
- A benchmark regression test checks `[1.00, 1.00, 1.02]` across a one-date
  gap, and a separate test preserves a `100` observation before the strategy
  index so a later `102` observation ends at `1.02` without future filling.
- A divergent-return/full-switch test checks transaction cost `0.04`, fixed
  slippage `0.02`, and final equity `1.9109` after a 100% held-asset gain.
  Separate fixed-cost and precomputed-impact tests require explicit failure
  when a cost impact of `1.0` exhausts the portfolio.
- Affected committed synthetic reports, logs, and registry values were
  regenerated. Those values remain synthetic diagnostics, not market or
  profitability evidence.

Needs follow-up:

- The standalone volume-aware slippage diagnostic still derives candidate
  trade weights from target changes. A separate scoped contract change should
  accept explicit per-asset trade weights from a drift-aware portfolio path
  before that helper is treated as execution-accounting evidence.

---

## 2026-06-29 - EODHD Limited Factor Diagnostics Brief

Stage: private-output-only neutral diagnostics brief.

Changed files:

- `research/eodhd_limited_factor_diagnostics_brief.py`
- `tests/test_eodhd_limited_factor_diagnostics_brief.py`
- `docs/eodhd_limited_factor_diagnostics_brief_checkpoint.md`
- `docs/current_handoff.md`
- `docs/engineering_log.md`
- `docs/decision_log.md`
- `CHANGELOG.md`
- `docs/repo_map.md`

Private outputs:

- `<private_data_root>/eodhd_first_dry_run/LIMITED_FACTOR_DIAGNOSTICS_BRIEF.json`
- `<private_data_root>/eodhd_first_dry_run/LIMITED_FACTOR_DIAGNOSTICS_BRIEF.md`

Implementation:

- Added a narrow research runner that reads the private limited review JSON,
  readiness review JSON, and experiment log JSON, then writes deterministic
  JSON plus a concise Markdown brief.
- The brief reports only factor coverage, factor missingness, IC, Rank IC,
  quantile spread, split labels, factor count, date range, and row counts.
- Direction, magnitude, and split consistency are neutral diagnostic labels.
- Added focused synthetic/temp-file tests only; no private data was committed.

Private generation evidence:

- Factors briefed: 2.
- Split labels: test, train, and validation.
- Asset rows: 21320.
- Benchmark rows: 2132.
- Symbol coverage: 11.
- Date range: 2018-01-02 to 2026-06-26.
- Private brief output sensitive-marker scan: 0 hits.

Guardrails:

- No raw CSV/JSON files were copied into the repository.
- No private market data was committed.
- No data was fetched or downloaded.
- No vendor API, token, credential, or `.env` file was used.
- No strategy, backtest, portfolio construction, PnL, Sharpe, drawdown,
  trading metric, investment recommendation, performance interpretation,
  profitability claim, alpha claim, or trading-readiness claim was made.

Next safe stage:

- Decide whether another metadata-only methodology/data-readiness checkpoint is
  needed before any broader research interpretation.

---

## 2026-06-28 - EODHD Limited Factor Diagnostics Review

Stage: private-output-only limited factor diagnostics review.

Changed files:

- `research/eodhd_limited_factor_diagnostics_review.py`
- `tests/test_eodhd_limited_factor_diagnostics_review.py`
- `docs/eodhd_limited_factor_diagnostics_review_checkpoint.md`
- `docs/current_handoff.md`
- `docs/engineering_log.md`
- `docs/decision_log.md`
- `CHANGELOG.md`
- `docs/repo_map.md`

Private outputs:

- `<private_data_root>/eodhd_first_dry_run/LIMITED_FACTOR_DIAGNOSTICS_REVIEW.json`
- `<private_data_root>/eodhd_first_dry_run/LIMITED_FACTOR_DIAGNOSTICS_REVIEW.md`

Implementation:

- Added a narrow research runner that reads the private dry-run summary,
  experiment log, and readiness review, then writes deterministic JSON plus a
  concise Markdown limited review.
- The runner summarizes only factor coverage, factor missingness, IC, Rank IC,
  quantile spread, and split labels.
- Added focused synthetic/temp-file tests only; no private data was committed.

Private generation evidence:

- Factors reviewed: 2.
- Split labels: test, train, and validation.
- Asset rows: 21320.
- Benchmark rows: 2132.
- Symbol coverage: 11.
- Date range: 2018-01-02 to 2026-06-26.
- Private limited-review output sensitive-marker scan: 0 hits.

Guardrails:

- No raw CSV/JSON files were copied into the repository.
- No private market data was committed.
- No data was fetched or downloaded.
- No vendor API, token, credential, or `.env` file was used.
- No strategy, backtest, portfolio construction, PnL, Sharpe, drawdown,
  trading metric, investment recommendation, performance interpretation,
  profitability claim, alpha claim, or trading-readiness claim was made.

Next safe stage:

- Decide whether another metadata-only methodology/data-readiness checkpoint is
  needed before any broader research interpretation.

---

## 2026-06-28 - EODHD Factor Diagnostics Readiness Review

Stage: private-output-only readiness review for the EODHD factor diagnostics
workflow.

Changed files:

- `research/eodhd_factor_diagnostics_readiness_review.py`
- `tests/test_eodhd_factor_diagnostics_readiness_review.py`
- `docs/eodhd_factor_diagnostics_readiness_review_checkpoint.md`
- `docs/current_handoff.md`
- `docs/engineering_log.md`
- `docs/decision_log.md`
- `CHANGELOG.md`
- `docs/repo_map.md`

Private outputs:

- `<private_data_root>/eodhd_first_dry_run/FACTOR_DIAGNOSTICS_READINESS_REVIEW.json`
- `<private_data_root>/eodhd_first_dry_run/FACTOR_DIAGNOSTICS_READINESS_REVIEW.md`

Implementation:

- Added a narrow research runner that reads the private factor diagnostics
  experiment log and dry-run summary, then writes deterministic JSON plus a
  concise Markdown readiness review.
- The readiness field is deliberately named
  `ready_for_limited_factor_diagnostics_review`; it does not use trading,
  strategy, alpha, or live-use readiness language.
- Added focused synthetic/temp-file tests only; no private data was committed.

Private generation evidence:

- `ready_for_limited_factor_diagnostics_review`: `True`.
- Asset rows: 21320.
- Benchmark rows: 2132.
- Symbol coverage: 11.
- Date range: 2018-01-02 to 2026-06-26.
- Private readiness output sensitive-marker scan: 0 hits.

Guardrails:

- No raw CSV/JSON files were copied into the repository.
- No private market data was committed.
- No data was fetched or downloaded.
- No vendor API, token, credential, or `.env` file was used.
- No strategy, backtest, portfolio construction, PnL, Sharpe, drawdown,
  trading metric, performance interpretation, profitability claim, alpha claim,
  or trading-readiness claim was made.

Next safe stage:

- A future limited factor-diagnostics review may inspect diagnostics only
  within the no-strategy/no-performance boundary.

---

## 2026-06-28 - EODHD Factor Diagnostics Experiment Log

Stage: private-output-only experiment-log/readiness handoff for the completed
EODHD factor diagnostics dry run.

Changed files:

- `research/eodhd_factor_diagnostics_experiment_log.py`
- `tests/test_eodhd_factor_diagnostics_experiment_log.py`
- `docs/eodhd_factor_diagnostics_experiment_log_checkpoint.md`
- `docs/current_handoff.md`
- `docs/engineering_log.md`
- `docs/decision_log.md`
- `CHANGELOG.md`
- `docs/repo_map.md`

Private outputs:

- `<private_data_root>/eodhd_first_dry_run/FACTOR_DIAGNOSTICS_EXPERIMENT_LOG.json`
- `<private_data_root>/eodhd_first_dry_run/FACTOR_DIAGNOSTICS_EXPERIMENT_LOG.md`

Implementation:

- Added a narrow research runner that parses the private factor diagnostics
  dry-run summary, validates private output paths under the private bundle, and
  writes deterministic JSON plus a concise Markdown handoff.
- Reads only the input CSV `date` columns to record the already-validated date
  range; it does not recompute factor diagnostics or inspect raw CSV contents.
- Added focused synthetic/temp-file tests only; no private data was committed.

Private generation evidence:

- Asset rows: 21320.
- Benchmark rows: 2132.
- Symbol coverage: 11.
- Date range: 2018-01-02 to 2026-06-26.
- Private experiment-log output sensitive-marker scan: 0 hits.

Guardrails:

- No raw CSV/JSON files were copied into the repository.
- No private market data was committed.
- No data was fetched or downloaded.
- No vendor API, token, credential, or `.env` file was used.
- No strategy, backtest, portfolio construction, PnL, Sharpe, drawdown,
  trading metric, performance interpretation, profitability claim, alpha claim,
  or trading-readiness claim was made.

Next safe stage:

- Complete a real-data readiness review before any factor diagnostic values are
  interpreted.

---

## 2026-06-28 - EODHD Factor Diagnostics Dry Run

Stage: private-output-only EODHD local CSV factor diagnostics dry run.

Changed files:

- `research/eodhd_factor_diagnostics_dry_run.py`
- `tests/test_eodhd_factor_diagnostics_dry_run.py`
- `docs/eodhd_factor_diagnostics_dry_run_checkpoint.md`
- `docs/current_handoff.md`
- `docs/engineering_log.md`
- `docs/decision_log.md`
- `CHANGELOG.md`
- `docs/repo_map.md`

Private output:

- `<private_data_root>/eodhd_first_dry_run/FACTOR_DIAGNOSTICS_DRY_RUN_SUMMARY.md`

Implementation:

- Reused existing strict loaders:
  `load_ohlcv_csv(..., require_adjusted_close=True)` and
  `load_benchmark_price_csv(..., value_column="adjusted_close")`.
- Reused existing feature helpers: `alpha_009` and `alpha_012`.
- Reused existing diagnostics: IC, Rank IC, quantile spread, and chronological
  train/validation/test split helpers.
- Added focused synthetic tests only; no private data was committed.

Private dry-run evidence:

- Asset rows: 21320.
- Benchmark rows: 2132.
- Symbol coverage: 11.
- Alpha#009 coverage: 21270 valid observations and 50 missing observations.
- Alpha#012 coverage: 21310 valid observations and 10 missing observations.
- Split labels: train, validation, and test.
- IC, Rank IC, and quantile-spread diagnostic dates were non-empty in each
  split for both factors.
- Private summary sensitive-marker scan: 0 hits.

Guardrails:

- No raw CSV/JSON files were copied into the repository.
- No private market data was committed.
- No data was fetched or downloaded.
- No vendor API, token, credential, or `.env` file was used.
- No strategy, backtest, portfolio construction, PnL, Sharpe, drawdown,
  trading metric, performance interpretation, profitability claim, alpha claim,
  or trading-readiness claim was made.

Validation note:

- The private dry run is executed with `PYTHONPATH=src .venv/bin/python -m
  research.eodhd_factor_diagnostics_dry_run`, matching the repo's local script
  import pattern in this environment.

Next safe stage:

- Prepare a real-data readiness review or experiment-log handoff before any
  factor diagnostic values are interpreted.

---

## 2026-06-28 - EODHD Data-Quality Diagnostics Checkpoint

Stage: documentation-only checkpoint for the completed private EODHD
no-performance data-quality diagnostics dry run.

Changed files:

- `docs/eodhd_data_quality_diagnostics_checkpoint.md`
- `docs/current_handoff.md`
- `docs/engineering_log.md`
- `docs/decision_log.md`
- `CHANGELOG.md`
- `docs/repo_map.md`

Private evidence reviewed:

- `<private_data_root>/eodhd_first_dry_run/DATA_QUALITY_DIAGNOSTICS_DRY_RUN_SUMMARY.md`

Aggregate diagnostics evidence recorded:

- Coverage: 11/11 symbols.
- Rows: 21320 asset rows and 2132 benchmark rows.
- Date range: 2018-01-02 to 2026-06-26 for assets and benchmark.
- Calendar alignment: 0 partial asset-coverage dates, 0 missing benchmark
  dates, and 0 extra benchmark dates.
- Data-quality counts: 0 duplicate date-symbol rows, 0 missing required
  values, 0 non-positive price rows, 0 negative volume rows, 0 zero-volume
  rows, 0 invalid OHLC rows, 0 full-row stale indicators, and 52 unchanged
  adjusted-close indicators.
- Private summary sensitive-marker scan: 0 hits.

Guardrails:

- No raw CSV/JSON files were copied into the repository.
- No private market data was committed.
- No data was fetched or downloaded.
- No vendor API, token, credential, or `.env` file was used.
- No source, tests, research scripts, reports, loaders, backtester, metrics,
  factor logic, or generated outputs were changed.
- No factors, signals, IC, Rank IC, quantile spreads, strategy runs, backtests,
  returns, portfolio metrics, profitability claims, alpha claims, or
  trading-readiness claims were made.

Next safe stage:

- Prepare a docs-only factor-diagnostics plan before computing any real-data
  factor diagnostics. Keep performance interpretation and all trading-readiness
  language out of scope.

---

## 2026-06-28 - EODHD Loader Smoke Checkpoint And Diagnostics Dry Run Plan

Stage: documentation-only checkpoint for the completed private EODHD
validation-only loader smoke test plus the next diagnostics dry-run plan.

Changed files:

- `docs/eodhd_loader_smoke_checkpoint_and_diagnostics_dry_run_plan.md`
- `docs/current_handoff.md`
- `docs/engineering_log.md`
- `docs/decision_log.md`
- `CHANGELOG.md`
- `docs/repo_map.md`

Private evidence reviewed:

- `<private_data_root>/eodhd_first_dry_run/LOADER_SMOKE_TEST_SUMMARY.md`

Aggregate loader-smoke evidence recorded:

- Existing strict loaders were used:
  `load_ohlcv_csv(..., require_adjusted_close=True)` and
  `load_benchmark_price_csv(..., value_column="adjusted_close")`.
- Coverage: 11/11 symbols including SPY.US benchmark.
- Date range: 2018-01-02 to 2026-06-26 for assets and benchmark.
- Rows: 21320 asset rows and 2132 benchmark rows.
- Counts: 0 duplicate date-symbol rows, 0 missing required values,
  0 non-positive price values, 0 negative volume rows, 0 zero-volume rows,
  0 invalid OHLC rows, 0 missing benchmark dates, and 0 extra benchmark dates.
- Private summary sensitive-marker scan: 0 hits.

Guardrails:

- No raw CSV/JSON files were copied into the repository.
- No private market data was committed.
- No data was fetched or downloaded.
- No vendor API, token, credential, or `.env` file was used.
- No source, tests, research scripts, reports, loaders, backtester, metrics,
  factor logic, or generated outputs were changed.
- No strategy, factor-performance calculation, backtest, return
  interpretation, profitability claim, alpha claim, or trading-readiness claim
  was made.

Next safe stage:

- A no-performance diagnostics dry run may summarize data-quality, coverage,
  calendar, missingness, stale-row, zero-volume, adjustment-policy, and
  survivorship caveats only. Stop before factor, signal, return, IC, Rank IC,
  quantile-spread, backtest, or performance interpretation.

---

## 2026-06-28 - EODHD Local CSV Loader Smoke Test Plan

Stage: documentation-only plan for the next private EODHD local CSV loader
smoke test.

Changed files:

- `docs/eodhd_local_csv_loader_smoke_test_plan.md`
- `docs/current_handoff.md`
- `docs/engineering_log.md`
- `docs/decision_log.md`
- `CHANGELOG.md`
- `docs/repo_map.md`

Scope:

- Use existing strict loaders only in the next stage.
- Inspect only schema, row counts, date ranges, symbol coverage, missing and
  duplicate counts, invalid-value counts, OHLC consistency, and SPY benchmark
  alignment.
- Write any loader-smoke-test summary only under
  `<private_data_root>/eodhd_first_dry_run`.

Guardrails:

- No raw CSV/JSON files were copied into the repository.
- No private market data was committed.
- No data was fetched or downloaded.
- No vendor API or credential was used.
- No source, tests, research scripts, reports, loaders, backtester, metrics,
  factor logic, or generated outputs were changed.
- No strategy, factor-performance calculation, backtest, performance
  interpretation, profitability claim, or trading-readiness claim was made.

Next safe stage:

- Run the validation-only loader smoke test against the private normalized
  EODHD CSV files and write a private summary only. Stop before any
  implementation change, experiment-log interpretation, strategy run, factor
  output, or performance language.

---

## 2026-06-27 - EODHD Local CSV Validation Handoff

Stage: documentation-only handoff for the private EODHD local CSV
validation-only dry run.

Changed files:

- `docs/eodhd_local_csv_validation_handoff.md`
- `docs/current_handoff.md`
- `docs/engineering_log.md`
- `docs/decision_log.md`
- `CHANGELOG.md`
- `docs/repo_map.md`

Private evidence reviewed:

- `<private_data_root>/eodhd_first_dry_run/LOCAL_CSV_READINESS_INTAKE_SUMMARY.md`
- `<private_data_root>/eodhd_first_dry_run/VALIDATION_ONLY_DRY_RUN_SUMMARY.md`

Aggregate validation evidence recorded:

- Provider/source: EODHD EOD Historical Data All World.
- Coverage: 11/11 symbols including SPY.US benchmark.
- Date range: 2018-01-02 to 2026-06-26.
- Rows: 21320 universe rows and 2132 benchmark rows.
- Checks: schema pass, benchmark alignment pass, 0 missing required values,
  0 duplicate date-symbol rows, 0 bad date rows, 0 bad price rows,
  0 bad volume rows, and 0 credential-marker scan hits.

Guardrails:

- No raw CSV/JSON files were copied into the repository.
- No private market data was committed.
- No data was fetched or downloaded.
- No vendor API or credential was used.
- No strategy, factor-performance calculation, backtest, performance
  interpretation, profitability claim, or trading-readiness claim was made.

Next safe stage:

- Documentation/test-plan or validation-only loader smoke test only. Stop
  before strategy or performance interpretation until a reviewed experiment-log
  handoff records sample splits, cost/slippage assumptions, point-in-time
  universe status, benchmark policy, and EODHD adjustment-policy decisions.

---

## 2026-06-24 - Local CSV Validation-Only Dry Run Intake Checklist

This documentation-only stage adds
`docs/local_csv_validation_dry_run_intake_checklist.md` as a concise
user-facing checklist for preparing a future user-provided local CSV
validation-only dry run. It summarizes the required files, accepted schemas,
minimum columns, metadata, GitHub exclusions, Codex inspection boundary, and
ready prompt before any private files are read.

The handoff is updated to route the next safe stage to metadata-first readiness
intake only after the user supplies the declared bundle and metadata.

Validation passed with full pytest, compileall for `src`, `tests`, and
`research`, repo map refresh, `git diff --check`, and guardrail grep. The
guardrail grep matches were documentation prohibitions, caveats, and stop
conditions only.

This stage does not modify source code, tests, research scripts, generated
reports/logs, data files, CSV loaders, backtester behavior, metrics behavior,
factor formulas, diagnostics helpers, LEAN code, real-data access, vendor APIs,
credentials, live/paper trading, brokerage/order logic, or profitability
language.

---

## 2026-06-23 - Local CSV Readiness Input Checkpoint

This documentation-only stage adds
`docs/local_csv_readiness_input_checkpoint.md` so the readiness boundary is
explicit about what the user must provide before any future local CSV research
run can be interpreted as real-market evidence. The checkpoint lists the
required scope statement, metadata-only inventory, schema map, readiness audit,
experiment handoff draft, and explicit approval boundary, plus stop conditions
for provenance, schema, point-in-time alignment, benchmark, split,
cost/slippage, privacy, credential, and profitability-framing issues.

The handoff is updated to point future continuations at metadata-only
readiness intake if the user supplies the package, or a narrow
documentation/test-plan clarification if the user asks to continue without
local data.

Validation passed with full pytest, compileall for `src`, `tests`, and
`research`, repo map refresh, `git diff --check`, and guardrail grep. The
guardrail grep matches were documentation prohibitions, caveats, and stop
conditions only.

This stage does not modify source code, tests, research scripts, generated
reports/logs, data files, CSV loaders, backtester behavior, metrics behavior,
factor formulas, diagnostics helpers, LEAN code, real-data access, vendor APIs,
credentials, live/paper trading, brokerage/order logic, or profitability
language.

---

## 2026-06-23 - Post Local Fixture Roadmap Reconciliation

This documentation-only stage refreshes `docs/current_roadmap_gap_refresh.md`
after the synthetic and committed-local-fixture robustness/reporting sequence
completed through generated outputs. The roadmap now treats additional
synthetic output as non-default and routes the next default boundary to
user-provided local CSV readiness inputs before any real-data interpretation.

The handoff is updated to point future continuations at readiness inputs or a
documentation-only readiness-gate clarification if the user asks to continue
without local data.
Validation passed with full pytest, compileall for `src`, `tests`, and
`research`, repo map refresh, and `git diff --check`.

This stage does not modify source code, tests, research scripts, generated
reports/logs, data files, CSV loaders, backtester behavior, metrics behavior,
factor formulas, diagnostics helpers, LEAN code, real-data access, vendor APIs,
credentials, live/paper trading, brokerage/order logic, or profitability
language.

---

## 2026-06-23 - Local Fixture Configured-Case Generated-Output Refresh

This generated-output stage refreshes the committed synthetic local CSV fixture
Markdown report and JSON experiment log through the existing opt-in
configured-case summary path. The refreshed artifacts now show every configured
fixture case across train, validation, and test splits, including invalid rows
with `insufficient_metric_observations`.

The report/log keep transaction-cost, fixed-slippage, volume-aware slippage
mode, and zero-slippage diagnostic fields separate. The fields are diagnostic
metadata only; no cost or slippage model is applied to returns. The experiment
registry was regenerated by the same workflow command but did not change
because its current schema does not surface configured-case diagnostics.
Validation passed with configured-output artifact assertions, focused local
fixture workflow tests, full pytest, compileall for `src`, `tests`, and
`research`, and `git diff --check`.

This stage changes generated synthetic fixture artifacts and workflow notes
only. It does not modify behavior code, tests, CSV loaders, backtester
behavior, metrics behavior, factor formulas, diagnostics helpers, data files,
LEAN code, real-data access, vendor APIs, credentials, live/paper trading,
brokerage/order logic, or profitability language.

---

## 2026-06-23 - Opt-In Local Fixture Configured-Case Report/Log Support

This implementation stage wires the existing configured-case summary discipline
into the committed synthetic local CSV fixture workflow's optional output path.
`run_local_csv_fixture_workflow_demo()` now accepts an opt-in flag that adds an
all-case, all-split configured fixture summary to ad hoc Markdown reports and
JSON experiment logs. The default path stays unchanged so committed generated
reports, JSON logs, and the registry are not refreshed in this PR.

The summary reports `alpha_009` and `alpha_012` fixture cases across train,
validation, and test splits. Insufficient split rows remain visible with
`insufficient_metric_observations`; transaction-cost, fixed-slippage,
volume-aware slippage mode, and zero-slippage diagnostic fields remain separate
diagnostic fields and are not applied to returns.

Focused tests cover deterministic row ordering, invalid-row preservation,
Markdown output, JSON output counts, invalid reasons, and the `alpha_012`
validation coverage row. Validation passed with focused local fixture workflow
tests, full pytest, compileall for `src`, `tests`, and `research`, and
`git diff --check`. This stage does not modify CSV loaders, backtester
behavior, metrics behavior, factor formulas, diagnostics helpers, committed
generated reports/logs, data files, LEAN code, real-data access, vendor APIs,
credentials, live/paper trading, brokerage/order logic, or profitability
language.

---

## 2026-06-23 - Protected PR Merge Governance Update

This workflow-control stage updates the repository staged workflow so Codex no
longer has to stop for manual merge after every PR. The new policy keeps PRs,
branch protection, required checks, required reviews, and merge queues as the
gate. It permits GitHub auto-merge or normal protected PR merge only when risk
is not high or unclear, GitHub PR metadata verifies `minqiyang` as author/head
owner, protection is verifiable, checks pass or auto-merge handles pending
checks, no required review is pending, and changed-file scope matches the
declared stage.

The update explicitly forbids direct-pushing or direct-merging to `main`,
bypassing protection/rulesets/checks/reviews/merge queue, and using
`gh pr merge --admin`. It preserves the paused external PR gate rule for
ineligible, blocked, high-risk, unclear, or unverified PRs.

This stage is workflow/documentation-only. It does not modify source code,
tests, research scripts, generated reports/logs, data files, loaders,
backtester behavior, metrics behavior, factor logic, diagnostics helpers,
LEAN code, real-data access, vendor APIs, credentials, live/paper trading,
brokerage/order logic, or profitability language.

---

## 2026-06-22 - Local Fixture Robustness Support Checkpoint

This implementation stage adds a pure configured-case summary helper for the
committed synthetic local CSV fixture workflow. The helper produces
deterministic all-case, all-split rows, keeps invalid or missing split rows
visible with reasons, and keeps transaction-cost, fixed-slippage, volume-aware
slippage mode, and zero-slippage diagnostic fields separately inspectable.

Focused tests cover configured row ordering, missing split preservation,
invalid-case preservation, caveat retention, and separate cost/slippage fields.
The stage does not regenerate committed Markdown reports, JSON experiment logs,
or the experiment registry.

Environment note: after migration, `python` is not on `PATH`; `/usr/bin/python3`
does not have `pytest` or `pandas`; and `<home>/.local/bin/pytest`
runs under Python 3.9 without `pandas`. An ignored `.venv` was created from the
Codex bundled Python and given only the missing test runner/dependency pieces
needed for focused validation. See `docs/troubleshooting_log.md` for the
failure-to-workaround chain.

Validation:

- Ignored `.venv` focused pytest passed for
  `tests/test_local_csv_fixture_workflow_demo.py` with 15 tests.
- Direct bundled-Python helper assertion passed with six all-case/all-split
  rows.
- Bundled-Python `compileall` passed for
  `research/local_csv_fixture_workflow_demo.py` and
  `tests/test_local_csv_fixture_workflow_demo.py`.
- `git diff --check` passed.
- Full pytest has not been run in this migrated Mac environment.

This stage does not modify data files, generated reports/logs, loaders,
backtester behavior, metrics behavior, factor logic, real-data access, vendor
APIs, credentials, live/paper trading, brokerage/order logic, or profitability
language.

---

## 2026-06-12 - Paused External PR Gate Governance Update

This workflow-control stage tightens the repository's PR gate behavior after
automatic goal continuations produced repeated pause messages for the same open
or not-verified-merged PR gate.

Root cause:

- Existing governance said to pause after one current-state check, but did not
  define the gate as a terminal external-wait state for the current
  continuation.
- The rule also did not prescribe the exact forced-response behavior when the
  UI or active-goal system resumes without a user-stated merge, resume, or
  inspect instruction.

Fix:

- `AGENTS.md`, `.agents/skills/staged-quant-workflow/SKILL.md`, and
  `docs/codex_long_running_controller.md` now require a paused external PR gate
  state after the first concise gate report.
- Automatic continuations without explicit user merge/resume/inspect input must
  not query GitHub, repeat gate reports, print repeated pause notes, rerun
  validation, mark complete, or mark blocked merely because the same external
  PR remains pending.
- If a response is forced during that state, the only allowed response is
  `Waiting for PR #X to merge; no checks run.`

This stage is documentation/workflow-only. It does not modify source code,
tests, research scripts, generated reports, data, loaders, backtester behavior,
metrics behavior, factor logic, diagnostics helpers, real-data access, vendor
APIs, credentials, live/paper trading, brokerage/order logic, or profitability
language.

---

## 2026-06-12 - Local Fixture Robustness Report Refresh Plan

This documentation-only stage adds a reviewed plan for applying the
all-case, split-aware synthetic robustness reporting discipline to the
committed synthetic local CSV fixture workflow before any fixture workflow,
test, research-script, or generated-output changes.

The plan records the current local fixture boundary, required future inputs,
all-case and all-split reporting behavior, invalid-row preservation,
missing/zero/stale/incomplete volume stop conditions, invalid notional and
target-weight handling, separately inspectable transaction-cost,
fixed-slippage, and volume-aware diagnostic fields, future tests, required
report/log fields, and explicit non-goals.

Validation before this plan branch:

- `python -m pytest -q` passed with 501 tests after syncing `main` at PR #109.
- `python -m compileall src tests research` passed after syncing `main` at
  PR #109.

Branch validation is pending for this stage.

This stage is documentation-only. It does not modify source code, tests,
research scripts, generated reports/logs, data loaders, backtester behavior,
metrics behavior, factor logic, diagnostics helpers, LEAN code, real-data
access, vendor APIs, credentials, live/paper trading, brokerage/order logic,
or profitability language.

---

## 2026-06-12 - Post Synthetic Robustness Generated-Output Checkpoint

This documentation-only checkpoint records the state after PR #108 merged the
synthetic split-aware robustness Markdown report, JSON experiment log, and
refreshed experiment registry.

The checkpoint preserves the reviewed sequence from plan, deterministic
all-case implementation, opt-in report/log support, PR-gate governance, and
committed generated artifacts. It also records remaining gaps before any
local-fixture robustness refresh or user-provided local CSV interpretation:
the all-case split summary format has not yet been mapped to committed local
fixtures, no real-data IC/Rank IC or benchmark-relative study exists, and
readiness/provenance gates still block user-data interpretation.

Validation before this checkpoint branch:

- `python -m pytest -q` passed with 501 tests after syncing `main` at PR #108.
- `python -m compileall src tests research` passed after syncing `main` at
  PR #108.

Checkpoint branch validation:

- Markdown fence checks passed for the checkpoint and updated workflow docs.
- Guardrail text checks confirmed no-real-data, no-vendor-API,
  no-live-trading, no-order-execution, and no-profitability boundaries.
- Scope review found no `src/`, `tests/`, `research/`, `reports/`, or `lean/`
  changes.
- `python -m pytest -q` passed with 501 tests.
- `python -m compileall src tests research` passed.
- `python scripts/repo_map.py` ran.
- `git diff --check` passed before commit.

This stage is documentation-only. It does not modify source code, tests,
research scripts, generated reports/logs, data loaders, backtester behavior,
metrics behavior, factor logic, diagnostics helpers, LEAN code, real-data
access, vendor APIs, credentials, live/paper trading, brokerage/order logic,
or profitability language.

---

## 2026-06-12 - Synthetic Robustness Generated Output Refresh

This generated-output stage commits the default Markdown report, JSON
experiment log, and refreshed experiment registry for the synthetic
split-aware robustness demo after the report/log support path was reviewed and
merged.

The refresh calls the explicit `write_outputs=True` path for
`research.synthetic_split_robustness_demo` and then regenerates the synthetic
experiment registry from committed JSON logs. The committed report preserves
the all-case split summary, invalid/insufficient-case table, synthetic-only
caveats, no-real-data/no-trading guardrails, and separately inspectable
cost/slippage assumptions. The JSON log records three configured cases, nine
all-case rows, three invalid-case rows, empty metrics, and
`volume_aware_slippage_mode` as `absent`.

Validation:

- `python -m pytest tests/test_synthetic_split_robustness_demo.py -q` passed
  with 13 tests.
- Direct JSON/report content checks confirmed the expected experiment id,
  experiment type, reported/invalid case counts, nine all-case rows, three
  invalid-case rows, empty metrics, `volume_aware_slippage_mode=absent`, and
  required caveat strings.
- `python -m pytest -q` passed with 501 tests.
- `python -m compileall src tests research` passed.
- `python scripts/repo_map.py` ran.
- `.\scripts\audit-skills.ps1` passed.
- `git diff --check origin/main..HEAD` passed.

This stage does not modify source code, tests, research scripts, data loaders,
backtester behavior, metrics behavior, factor logic, diagnostics helpers, LEAN
code, real-data access, vendor APIs, credentials, live/paper trading,
brokerage/order logic, or profitability language.

---

## 2026-06-12 - PR Gate Pause Rule Refresh

This workflow-control stage updates the project PR-gate rules so future
continuations pause after one current-state check when a previous-stage PR is
not verified merged.

The rule prevents repeated PR polling, protection checks, review checks,
auto-merge reclassification, baseline validation, or next-stage startup while
the same PR gate remains open, closed-unmerged, unknown, or otherwise unproven
merged. A merged PR still requires the normal `main` fast-forward and baseline
validation before any next stage begins.

This stage changes only workflow documentation and the project staged workflow
Skill. It does not modify source code, tests, research scripts, generated
reports/logs, data access, strategy logic, backtester behavior, metrics, real
data fetching, vendor APIs, credentials, live/paper trading, brokerage/order
logic, or profitability language.

---

## 2026-06-12 - Synthetic Robustness Report/Log Support

This implementation stage adds opt-in Markdown report and JSON experiment-log
support to `research/synthetic_split_robustness_demo.py` after PR #105 added
the deterministic all-case summary.

The report/log support keeps output writing explicit through `write_outputs`.
Default module execution still runs the synthetic demo without creating
committed generated artifacts. The Markdown report includes input artifacts,
split windows, parameter grid, all-case split summary, invalid/insufficient
cases, benchmark/cost/slippage assumptions, and guardrails. The JSON log uses
the existing deterministic experiment-log helper and records empty metrics,
all-case diagnostics, invalid-case diagnostics, caveats, and separately
inspectable cost, fixed-slippage, and volume-aware-slippage assumptions.

Validation:

- `python -m pytest tests/test_synthetic_split_robustness_demo.py -q` passed
  with 13 tests after updating one wording assertion to match the revised
  opt-in output caveat.
- `python -m research.synthetic_split_robustness_demo` passed without creating
  default report/log files.
- `python -m pytest -q` passed with 501 tests.
- `python -m compileall src tests research` passed.
- `python scripts/repo_map.py` ran and produced no `docs/repo_map.md` diff.
- `git diff --check` passed.
- `.\scripts\audit-skills.ps1` passed.

This stage does not refresh committed generated reports/logs, modify source
package modules, change CSV loader behavior, change factor formulas, change
existing diagnostics helpers, change backtester behavior, change metrics
logic, access private data, fetch real data, add vendor APIs, add credentials,
add live or paper trading scope, add brokerage integration, add order
execution, change LEAN runtime behavior, calibrate market impact, or add
profitability language.

---

## 2026-06-12 - Synthetic Split-Aware Robustness Demo

This implementation stage adds `research/synthetic_split_robustness_demo.py`
and focused tests after the reviewed synthetic robustness validation plan.

The demo reuses the existing deterministic split-aware synthetic factor and
forward-return panels, then reports every configured signal case across train,
validation, and test windows. The default cases are an identity signal, inverse
signal, and constant invalid signal. The summary is sorted by stable case and
split order, includes every case/split row, preserves missing values, records
invalid reasons for undefined IC/Rank IC diagnostics, and keeps assumptions for
benchmark, costs, fixed-bps slippage, volume-aware slippage, portfolio
construction, and backtest integration separately inspectable.

Assumption: this PR deliberately avoids generated report/log changes so the
review can focus on deterministic all-case implementation and tests. A later
stage can add report/log output or committed generated artifacts if explicitly
scoped.

Validation:

- `python -m pytest tests/test_synthetic_split_robustness_demo.py -q` passed
  with 10 tests.
- `python -m research.synthetic_split_robustness_demo` passed without writing
  outputs.
- `python -m pytest -q` passed with 498 tests.
- `python -m compileall src tests research` passed.
- `python scripts/repo_map.py` refreshed `docs/repo_map.md`.
- `git diff --check` passed.
- `.\scripts\audit-skills.ps1` passed.
- Guardrail grep found only prohibition, caveat, and test assertion wording.

This stage does not modify source package modules, generated reports/logs, CSV
loader behavior, factor formulas, existing diagnostics helpers, backtester
behavior, metrics logic, private data, real-data access, vendor APIs,
credentials, live or paper trading scope, brokerage integration, order
execution, LEAN runtime behavior, market-impact calibration, or profitability
language.

---

## 2026-06-12 - Synthetic Robustness And Split-Aware Validation Plan

This documentation-only stage adds
`docs/synthetic_robustness_validation_plan.md` after the roadmap refresh
identified robustness and split-aware validation policy as the next blocker.

Assumption: after PR #103 merged and synced `main` passed baseline validation,
the next safe stage was a plan for robustness reporting, not implementation,
generated-output refresh, real-data interpretation, or LEAN/runtime work.

The plan defines required inputs, chronological split policy, all-case
robustness reporting behavior, missing-data and insufficient-window stop
conditions, future deterministic test coverage, future experiment-log fields,
and future Markdown report fields. It keeps fixed-bps transaction costs,
fixed-bps slippage, and volume-aware diagnostics or precomputed impacts
separately inspectable.

Validation:

- `python -m pytest -q` passed with 488 tests.
- `python -m compileall src tests research` passed.
- `python scripts/repo_map.py` refreshed `docs/repo_map.md` for the new plan.
- `git diff --check` passed.
- `.\scripts\audit-skills.ps1` passed.
- Guardrail grep found only existing prohibition, caveat, and policy wording.

This stage does not modify source code, tests, research scripts, generated
reports/logs, CSV loader behavior, factor formulas, diagnostics semantics,
backtester behavior, metrics logic, private data, real-data access, vendor
APIs, credentials, live or paper trading scope, brokerage integration, order
execution, LEAN runtime behavior, market-impact calibration, or profitability
language.

---

## 2026-06-12 - Post-Volume-Aware Roadmap Gap Refresh

This documentation-only stage refreshes `docs/current_roadmap_gap_refresh.md`
after the split, liquidity, fixed-bps slippage, volume-aware diagnostic,
precomputed-impact, generated-log, and checkpoint stages.

Assumption: after PR #102 merged, no open PR gate remained, and synced `main`
passed baseline validation, the next safe stage was the checkpoint-recommended
roadmap refresh, not source code, tests, research-script changes,
generated-output changes, real-data workflows, or LEAN/runtime work.

The refreshed roadmap records the current implementation traceability,
remaining original-goal gaps, guardrail state, and recommended next roadmap.
The next recommended PR-sized stage is a documentation-only synthetic
robustness and split-aware validation plan before any implementation or
generated-output refresh.

Validation:

- `python -m pytest -q` passed with 488 tests.
- `python -m compileall src tests research` passed.
- `python scripts/repo_map.py` ran and produced no `docs/repo_map.md` diff.
- `git diff --check` passed.
- `.\scripts\audit-skills.ps1` passed.

This stage does not modify source code, tests, research scripts, generated
reports/logs, CSV loader behavior, factor formulas, diagnostics semantics,
backtester behavior, metrics logic, private data, real-data access, vendor
APIs, credentials, live or paper trading scope, brokerage integration, order
execution, LEAN runtime behavior, market-impact calibration, or profitability
language.

---

## 2026-06-11 - Post Precomputed Volume-Aware Slippage Checkpoint

This documentation-only checkpoint records the completed PR #98 through
PR #101 sequence for volume-aware slippage backtester integration:
documentation-only design, documentation-only test plan, precomputed-impact
implementation, and synthetic generated-log refresh.

Assumption: after PR #101 merged and synced `main` passed baseline validation,
the next safe stage was the handoff-recommended checkpoint, not new code,
research-script changes, generated-output changes, real-data workflows, or
LEAN/runtime work.

`docs/post_precomputed_volume_aware_slippage_checkpoint.md` records the
baseline, completed implementation and generated-log state, guardrail review,
remaining gaps, and recommended next roadmap. The recommendation is a
documentation-only post-volume-aware roadmap gap refresh because
`docs/current_roadmap_gap_refresh.md` predates several completed split,
liquidity, fixed-bps slippage, volume-aware diagnostic, precomputed-impact, and
generated-log stages.

This stage does not modify source code, tests, research scripts, generated
reports/logs, CSV loader behavior, factor formulas, diagnostics semantics,
backtester behavior, metrics logic, private data, real-data access, vendor
APIs, credentials, live or paper trading scope, brokerage integration, order
execution, LEAN runtime behavior, market-impact calibration, or profitability
language.

Validation:

- `python -m pytest -q` passed with 488 tests.
- `python -m compileall src tests research` passed.
- `python scripts/repo_map.py` refreshed `docs/repo_map.md` for the new
  checkpoint document.
- `git diff --check origin/main..HEAD` passed.
- `.\scripts\audit-skills.ps1` passed.

---

## 2026-06-11 - Synthetic Volume-Aware Slippage Generated-Log Refresh

This generated-output stage refreshes the committed synthetic experiment logs
after PR #100 added the default `total_volume_aware_slippage_cost_impact`
metric to the local backtester result metrics.

Assumption: after PR #100 merged and synced `main` passed baseline validation,
the next safe stage was the handoff-recommended generated-output review or
refresh for synthetic/local-fixture artifacts, not source code, tests, research
script behavior, real-data workflows, or LEAN/runtime work.

`python research\synthetic_momentum_demo.py` completed and refreshed the
synthetic momentum experiment log. Direct file invocation of
`research\synthetic_combined_score_backtest_demo.py` and
`research\synthetic_multifactor_parameter_sweep.py` failed with
`ModuleNotFoundError: No module named 'research'` because those scripts import
package-qualified `research.*` modules. Rerunning them as
`python -m research.synthetic_combined_score_backtest_demo` and
`python -m research.synthetic_multifactor_parameter_sweep` completed
successfully. No source or research-script changes were needed.

Only these committed synthetic JSON experiment logs changed:

- `reports/experiment_logs/synthetic_momentum_demo.json`
- `reports/experiment_logs/synthetic_combined_score_backtest_demo.json`

Both now include `total_volume_aware_slippage_cost_impact: 0.0` in the metrics
payload. The synthetic parameter sweep produced no committed diff, and no
Markdown report or experiment-registry file changed.

This stage does not modify source code, tests, research scripts, CSV loader
behavior, factor formulas, diagnostics semantics, backtester behavior, metrics
logic, private data, real-data access, vendor APIs, credentials, live or paper
trading scope, brokerage integration, order execution, LEAN runtime behavior,
market-impact calibration, or profitability language.

Validation:

- `python -m pytest -q` passed with 488 tests.
- `python -m compileall src tests research` passed.
- `python scripts/repo_map.py` ran and produced no `docs/repo_map.md` diff.
- `git diff --check origin/main..HEAD` passed.
- `.\scripts\audit-skills.ps1` passed.

---

## 2026-06-11 - Precomputed Volume-Aware Slippage Backtester Integration

This code-changing stage implements the reviewed precomputed-impact boundary
for volume-aware slippage without moving OHLCV or rolling dollar-volume
calculation into the backtester.

Assumption: after PR #99 merged and synced `main` passed baseline validation,
the next safe stage was the narrow implementation described by
`docs/volume_aware_slippage_backtester_integration_test_plan.md`, with
deterministic tests in the same PR and no generated-output refresh.

`run_long_only_backtest()` now keeps `volume_aware_slippage_mode` at
`diagnostic_only` by default. A caller may explicitly use
`apply_precomputed_impact` with an aligned precomputed impact series and
required audit metadata. Applied impact is recorded in a separate
`volume_aware_slippage_costs` series, included in total trading impact, and
reported through a separate metric while fixed transaction costs and fixed-bps
slippage remain separately inspectable.

The implementation rejects invalid impact indexes, missing or negative impact
values, missing required metadata, invalid modes, and positive fixed-bps
slippage combined with positive applied volume-aware impact. Tests also cover
the integration path where `calculate_volume_aware_slippage_diagnostics()`
feeds the precomputed boundary from outside the backtester.

This stage does not modify data loaders, feature logic, diagnostics helper
behavior, research scripts, generated reports, real-data access, vendor APIs,
credentials, live or paper trading scope, brokerage integration, order
execution, LEAN runtime behavior, market-impact calibration, or profitability
language.

---

## 2026-06-11 - Volume-Aware Slippage Backtester Integration Test Plan

This documentation-only stage defines the test coverage required before any
future implementation applies volume-aware slippage to simulated local
backtester returns.

Assumption: after PR #98 merged and `main` was synced, the next safe stage is a
test plan, not source code changes, test file changes, research script changes,
generated report changes, backtester integration, or metrics changes.

`docs/volume_aware_slippage_backtester_integration_test_plan.md` records the
required unit tests, integration tests, failure-mode tests, edge-case expected
behavior, zero-slippage diagnostic behavior, separate inspection requirements,
future result/audit fields, experiment-log/report fields, guardrail tests,
stop conditions, and the recommended next PR-sized stage.

The plan keeps helper calculation outside the backtester for the first future
implementation, keeps `diagnostic_only` as default, and requires deterministic
tests in the same PR as any later precomputed-impact implementation.

This stage does not modify source code, tests, research scripts, generated
reports, CSV loader behavior, factor formulas, diagnostics semantics,
backtester behavior, metrics, private data, real-data access, vendor APIs,
credentials, live or paper trading scope, brokerage integration, order
execution, LEAN runtime behavior, market-impact modeling, or profitability
language.

---

## 2026-06-11 - Volume-Aware Slippage Backtester Integration Design

This documentation-only stage defines whether and how the existing
volume-aware slippage diagnostic helper could later affect simulated local
backtester net returns.

Assumption: after PR #97 merged and `main` was synced, the next safe stage is a
design boundary, not source code changes, test changes, research script
changes, generated report changes, or backtester integration.

`docs/volume_aware_slippage_backtester_integration_design.md` records the
problem statement, diagnostic-only rationale, required inputs, recommended
future precomputed-impact integration shape, return/cost/audit semantics,
strict defaults and stop conditions, required tests, experiment-log/report
fields, non-goals, and the recommended next PR-sized stage.

The design recommends keeping `diagnostic_only` as the default and deferring
any `run_long_only_backtest()` integration until a separate test-plan stage is
reviewed. If implemented later, the first integration should pass a validated,
date-aligned `portfolio_slippage_impact` series and audit metadata into the
backtester or wrapper rather than making the backtester own OHLCV validation.

This stage does not modify source code, tests, research scripts, generated
reports, CSV loader behavior, factor formulas, diagnostics semantics,
backtester behavior, metrics, private data, real-data access, vendor APIs,
credentials, live or paper trading scope, brokerage integration, order
execution, LEAN runtime behavior, market-impact modeling, or profitability
language.

---

## 2026-06-11 - Post Local Fixture Slippage Output Refresh Checkpoint

This documentation-only checkpoint records the repository state after PR #94
refreshed the synthetic local CSV fixture generated outputs and PRs #95/#96
added and refined the context-budget retrieval policy.

Assumption: after syncing `main` to PR #96, verifying no open PR gates, and
passing baseline validation, the next safe stage is a checkpoint before any
backtester net-return integration design. It is not source code changes, CSV
loader changes, research script changes, generated report changes,
user-provided local CSV interpretation, or LEAN/runtime work.

`docs/post_local_fixture_slippage_output_refresh_checkpoint.md` records the
reviewed baseline, completed volume-aware slippage design/helper/smoke/output
refresh sequence, diagnostic-only boundary, remaining gaps, guardrail review,
and recommended next roadmap. The recommendation is a documentation-only
volume-aware slippage backtester integration design after this checkpoint is
reviewed and merged.

`docs/current_handoff.md` now routes future continuations through this
checkpoint PR, and `docs/repo_map.md` is refreshed because a docs file was
added.

This stage does not modify source code, tests, research scripts, generated
reports, CSV loader behavior, factor formulas, diagnostics semantics,
backtester behavior, metrics, private data, real-data access, vendor APIs,
credentials, live or paper trading scope, brokerage integration, order
execution, LEAN runtime behavior, market-impact modeling, or profitability
language.

---

## 2026-06-11 - Context Budget Policy For Staged Workflow

This workflow-control update adds a context-budget and retrieval policy to the
long-running controller and staged workflow Skill after a continuation
encountered tool-output truncation while reading too much context at once.

The policy limits first-pass context to the handoff, repo map, governing agent
rules, project spec, controller, and staged workflow Skill; defines a
retrieval ladder from git/PR state through targeted log searches; discourages
parallel broad reads of long logs, reports, experiment JSON, and checkpoint
documents; and requires targeted rereads after truncation.

Follow-up refinement: the short-entry files are now explicitly maintained as
retrieval controls. `docs/current_handoff.md` should stay around 100-200 lines,
`docs/repo_map.md` should remain an index rather than history, and long logs
plus `CHANGELOG.md` should be accessed by tail, keyword search, stats, or small
line ranges by default.

This stage changes workflow documentation and logs only. It does not modify
source code, tests, research scripts, generated reports, CSV loader behavior,
backtester behavior, metrics, alpha files, normalization, combination,
diagnostics, `PROJECT_SPEC.md`, real-data access, vendor APIs, credentials,
trading scope, order execution, or profitability language.

---

## 2026-06-10 - Local Fixture Slippage Generated-Output Refresh

This generated-output refresh syncs the committed synthetic local CSV fixture
report, JSON experiment log, and experiment registry after PR #92 added the
volume-aware slippage smoke diagnostic and PR #93 recorded the checkpoint.

Assumption: after PR #93 merged and no open PR gate remained, the next safe
stage was the checkpoint-recommended generated-output refresh, not source code
changes, backtester net-return integration, user-provided local CSV
interpretation, or LEAN/runtime work.

`python research/local_csv_fixture_workflow_demo.py` was run from the project
root. It uses committed synthetic fixtures under
`tests/fixtures/local_csv_loader_smoke` and updates:

- `reports/local_csv_fixture_workflow_demo.md`
- `reports/experiment_logs/local_csv_fixture_workflow_demo.json`
- `reports/experiment_registry.md`

The refreshed artifacts now include the volume-aware slippage smoke diagnostic
assumptions, participation and rejected/cap counts, and caveats that the
diagnostic is not applied to returns and is not a trading-cost conclusion.

This stage does not modify source code, tests, research scripts, CSV loader
behavior, factor formulas, diagnostics semantics, backtester behavior, metrics,
private data, real-data access, vendor APIs, credentials, live or paper trading
scope, brokerage integration, order execution, LEAN runtime behavior,
market-impact modeling, or profitability language.

Validation before PR creation:

- `python -m pytest -q` - 478 passed before the refresh branch.
- `python -m compileall src tests research` - passed before the refresh branch.
- Full final validation is recorded in the PR summary after the final gate.

---

## 2026-06-09 - Post Volume-Aware Slippage Smoke Checkpoint

This documentation-only checkpoint records the repository state after PR #92
merged the committed synthetic local CSV fixture smoke diagnostic for
volume-aware slippage.

Assumption: after syncing `main` to PR #92 and verifying no open PR gates,
the next safe stage is a checkpoint, not generated-output refresh,
backtester net-return integration, user-provided local CSV interpretation,
or LEAN/runtime work. The checkpoint should make the next step explicit before
any committed reports/logs are regenerated.

`docs/post_volume_aware_slippage_smoke_checkpoint.md` now records the reviewed
baseline, completed design/helper/smoke sequence, diagnostic-only boundary,
remaining gaps, guardrail review, and recommended next roadmap. The
recommendation is a narrow synthetic local CSV fixture generated-output
refresh so committed report/log artifacts reflect the new smoke diagnostic.

`docs/decision_log.md` records the durable decision to refresh local fixture
generated outputs before considering any backtester slippage integration.
`docs/current_handoff.md` is updated so future continuations pause at this
checkpoint PR and, after merge, route to the generated-output refresh stage.

This stage does not modify source code, tests, research scripts, generated
reports, CSV loader behavior, factor formulas, diagnostics semantics,
backtester behavior, metrics, private data, real-data access, vendor APIs,
credentials, live or paper trading scope, brokerage integration, order
execution, LEAN runtime behavior, market-impact modeling, or profitability
language.

Validation before PR creation:

- `python -m pytest -q` - 478 passed.
- `python -m compileall src tests research` - passed.
- Full final validation is recorded in the PR summary after the final gate.

---

## 2026-06-09 - Local Fixture Volume-Aware Slippage Smoke Diagnostic

This code milestone wires the reviewed volume-aware slippage diagnostic helper
into the committed synthetic local CSV fixture workflow as a smoke diagnostic
only.

Assumption: after PR #91 merged and no open PR gate remained, the next safe
stage was the handoff-recommended synthetic/local-fixture smoke diagnostic
that reports participation and rejected/cap counts only. It should not
integrate volume-aware slippage into backtester net returns, generated
performance interpretation, real-data workflows, LEAN runtime behavior, or
trading/execution code.

`research/local_csv_fixture_workflow_demo.py` now builds a tiny deterministic
two-date target-weight panel from complete synthetic OHLCV fixture rows, calls
`calculate_volume_aware_slippage_diagnostics()`, and stores a reduced smoke
summary containing trade count, trade weight/notional, max participation,
missing/zero/zero-window rejection counts, total rejected-capacity count, and
participation-cap breach count. The workflow intentionally does not report or
apply candidate slippage impact to returns.

`tests/test_local_csv_fixture_workflow_demo.py` now verifies the fixed target
weights, date/asset alignment, helper invocation, deterministic participation
summary, Markdown report caveats, JSON experiment-log diagnostics, and
invalid slippage-smoke config rejection.

This stage does not modify `src/backtest/portfolio.py`,
`src/backtest/metrics.py`, the CSV loader, alpha formulas, normalization,
combination, diagnostics helpers, generated reports, user data, real-data
access, vendor APIs, credentials, live or paper trading scope, brokerage
integration, order execution, or profitability language.

Validation before PR creation:

- `python -m pytest -q tests/test_local_csv_fixture_workflow_demo.py` - 14
  passed.
- `python -m pytest -q tests/test_volume_aware_slippage.py` - 17 passed.
- Full validation recorded in the PR summary after the final gate.

Troubleshooting note: this stage also recorded an output-truncation and patch
context recovery chain in `docs/troubleshooting_log.md`. The final
implementation used capped reads and smaller patches.

---

## 2026-06-09 - Volume-Aware Slippage Diagnostic Helper

This code milestone adds a standalone synthetic-only diagnostic helper for
volume-aware slippage assumptions after PR #90's design gate merged.

Assumption: the next safe stage is a narrow helper and deterministic tests, not
backtester net-return integration, generated-output refresh, local CSV
interpretation, or LEAN/runtime work. The helper should make notional,
liquidity lag, participation, missing-data, zero-volume, and cap assumptions
explicit before any later stage decides whether those diagnostics should
affect simulated returns.

`src/backtest/slippage.py` now exposes
`calculate_volume_aware_slippage_diagnostics()` and
`VolumeAwareSlippageDiagnostics`. The helper calculates target-weight trade
changes, lagged rolling dollar volume, trade notional, participation,
candidate asset-level slippage basis points, asset-level slippage impact, and
portfolio-level slippage impact. It requires explicit `portfolio_notional`,
uses rolling dollar volume shifted by `volume_lag`, and raises by default for
missing capacity, non-positive capacity, incomplete or zero-volume windows,
participation above cap, invalid target weights, and invalid parameters.

`tests/test_volume_aware_slippage.py` adds hand-calculated deterministic
coverage for the diagnostic calculation, lagged capacity rather than same-day
volume, required notional, warm-up capacity failures, missing price/volume,
zero-volume windows, zero lagged dollar volume, participation caps, panel
alignment, target-weight validation, invalid parameters, and forbidden import
guardrails.

This stage does not modify `src/backtest/portfolio.py`,
`src/backtest/metrics.py`, research scripts, generated reports, CSV loader
behavior, factor formulas, diagnostics semantics, private data, real-data
access, execution behavior, live or paper trading scope, brokerage
integration, order execution, LEAN runtime behavior, market-impact modeling,
or profitability language.

Validation:

- `python -m pytest -q tests/test_volume_aware_slippage.py` - 17 passed.
- `python -m pytest -q` - 478 passed.
- `python -m compileall src tests research` - passed.
- `python scripts/repo_map.py` - wrote `docs/repo_map.md`.
- `git diff --check` - passed with only Windows LF/CRLF notices.

Warning recovery:

- Original implementation used `.fillna(False)` on the shifted
  `positive_volume_window` boolean mask.
- Consequence: focused tests passed, but pandas emitted a `FutureWarning`
  about silent downcasting on `.fillna`, which could become brittle in a
  future pandas release.
- Evidence: `python -m pytest -q tests/test_volume_aware_slippage.py` reported
  17 passed with warnings from `src/backtest/slippage.py`.
- Investigation: the shifted rolling-window mask can carry missing values and
  object dtype after lagging. The helper only needs to treat literal `True` as
  valid capacity.
- Final fix: replace `.fillna(False)` with `.eq(True)`, avoiding silent
  downcasting while keeping missing values ineligible.
- Verification: focused helper tests were rerun and passed without warnings;
  full pytest also passed with 478 tests.
- Prevention: prefer explicit boolean comparisons for lagged nullable masks
  instead of relying on pandas fill/downcast behavior.

---

## 2026-06-09 - Volume-Aware Slippage Design Gate

This documentation-only design stage defines the boundary for any future
volume-aware slippage work after the fixed-bps slippage sequence and
token-efficient workflow controls merged.

Assumption: after PR #89 merged and the open-PR gate was clear, the current
handoff and checkpoint documents still identify volume-aware slippage design
as the next safe repository-internal stage. The correct next step is not a
helper implementation, generated-output refresh, local CSV interpretation, or
LEAN/runtime integration.

`docs/volume_aware_slippage_design.md` now records the required future input
contract, lagged liquidity-reference policy, candidate participation and
slippage-impact semantics, portfolio-notional requirement, zero/missing/stale
volume policy, participation-cap policy, adjustment-policy constraints,
future reporting fields, required tests, module alignment, and risks.

`docs/decision_log.md` records the durable decision that volume-aware slippage
requires explicit lagged dollar-volume, notional, missing-data, cap, and
adjustment-policy semantics before code. `docs/current_handoff.md` is updated
so the next continuation starts from the current post-PR #89 state.
`CHANGELOG.md` records the user-visible design document addition.

This stage does not modify source code, tests, research scripts, generated
reports, CSV loader behavior, factor formulas, diagnostics semantics,
backtester behavior, metrics, private data, real-data access, execution
behavior, live or paper trading scope, brokerage integration, order execution,
LEAN runtime behavior, market-impact modeling, or profitability language.

Validation:

- `python -m pytest -q` - 461 passed.
- `python -m compileall src tests research` - passed.
- `python -m compileall lean` - passed.
- `.\scripts\audit-skills.ps1` - passed for 2 Skill files.
- `python scripts/repo_map.py` - wrote `docs/repo_map.md`.
- `git diff --check` - passed with only Windows LF/CRLF notices.

---

## 2026-06-09 - Token-Efficient Codex Workflow Controls

This documentation and workflow-tooling milestone adds a short durable handoff
and capped-output rules so future staged Codex runs can spend less context on
stable repository state while preserving review quality.

Assumption: after PR #88 merged, the next safe stage is workflow-control only.
The current open-PR gate was clear at branch creation, and no research source,
tests, research scripts, generated reports, CSV loader, backtester, metrics,
alpha files, normalization, combination, diagnostics, LEAN code, real-data
access, broker/order behavior, credentials, or `PROJECT_SPEC.md` changes are
needed to improve Codex context discipline.

`docs/current_handoff.md` now provides the first-read project state summary.
`scripts/repo_map.py` reads repository paths and writes only
`docs/repo_map.md`, skipping cache/build directories, generated reports, and
large artifacts by default. `AGENTS.md`, the long-running controller, and the
staged workflow Skill now require handoff-first startup, capped output for
unknown large commands, targeted inspection of temp-file captures when full
output is needed, and no full generated-report or large-log printing by
default.

Validation before commit:

- `python -m pytest -q` - 461 passed.
- `python -m compileall src tests research` - passed.
- `.\scripts\audit-skills.ps1` - passed for 2 Skill files.
- `python scripts/repo_map.py` - wrote `docs/repo_map.md`.
- `git diff --check` - passed before commit.

Workflow recovery:

- Original assumption: the GitHub connector could create the PR after the
  branch was pushed.
- Consequence: PR creation stopped on the connector path.
- Evidence: the connector returned `403 Resource not accessible by
  integration`.
- Investigation: `gh repo view` confirmed the canonical repository is
  `minqiyang/equity-factor-research` with base branch `main`, and the branch
  had already pushed successfully.
- Correction attempt and final fix: used the documented GitHub CLI fallback
  with a temp Markdown body file, and `gh pr create` opened ready-for-review
  PR #89.
- Verification: the PR URL was returned by `gh`; future runs should continue
  to fall back to `gh pr create` when the connector returns this 403.

---

## 2026-06-09 - Post Slippage And Cost Checkpoint

This documentation checkpoint records the repository state after the fixed-bps
slippage design, implementation, and synthetic report/log refresh merged.

Assumption: after PR #87 merged, the previous checkpoint's recommended
slippage/cost sequence is complete. The safest next stage is not a direct
volume-aware implementation and not a user-provided local CSV run. The safe
repository-internal stage is a checkpoint that marks fixed-bps slippage as
reflected in code and generated synthetic outputs, then routes any broader
slippage work through a new design gate.

`docs/post_slippage_cost_checkpoint.md` now records the current review
baseline, completed slippage/cost state, remaining original-goal gaps,
guardrail review, and recommended next roadmap. It recommends a
documentation-only volume-aware slippage design before any helper,
backtester-extension, generated-output, or local CSV interpretation stage.

`docs/decision_log.md` records the durable decision to require a
volume-aware slippage design before implementation. `CHANGELOG.md` records the
user-visible checkpoint addition.

This stage does not modify source code, tests, research scripts, generated
reports, CSV loader behavior, factor formulas, diagnostics semantics,
backtester behavior, metrics, private data, real-data access, execution
assumptions, live or paper trading scope, brokerage integration, order
execution, LEAN runtime behavior, volume-aware slippage implementation,
market-impact modeling, or profitability language.

Validation:

- `python -m pytest -q` - 461 passed.
- `python -m compileall src tests research` - passed.
- `git diff --check` - passed with only Windows LF/CRLF notices.

---

## 2026-06-09 - Synthetic Backtest Slippage Report/Log Refresh

This generated-output milestone refreshes the synthetic backtest demos after
the fixed-bps slippage backtester extension merged.

Assumption: after `run_long_only_backtest()` began exposing separate
transaction cost, slippage, and total trading impact fields, generated
synthetic backtest reports and JSON logs should no longer say slippage is "not
separately modeled." The safest next stage is to update synthetic outputs only,
preserving the existing default `slippage_bps=0.0` as an explicit diagnostic
simplification rather than changing synthetic return paths.

Updated synthetic backtest generators now carry `slippage_bps` in their config,
pass it into the local backtester, record the fixed-bps cost and slippage model
names, record `zero_cost_or_slippage_is_diagnostic`, and include total
slippage cost impact and total trading cost impact in reports/logs. The
experiment registry was regenerated from the updated JSON logs so the registry
shows current fixed-bps cost/slippage assumptions.

`docs/simulated_slippage_cost_assumption_design.md` and
`docs/quantconnect_lean_plan.md` were narrowly refreshed so current roadmap and
planning documents no longer say local slippage is unimplemented. The LEAN plan
still distinguishes local target-weight turnover friction from LEAN
order/fill-level fee and slippage models.

This stage does not change backtester logic, factor formulas, CSV loaders,
local user-data handling, generated private data, real-data access, live or
paper trading scope, brokerage integration, order execution, LEAN runtime
behavior, volume-aware slippage, market-impact modeling, or profitability
language.

Validation:

- `python -m pytest -q tests/test_synthetic_momentum_demo.py tests/test_synthetic_combined_score_backtest_demo.py tests/test_synthetic_multifactor_parameter_sweep.py tests/test_experiment_registry.py` - 27 passed.
- `python -m pytest -q` - 461 passed.
- `python -m compileall src tests research` - passed.
- `git diff --check` - passed with only Windows LF/CRLF notices.

---

## 2026-06-09 - Fixed-Bps Slippage Backtester Extension

This code milestone implements the narrow fixed-basis-point slippage extension
designed in `docs/simulated_slippage_cost_assumption_design.md`.

Assumption: after the slippage and cost assumption design merged, the next safe
code stage is the first fixed-bps implementation only. The implementation
should preserve the existing target-weight turnover model, keep transaction
cost and slippage as separate impact series, keep total trading impact
inspectable, and avoid volume-aware slippage, market impact, generated report
updates, real data, broker fills, order execution, or performance
interpretation.

`run_long_only_backtest()` now accepts `slippage_bps` with default `0.0`.
Slippage impact is calculated as target-weight turnover times
`slippage_bps / 10000`, separately from `transaction_cost_bps`, and both are
deducted from simulated net returns. `BacktestResult` now exposes
`slippage_costs` and `total_trading_costs` in addition to the existing
`transaction_costs`. Backtest assumptions now record the cost model, slippage
model, `slippage_bps`, and whether a zero cost or zero slippage setting is a
diagnostic simplification.

`calculate_basic_metrics()` now records total transaction cost impact, total
slippage cost impact, and total trading cost impact when the relevant series
are supplied. Focused tests cover separate transaction cost and slippage
deduction, zero-cost or zero-slippage diagnostic labeling, first-row slippage
impact with `signal_lag_periods=0`, positive combined impact, and validation
that negative `slippage_bps` raises.

This stage does not modify research scripts, generated reports, CSV loader
behavior, factor formulas, diagnostics semantics, private data, real-data
access, live or paper trading scope, brokerage integration, order execution,
LEAN runtime behavior, volume-aware slippage, market-impact modeling, or
profitability language.

Validation:

- `python -m pytest -q tests/test_backtest_portfolio.py` - 17 passed.
- `python -m pytest -q` - 461 passed.
- `python -m compileall src tests research` - passed.
- `git diff --check` - passed with only Windows LF/CRLF notices.

---

## 2026-06-09 - Simulated Slippage And Cost Assumption Design

This documentation milestone defines the reviewed boundary for future local
backtester cost and slippage expansion.

Assumption: after the post-local-CSV-fixture audit rehearsal checkpoint merged,
the safest repository-internal next stage is not a code change. The current
backtester has deterministic target-weight turnover costs through
`transaction_cost_bps`, but it does not separately represent slippage or market
impact. A design gate keeps transaction cost, slippage, zero-slippage
diagnostics, market-impact caveats, experiment-log fields, and future tests
reviewable before source code changes.

`docs/simulated_slippage_cost_assumption_design.md` now records current
backtester semantics, non-goals, definitions, design principles, a proposed
fixed-basis-point slippage boundary, deferred volume-aware slippage and market
impact scope, future experiment-log fields, required tests, module alignment,
risks, and recommended next stages.

`docs/decision_log.md` records the durable decision to require this design
before cost/slippage implementation. `CHANGELOG.md` records the user-visible
documentation addition.

This stage does not modify source code, tests, research scripts, generated
reports, CSV loader behavior, factor formulas, diagnostics semantics,
backtester behavior, metrics, private data, real-data access, execution
assumptions, live or paper trading scope, brokerage integration, order
execution, or profitability language.

Validation is rerun before the associated PR is committed and opened.

---

## 2026-06-08 - Post Local CSV Fixture Audit Rehearsal Checkpoint

This documentation milestone records the repository state after the committed
synthetic local CSV fixture readiness audit rehearsal merged.

Assumption: no user-provided local CSV bundle, completed user-data checklist,
completed inventory review, completed readiness audit report, or prepared
user-data `EXPERIMENT_LOG.md` entry is available in the current repository
context. The next safe stage is therefore not a real local CSV smoke run. The
safe repository-internal stage is a checkpoint that closes the local CSV
readiness-artifact sequence for now and selects the next non-user-data
roadmap item.

`docs/post_local_csv_fixture_audit_rehearsal_checkpoint.md` now records the
post-PR #83 review baseline, completed local CSV readiness artifacts, remaining
user-data gates, original-goal gaps, guardrail review, and recommended next
stage. It recommends a documentation-only simulated slippage and cost
assumption design before any backtester cost/slippage code changes.

This stage does not modify source code, tests, research scripts, generated
reports, CSV loader behavior, factor formulas, diagnostics semantics,
backtester behavior, metrics, private data, real-data access, execution
assumptions, live or paper trading scope, brokerage integration, order
execution, or profitability language.

Validation is rerun before the associated PR is committed and opened.

---

## 2026-06-08 - Local CSV Fixture Readiness Audit Rehearsal

This documentation milestone fills the manual local CSV readiness audit report
format using the already-committed synthetic local CSV fixture workflow.

Assumption: after the post-readiness-gates checkpoint merged, no user-provided
local CSV bundle, completed user-data checklist, or completed user-data audit
is available. The next safe repository-internal stage is therefore not a real
local CSV smoke run. A synthetic-only audit rehearsal can still move the
project forward by proving that the new audit report format can represent
known fixture evidence, issue levels, limitations, and gate decisions without
crossing into user-data interpretation.

`docs/local_csv_fixture_readiness_audit_rehearsal.md` now records the audit
identity, fixture input inventory, schema and loader evidence, provenance and
adjustment policy, universe and benchmark review, date-alignment review,
sample split and execution assumptions, low issue register, gate decision, and
experiment-log handoff for the committed synthetic fixture workflow.

This stage does not modify source code, tests, research scripts, generated
reports, CSV loader behavior, factor formulas, diagnostics semantics,
backtester behavior, metrics, private data, real-data access, execution
assumptions, live or paper trading scope, brokerage integration, order
execution, or profitability language.

Validation is rerun before the associated PR is committed and opened.

---

## 2026-06-08 - Post Local CSV Readiness Gates Checkpoint

This documentation milestone records the repository state after the local CSV
study checklist, metadata-only inventory dry-run validator, committed synthetic
fixture rehearsal, and manual readiness audit report template merged.

Assumption: after PR #81 merged, the next safe stage is not an actual
user-provided local CSV smoke run because no user-supplied local CSV bundle,
completed scope statement, completed checklist, completed readiness audit
report, or local CSV `EXPERIMENT_LOG.md` entry exists in the repository
context. The safest PR-sized stage is a checkpoint that distinguishes
"readiness gates are available" from "a user-provided dataset is ready for
interpretation."

`docs/post_local_csv_readiness_gates_checkpoint.md` now records the current
review baseline, completed local CSV readiness artifacts, readiness assessment,
remaining stop conditions, guardrail review, and recommended next stage under
two conditions: no user data available, or a future user-supplied local CSV
bundle available outside the repository.

This stage does not modify source code, tests, research scripts, generated
reports, CSV loader behavior, factor formulas, diagnostics semantics,
backtester behavior, metrics, private data, real-data access, execution
assumptions, live or paper trading scope, brokerage integration, order
execution, or profitability language.

Validation is rerun before the associated PR is committed and opened.

---

## 2026-06-08 - Local CSV Readiness Audit Report Template

This documentation milestone adds the next manual gate after the committed
synthetic fixture inventory rehearsal.

Assumption: the safest PR-sized next stage is still documentation-only. The
project already has a study checklist, metadata-only inventory dry-run
validator, and synthetic fixture rehearsal. The remaining stage named in the
user-provided local CSV plan is a manually fillable real-data readiness audit
report format that records evidence, high/medium/low issues, stop conditions,
and the final gate decision before any user-provided local CSV result is
interpreted.

`docs/local_csv_readiness_audit_report_template.md` now provides that report
format. It covers audit identity, redacted input inventory, schema and loader
validation evidence, provenance and adjustment policy, universe and benchmark
review, date alignment and timing, sample splits, parameter policy, costs,
slippage, issue register, gate decision, experiment-log handoff, and final stop
statements. The template explicitly states that local CSV diagnostics are not
profitability evidence and that unresolved high or medium issues stop
interpretation.

This stage does not modify source code, tests, research scripts, generated
reports, CSV loader behavior, factor formulas, diagnostics semantics,
backtester behavior, metrics, private data, real-data access, execution
assumptions, live or paper trading scope, brokerage integration, order
execution, or profitability language.

Validation is rerun before the associated PR is committed and opened.

---

## 2026-06-08 - Local CSV Fixture Inventory Dry-Run Rehearsal

This code-and-report milestone connects the local CSV inventory dry-run
validator to the committed synthetic fixture workflow.

Assumption: after the metadata-only inventory validator merged, the safest
PR-sized next stage is a synthetic fixture rehearsal of the user-provided
local CSV research plan. The rehearsal should prove that declared local CSV
inventory metadata can be reviewed and reported before loader output is
interpreted, while still avoiding user-provided files, downloads, vendor APIs,
credentials, trading behavior, and profitability language.

`research/local_csv_fixture_workflow_demo.py` now builds a metadata-only
inventory declaration for the committed synthetic adjusted-close, benchmark,
and OHLCV fixtures and runs `validate_local_csv_inventory()` before loading
those fixtures. The workflow result, Markdown report, and JSON sidecar log now
include redacted inventory review summaries and issue counts. The review
records metadata flags only; it does not store raw local paths in its result,
read files, check path existence, compute hashes, fetch data, or authorize
real-data interpretation.

`tests/test_local_csv_fixture_workflow_demo.py` now verifies the inventory
review has three declared inputs, no high/medium/low issues for the committed
synthetic fixture metadata, no raw-path field on review summaries, deterministic
review output, report/log inventory sections, helper reuse, and caveats.

The generated report and JSON experiment log were regenerated from committed
synthetic fixtures only. This stage does not modify CSV loader behavior, factor
formulas, diagnostics semantics, backtester behavior, metrics, private data,
real-data access, execution assumptions, live or paper trading scope,
brokerage integration, order execution, or profitability language.

Validation at the time of this entry:

```text
python -m pytest -q tests/test_local_csv_fixture_workflow_demo.py
14 passed
```

Full validation is rerun before the associated PR is committed and opened.

---

## 2026-06-08 - Local CSV Inventory Dry-Run Validator

This code milestone adds the next local CSV planning gate after the study
checklist template merged.

Assumption: the safest PR-sized next stage is a metadata-only dry-run
validator for a declared local CSV inventory. The helper should review the
declared file labels, schema labels, provenance fields, version/hash evidence,
known-manual-edit disclosure, remote path markers, and credential-like path
markers before any user file is loaded. It should not read files, check path
existence, compute file hashes, write reports, store raw paths in its review
result, fetch data, or interpret research output.

`src/data/local_csv_inventory.py` now exposes
`validate_local_csv_inventory()` plus redacted review, summary, and issue
dataclasses. The result deliberately stores per-input metadata flags rather
than raw local paths so later reports can cite inventory readiness without
leaking private filesystem details. High or medium issues keep the future
local CSV workflow stopped before loading or interpreting data.

`tests/test_local_csv_inventory.py` covers valid inventory metadata, raw-path
redaction, missing required fields, hash or hash-plan version evidence,
unknown schemas, remote paths, credential-like path markers, non-CSV path
warnings, redacted CSV placeholders, duplicate input names, invalid inventory
shape, and absence of file I/O, remote-data, vendor, broker, order, or live
trading imports.

This stage does not modify CSV loaders, factor helpers, diagnostics,
backtester behavior, metrics, research scripts, generated reports, strategy
logic, real data access, execution assumptions, live or paper trading scope,
brokerage integration, order execution, or profitability language.

Validation at the time of this entry:

```text
python -m pytest -q tests/test_local_csv_inventory.py
19 passed

python -m pytest -q
453 passed

python -m compileall src tests research
passed
```

Full validation is rerun before the associated PR is committed and opened.

---

## 2026-06-08 - Local CSV Study Checklist Template

This documentation milestone adds the first concrete checklist template after
the user-provided local CSV research plan merged.

Assumption: the safest PR-sized next stage is still documentation-only. The
project should prepare a reusable pre-run checklist before any stage loads,
validates, diagnoses, reports, or interprets user-provided local CSV files.

`docs/local_csv_study_checklist.md` now provides a copyable checklist for
scope, file inventory, schema mapping, provenance, adjustment policy,
validation evidence, universe and benchmark assumptions, feature timing,
sample splits, costs, slippage, readiness-audit summary, experiment-log
preparation, and final stop conditions. It is designed to be completed before
any user file is loaded, and it explicitly keeps downloads, vendor APIs,
credentials, live or paper trading, brokerage integration, order execution,
silent missing-data repair, and profitability language out of scope.

This stage does not modify source code, tests, research scripts, generated
reports, strategy logic, data access, execution assumptions, live or paper
trading scope, brokerage integration, order execution, or profitability
language.

Validation at the time of this entry:

```text
python -m pytest -q
434 passed

python -m compileall src tests research
passed
```

Full validation is rerun before the associated PR is committed and opened.

---

## 2026-06-08 - User-Provided Local CSV Research Plan

This documentation milestone defines the Stage 77 plan for future
user-provided local CSV research without loading user files or interpreting
real-data results.

Assumption: after the local CSV readiness checkpoint merged, the safest
PR-sized next stage is a documentation-only planning artifact. The project has
strict local loaders, committed synthetic fixtures, factor diagnostics,
liquidity eligibility, universe masks, universe-masked signals, and synthetic
backtest smoke coverage, but it still needs a clear local-file study plan
before any user-provided CSV result can be interpreted.

`docs/user_provided_local_csv_research_plan.md` now defines the intended
future workflow gates, local input bundle, scope statement template,
validation requirements, research design requirements, interpretation levels,
stop conditions, and next PR-sized stages. It keeps user-provided local CSV
work gated by provenance, schema validation, adjustment policy, universe
documentation, benchmark compatibility, sample splits, cost/slippage
assumptions, experiment logging, and the real-data readiness audit.

This stage does not modify source code, tests, research scripts, generated
reports, strategy logic, data access, execution assumptions, live or paper
trading scope, brokerage integration, order execution, or profitability
language.

Validation at the time of this entry:

```text
python -m pytest -q
434 passed

python -m compileall src tests research
passed
```

Full validation is rerun before the associated PR is committed and opened.

---

## 2026-06-07 - Local CSV Readiness Checkpoint

This documentation milestone records the local CSV readiness state after the
fixture workflow was updated with liquidity universe masks and
universe-masked signal audit counts.

Assumption: the safest PR-sized Stage 76 is a checkpoint before planning any
user-provided local CSV research. The project has enough synthetic and
committed-fixture infrastructure to define a future plan, but not enough
provenance, adjustment-policy, universe, benchmark, cost, slippage, or sample
split evidence to interpret real user-provided local CSV results.

`docs/local_csv_readiness_checkpoint.md` summarizes the current implemented
state, readiness assessment, guardrail review, stop conditions before
user-provided local CSV interpretation, and the recommended next stage:
documentation-only user-provided local CSV research planning.

This stage does not modify source code, tests, research scripts, generated
reports, strategy logic, data access, execution assumptions, live or paper
trading scope, brokerage integration, order execution, or profitability
language.

Validation at the time of this entry:

```text
python -m pytest -q
434 passed

python -m compileall src tests research
passed
```

Full validation is rerun before the associated PR is committed and opened.

---

## 2026-06-07 - Synthetic Masked-Signal Backtest Smoke Test

This test milestone added the first synthetic smoke check that passes
universe-masked signals into the existing long-only backtester after the
synthetic masked-signal adapter smoke test merged.

Assumption: the safest PR-sized Stage 74 is a focused test-only backtest smoke
check, not a new research script, report, experiment log, backtester rewrite,
portfolio-construction change, parameter study, or real-data workflow.

`tests/test_liquidity_masked_signal_backtest_smoke.py` now builds
deterministic synthetic price, volume, and raw-signal panels, computes lagged
ADV and dollar-volume eligibility, constructs a liquidity universe mask,
applies that mask to raw signals, and passes the masked signal panel to
`run_long_only_backtest()`. The test verifies the exact masked signals,
resulting holdings, aligned signal coverage, transaction-cost impact, and the
existing `signal_lag_periods=1` timing. A second test confirms that a current
rebalance uses the prior masked-signal row, so a same-date universe/signal
change does not affect the current rebalance.

This stage does not modify source helpers, backtester behavior, metrics,
loaders, research scripts, generated reports, real-data handling, vendor
access, credentials, live or paper trading, brokerage integration, order
execution, strategy parameters, reusable report outputs, or profitability
claims.

Validation at the time of this entry:

```text
python -m pytest -q tests/test_liquidity_masked_signal_backtest_smoke.py
2 passed
```

Full validation is rerun before the associated PR is committed and opened.

---

## 2026-06-07 - Local CSV Fixture Universe-Masked Signal Smoke Check

This code-and-report milestone updated the committed synthetic local CSV
fixture workflow after the synthetic masked-signal backtest smoke PR merged.

Assumption: the safest PR-sized Stage 75 is not another backtest, not a
portfolio-construction change, not a real-data workflow, and not a parameter
study. It is a narrow local-fixture wiring check that applies the reviewed
liquidity universe mask to an already-computed `alpha_009` signal panel and
records the resulting masked-signal audit counts.

`research/local_csv_fixture_workflow_demo.py` now calls
`apply_universe_mask_to_signals()` after constructing the synthetic fixture
liquidity universe. The resulting `masked_alpha_009_signals` panel keeps the
original signal only where the universe mask is `True`, turns ineligible cells
into missing values rather than zero scores, preserves existing signal missing
values, and records per-date raw valid signal counts, eligible universe
counts, valid masked signal counts, excluded-by-universe counts, missing signal
counts, and low-coverage dates.

The generated fixture report and JSON sidecar log now include a
universe-masked `alpha_009` signal smoke-check section. The output is a
signal-panel wiring diagnostic only. It does not rank assets, create weights,
run a backtest, create trades, compare benchmark returns, fetch real data,
connect to a broker, support live or paper trading, or make profitability
claims.

`tests/test_local_csv_fixture_workflow_demo.py` now verifies the masked signal
alignment, deterministic output, exact fixture masked-signal values, report
section, JSON diagnostics, helper reuse, caveats, and configuration
validation.

Validation at the time of this entry:

```text
python -m pytest -q tests/test_local_csv_fixture_workflow_demo.py
13 passed
```

Full validation is rerun before the associated PR is committed and opened.

---

## 2026-06-07 - Synthetic Masked-Signal Smoke Test

This test milestone added the first synthetic smoke check after the
universe-masked signal adapter merged.

Assumption: the safest PR-sized Stage 73 is an integration-style test that
proves the reviewed liquidity eligibility helpers, liquidity universe
constructor, and `apply_universe_mask_to_signals()` adapter compose into the
masked signal panel a future backtest would consume. It is not yet a backtest
stage, research-script update, generated-report stage, parameter study, or
real-data workflow.

`tests/test_liquidity_masked_signal_smoke.py` now builds deterministic
synthetic price, volume, and raw-signal panels. The smoke test computes lagged
ADV and dollar-volume eligibility masks, constructs a liquidity universe mask,
applies that mask to raw signals, and checks the exact universe mask, masked
signals, and audit summary. Ineligible signals become `NaN`, not zero, and an
existing raw signal `NaN` remains visible in the summary. A second test changes
a future liquidity observation and confirms earlier masked-signal rows do not
change.

This stage does not modify source helpers, backtester behavior, metrics,
loaders, research scripts, generated reports, real-data handling, vendor
access, credentials, live or paper trading, brokerage integration, order
execution, target weights, portfolio construction, or profitability claims.

Validation at the time of this entry:

```text
python -m pytest -q tests/test_liquidity_masked_signal_smoke.py
2 passed
```

Full validation is rerun before the associated PR is committed and opened.

---

## 2026-06-07 - Universe-Masked Signal Adapter

This code milestone implemented the first narrow helper from the liquidity
universe backtest-integration design after PR #71 merged.

Assumption: the safest PR-sized Stage 72 is a synthetic/local-panel signal
masking adapter only, not a backtest integration, ranking rule, target-weight
constructor, research-script update, generated report, or real-data workflow.

`src/features/liquidity.py` now exposes `UniverseMaskedSignalsResult` and
`apply_universe_mask_to_signals()`. The helper accepts an already-computed
numeric signal panel and an already-constructed boolean universe mask with
identical dates and assets. `True` mask cells preserve the original signal,
`False` mask cells become missing values rather than zero scores, and existing
signal missing values remain missing. The helper rejects mismatched indexes,
mismatched columns, non-boolean masks, duplicate labels, unsorted dates, and
missing universe-mask values by default. It does not reindex, forward-fill,
backward-fill, zero-fill, rank assets, create weights, run a backtest, write
reports, fetch data, or interpret performance.

Focused tests in `tests/test_liquidity.py` cover a hand-calculated masking
example, index and column preservation, ineligible signals becoming `NaN` and
not zero, preservation of existing signal `NaN` values, nullable boolean mask
acceptance, mismatched index rejection, mismatched column rejection,
unsorted and duplicate date rejection, duplicate-column rejection, non-boolean
mask rejection, missing mask rejection by default, and invalid parameter
rejection.

During the stage, a new duplicate-column test initially exposed a validation
order issue: duplicate signal columns reached the shared numeric panel
validator before the adapter's duplicate-column check, producing a pandas
`AttributeError` instead of the intended `ValueError`. The adapter now checks
duplicate signal columns before numeric validation. The full failure-to-fix
chain is recorded in `docs/troubleshooting_log.md`.

This stage remains synthetic/local-panel research infrastructure only. It does
not fetch real data, add vendor access, add credentials, modify loaders,
modify research scripts, generate reports, connect to a broker, place orders,
support live or paper trading, modify the backtester or metrics, tune
thresholds, or make profitability claims.

Validation at the time of this entry:

```text
python -m pytest -q tests/test_liquidity.py
58 passed
```

Full validation is rerun before the associated PR is committed and opened.

---

## 2026-06-07 - Liquidity Universe Backtest Integration Design

This documentation milestone defined the next reviewed boundary after the
synthetic liquidity universe helper and fixture universe-mask smoke check
merged.

Assumption: the next safest PR-sized stage is not source-code integration into
`run_long_only_backtest()`. It is a design gate that specifies how liquidity
universe masks, factor signals, rebalance schedules, costs, slippage,
benchmarks, and execution lag should interact before any backtest consumes a
universe mask.

`docs/liquidity_universe_backtest_integration_design.md` now defines the
purpose, current evidence, non-goals, proposed future signal-masking adapter,
strict signal/mask alignment contract, timing contract, selection and coverage
semantics, required future backtest assumptions, required future tests, and
suggested next stages.

`docs/liquidity_universe_construction_design.md` now marks the first three
recommended follow-up stages as complete and points the next step to the new
backtest-integration design. `docs/liquidity_dollar_volume_universe_plan.md`
also now reflects the completed universe-mask helper and fixture smoke stages.
`docs/decision_log.md` records the decision to require this design before code
consumes liquidity universe masks.

This stage does not modify source code, tests, research scripts, generated
reports, data loaders, backtester behavior, metrics, strategy logic, real-data
handling, vendor access, credentials, live or paper trading, brokerage
integration, order execution, or profitability claims.

Validation at the time of this entry:

```text
python -m pytest -q
417 passed

python -m compileall src tests research
passed
```

Full validation is rerun before the associated PR is committed and opened.

---

## 2026-06-07 - Liquidity Universe Fixture Smoke Check

This stage connected the reviewed synthetic liquidity universe helper to the
committed local CSV fixture workflow as a count-only smoke check.

Assumption: after the standalone helper merged, the next safest PR-sized stage
was not backtest consumption, ranking/capping research, threshold tuning, or a
real-data workflow. It was a narrow fixture workflow update that proves the
existing ADV and dollar-volume eligibility masks can be combined into
`construct_liquidity_universe()` and reported as audit counts only.

`research/local_csv_fixture_workflow_demo.py` now constructs a
`synthetic_fixture_liquidity_universe` result from the intersection of the
lagged ADV and dollar-volume eligibility masks. The generated Markdown report
and JSON experiment log include universe-mask counts, low-coverage dates, and
caveats that keep the output separate from portfolio construction, backtest
universe integration, tradeability evidence, trading behavior, or performance
interpretation.

`tests/test_local_csv_fixture_workflow_demo.py` now verifies the universe mask
alignment, deterministic summary, low-coverage dates, JSON diagnostics,
Markdown report section, helper reuse, and invalid `min_assets_per_date`
configuration. The default synthetic report and experiment-log sidecar were
regenerated from the committed fixture only.

During implementation, the first full test run failed because the test suite
still expected the pre-helper caveat text `not universe construction` while
the workflow had intentionally changed to a universe-mask count diagnostic.
The full failure-to-fix chain is recorded in `docs/troubleshooting_log.md`.

This stage does not fetch real data, add vendor access, add credentials,
modify loaders, modify backtester or metrics, create target weights, place
orders, support live or paper trading, tune liquidity thresholds, or make
profitability claims.

Validation at the time of this entry:

```text
python -m pytest -q tests/test_local_csv_fixture_workflow_demo.py
13 passed

python -m pytest -q
417 passed

python -m compileall src tests research
passed
```

Full validation is rerun before the associated PR is committed and opened.

---

## 2026-06-07 - Synthetic Liquidity Universe Helper

This code milestone implemented the first reviewed liquidity universe-mask
boundary after the documentation-only construction design merged.

Assumption: the next safest PR-sized stage after
`docs/liquidity_universe_construction_design.md` is a narrow synthetic/local
panel helper, not a research workflow update, backtest integration, report
generation, threshold-tuning step, or real-data study.

`src/features/liquidity.py` now exposes `LiquidityUniverseResult` and
`construct_liquidity_universe()`. The helper accepts an already-reviewed
boolean eligibility panel, records missing eligibility before treating it as
ineligible, optionally caps eligible assets by an aligned ranking metric with
stable input-column tie handling, and returns both the final boolean universe
mask and an inspectable per-date audit summary. The summary keeps raw eligible
counts, final universe counts, missing eligibility counts, missing ranking
counts, capped counts, additions, removals, and low-coverage flags visible.

Focused tests in `tests/test_liquidity.py` cover summary fields, missing
eligibility exclusion for object and nullable boolean panels, rejection of
non-boolean eligibility values, capped selection, missing ranking exclusion,
deterministic tie handling, mismatched ranking panels, no-lookahead behavior
for ranking values, parameter validation, and continued absence of data,
trading, or backtest imports.

During the stage, the first missing-eligibility implementation passed tests
but emitted a pandas `FutureWarning` because object boolean panels were cleaned
with `fillna(False).astype(bool)`. The conversion was replaced with
`eq(True).fillna(False).astype(bool)`, preserving explicit missing-value
exclusion for both object and nullable boolean panels while avoiding future
silent-downcasting behavior. The full warning-to-fix chain is recorded in
`docs/troubleshooting_log.md`.

This stage does not fetch real data, add vendor access, add credentials,
modify loaders, modify research scripts, generate reports, connect to a
broker, place orders, support live or paper trading, modify the backtester or
metrics, create portfolio weights, tune thresholds, or make profitability
claims.

Validation at the time of this entry:

```text
python -m pytest -q tests/test_liquidity.py
44 passed
```

Full validation is rerun before the associated PR is committed and opened.

---

## 2026-06-07 - Liquidity Universe Construction Design

This documentation milestone defined the next liquidity-related boundary after
the Alpha#012 LEAN planning refresh merged.

Assumption: after synthetic rolling ADV and rolling dollar-volume eligibility
helpers, local-fixture eligibility count smoke coverage, and Alpha#012
planning are complete, the next safest PR-sized stage is not code and not a
backtest. It is a design that specifies how a future universe mask and audit
summary should behave before any liquidity eligibility is consumed by
portfolio construction.

`docs/liquidity_universe_construction_design.md` now defines the purpose,
non-goals, timing definitions, proposed future API boundary, mask semantics,
audit-summary contract, module alignment, required future tests, risks, and
next stages for a synthetic-only liquidity universe construction helper.

`docs/liquidity_dollar_volume_universe_plan.md` now marks the eligibility
helper, local-fixture count smoke, and experiment-log field work as completed
for synthetic fixtures, then routes future work through the new universe-mask
design. `docs/decision_log.md` records the decision to keep liquidity
eligibility, universe-mask construction, and backtest consumption as separate
reviewed stages.

This stage does not modify source code, tests, research scripts, generated
reports, data access, backtester behavior, metrics, strategy logic, real-data
handling, vendor access, credentials, live or paper trading, brokerage
integration, order execution, runnable LEAN behavior, or profitability claims.

Validation at the time of this entry:

```text
python -m pytest -q
402 passed

python -m compileall src tests research
passed
```

Full validation is recorded in the associated PR summary.

---

## 2026-06-07 - Alpha#012 QuantConnect/LEAN Plan Refresh

This documentation milestone refreshed the QuantConnect/LEAN planning path
after the post-Alpha#012 roadmap checkpoint merged.

Assumption: the next safest PR-sized stage after the Alpha#012 local feature,
fixture smoke, diagnostics, and checkpoint sequence is a planning refresh, not
runnable LEAN code. The local Alpha#012 feature changes the local-to-LEAN
signal mapping assumptions because it requires both completed close and volume
bars, an explicit close normalization policy, a reviewed volume policy, and
visible skip reasons for missing, stale, mismatched, or invalid inputs.

`docs/quantconnect_lean_plan.md` now records Alpha#012 as an implemented
local research feature and maps it to future LEAN planning requirements:
completed close and volume timing, close normalization, volume-source policy,
date matching, missing and stale data handling, negative-volume rejection,
zero-volume visibility, feature export, and diagnostic-only treatment.

`docs/lean_parity_checklist.md` now includes Alpha#012 parity assertions and
diagnostic coverage requirements. These checklist entries keep Alpha#012 out
of order logic, universe construction, portfolio construction, performance
interpretation, and strategy claims unless a later reviewed stage explicitly
changes that boundary.

This stage does not modify source code, tests, research scripts, generated
reports, data access, backtester behavior, metrics, strategy logic, real-data
handling, vendor access, credentials, live or paper trading, brokerage
integration, order execution, runnable LEAN behavior, or profitability claims.

Validation at the time of this entry:

```text
python -m pytest -q
402 passed

python -m compileall src tests research
passed
```

Full validation is recorded in the associated PR summary.

---

## 2026-06-07 - Post-Alpha#012 Roadmap Checkpoint

This documentation checkpoint refreshed the staged roadmap after PR #65 merged
the Alpha#012 synthetic local-fixture diagnostics.

Assumption: after Alpha#012 implementation, synthetic OHLCV fixture smoke
coverage, and local-fixture diagnostics all merged, the next safest PR-sized
stage is not another formula or a backtest. It is a checkpoint that reconciles
the now-completed Alpha#012 sequence and chooses the next stage from current
evidence.

`docs/post_alpha012_checkpoint_report.md` now records the current
implementation state, completed Alpha#012 stages, remaining original-goal
gaps, guardrail status, and a recommended next roadmap.
`docs/volume_close_alpha_plan.md` now marks the synthetic fixture diagnostics
stage as complete and updates the recommended next stage.
`docs/worldquant_alpha_catalog.md` now reflects that Alpha#012 has fixture
smoke and diagnostics coverage, while keeping all remaining WorldQuant-style
formulas separate and PR-sized.

The checkpoint recommends a documentation-only QuantConnect/LEAN plan refresh
for Alpha#012 signal mapping as the next safe stage. That recommendation is
limited to planning: no runnable LEAN code, data subscriptions, credentials,
brokerage behavior, orders, portfolio construction, or performance
interpretation should be added.

This stage does not modify source code, tests, research scripts, generated
reports, data access, backtester behavior, metrics, strategy logic, real-data
handling, vendor access, credentials, live or paper trading, brokerage
integration, order execution, or profitability claims.

Validation at the time of this entry:

```text
python -m pytest -q
402 passed

python -m compileall src tests research
passed
```

Full validation is recorded in the associated PR summary.

---

## 2026-06-07 - Alpha#012 Local Fixture Diagnostics

This workflow milestone extended the committed synthetic local CSV fixture
workflow after the Alpha#012 OHLCV fixture smoke check merged.

Assumption: the next smallest safe stage is a diagnostics-only workflow update
for `alpha_012()`, not a backtest, strategy rule, report interpretation,
additional formula, or real-data study. The existing local fixture workflow
already loads the committed synthetic OHLCV fixture, aligns adjusted close and
volume panels, computes forward-return evaluation targets, applies
train/validation/test split metadata, and runs IC, Rank IC, and quantile-spread
diagnostics for `alpha_009()`.

`research/local_csv_fixture_workflow_demo.py` now computes `alpha_012()` from
the aligned synthetic OHLCV `adjusted_close` and `volume` panels and evaluates
it with the same existing diagnostic helpers against already-aligned
forward-return targets. The generated Markdown report and JSON experiment log
record Alpha#012 diagnostic coverage separately from Alpha#009. The tiny
fixture produces two valid Alpha#012 observations on the validation date, one
valid IC date, one valid Rank IC date, and no valid Alpha#012 quantile-spread
dates because the configured three-quantile diagnostic requires more valid
assets than the fixture supplies.

During the stage, a new JSON-log test initially asserted exact equality for a
computed Rank IC value that serialized as `0.9999999999999999` instead of
`1.0`. The assertion was corrected to use approximate equality for the finite
computed float while preserving exact structural checks; the full
failure-to-fix chain is recorded in `docs/troubleshooting_log.md`.

This stage remains synthetic/local-fixture only. It does not fetch real data,
add vendor access, add credentials, connect to a broker, place orders, support
live or paper trading, modify feature formulas, modify loaders, modify the
backtester, create a portfolio, tune parameters, or make profitability claims.

Validation at the time of this entry:

```text
python -m pytest -q tests/test_local_csv_fixture_workflow_demo.py
13 passed
```

Full validation is recorded in the associated PR summary.

---

## 2026-06-07 - Alpha#012 Synthetic OHLCV Fixture Smoke Check

This test milestone added a narrow local-fixture smoke check after PR #63
merged `alpha_012()`.

Assumption: the next safest stage after the Alpha#012 implementation is not
diagnostics, report generation, backtesting, or another alpha formula. It is a
small wiring check from the existing strict OHLCV loader to the new feature
using the committed synthetic OHLCV fixture only.

`tests/test_local_csv_loader_smoke_demo.py` now loads
`tests/fixtures/local_csv_loader_smoke/synthetic_ohlcv.csv` with
`load_ohlcv_csv(require_adjusted_close=True)`, pivots `adjusted_close` and
`volume` into aligned date-asset panels, and computes `alpha_012(close,
volume)`. The test verifies the fixture dates and assets, the first-row `NaN`
delta behavior, and hand-calculated second-row outputs of `-0.75` for `AAA`
and `-0.50` for `BBB`.

This stage is feature-only smoke coverage. It does not modify source feature
logic, loaders, diagnostics, research scripts, reports, generated experiment
logs, backtester behavior, metrics, normalization, factor combination,
QuantConnect/LEAN artifacts, data access, vendor access, credentials, live or
paper trading, brokerage integration, order execution, or profitability
claims.

Validation at the time of this entry:

```text
python -m pytest -q tests/test_local_csv_loader_smoke_demo.py
7 passed
```

Full validation is recorded in the associated PR summary.

---

## 2026-06-07 - Alpha#012 Volume + Close Research Feature

This code milestone implemented `alpha_012` as one reviewed volume + close
WorldQuant-style research feature after the planning gate in
`docs/volume_close_alpha_plan.md` merged.

Formula provenance: the public arXiv version of Zura Kakushadze's
`101 Formulaic Alphas` lists Alpha#012 as:

```text
sign(delta(volume, 1)) * (-1 * delta(close, 1))
```

`alpha_012()` maps that formula to caller-provided close and volume panels. It
requires exactly matching dates and asset columns, rejects negative volume,
does not fill missing close or volume values, preserves zero-volume behavior
explicitly, and returns `NaN` when either one-period delta endpoint is missing.
The feature at date `t` uses only `close[t]`, `volume[t]`, and their one-row
trailing anchors. Execution lag, ranking direction, universe selection,
portfolio construction, costs, slippage, backtesting, and interpretation
remain separate later-stage responsibilities.

Focused tests in `tests/test_worldquant_alphas.py` cover hand-calculated
formula output, shape preservation, no-lookahead behavior for both close and
volume, missing endpoints, zero-volume and zero-volume-delta behavior,
negative-volume rejection, panel alignment, invalid close and volume inputs,
and continued absence of backtest integration imports.

During the stage, the first hand-calculated test had an incorrect expected
sign for one row. The implementation matched the reviewed formula; the test
expectation was corrected and the full failure-to-fix chain is recorded in
`docs/troubleshooting_log.md`.

This stage does not fetch real data, add vendor access, add credentials,
connect to a broker, place orders, support live or paper trading, implement
bulk WorldQuant 101, modify loaders, modify the backtester, generate reports,
or make profitability claims.

Validation at the time of this entry:

```text
python -m pytest -q tests/test_worldquant_alphas.py
24 passed
```

Full validation is recorded in the associated PR summary.

---

## 2026-06-06 - Volume + Close Alpha Planning Gate

This documentation milestone added `docs/volume_close_alpha_plan.md` before
any volume-dependent WorldQuant-style alpha implementation.

Assumption: after PR #61 merged the realized volatility feature, the older
`docs/original_goal_gap_analysis.md` recommendation for a synthetic IC /
Rank IC helper is stale because `factor_information_coefficient()` and
`factor_rank_information_coefficient()` already exist in
`src/features/diagnostics.py` and are covered by tests. The current
post-liquidity roadmap points to volume-dependent alpha planning as the next
small safe stage after reversal and realized volatility are settled.

The new plan keeps the next formula stage separate from data access, loader
changes, universe construction, portfolio construction, backtesting,
QuantConnect/LEAN runtime work, and interpretation. It records prerequisites,
non-goals, formula provenance requirements, close and volume policy questions,
date-alignment rules, missing and zero-volume behavior, required future tests,
research risks, and PR-sized next steps for a single future volume + close
alpha candidate such as `alpha_012`.

No source code, tests, research scripts, generated reports, data loaders,
backtester behavior, metrics, normalization, combination, diagnostics,
synthetic demos, real data fetching, vendor access, credentials, live or paper
trading, brokerage integration, order execution, or profitability claims were
changed.

Validation at the time of this entry:

```text
python -m pytest -q
391 passed

python -m compileall src tests research
passed
```

Full validation is recorded in the associated PR summary.

---

## 2026-06-06 - Realized Volatility Feature

This code milestone implemented the next safe stage after the short-term
reversal feature: a small adjusted-price realized volatility research feature.

Assumption: the first volatility helper should compute unannualized trailing
realized volatility from simple one-period returns, leaving any annualization,
risk scaling, filtering threshold, portfolio construction, execution timing,
costs, slippage, backtesting, and interpretation to later explicit stages.
`calculate_realized_volatility()` therefore computes adjacent-price returns:

```text
price[t] / price[t - 1] - 1
```

and then calculates a full-window trailing standard deviation ending at the
signal date. The default window is 21 return observations and the default
degrees-of-freedom setting is `ddof=0`.

The feature uses only current and historical prices. It preserves the input
dates and asset columns, does not sort or reindex input data, does not fill
missing values, and treats returns as missing when either adjacent price anchor
is missing or non-positive. Any missing return inside the required trailing
window keeps the volatility value as `NaN`.

Focused tests in `tests/test_volatility.py` cover hand-calculated simple-return
volatility, no-lookahead behavior, date/column alignment, full-window
requirements, missing-price behavior without fills, non-positive anchor
handling, `ddof` behavior, sorted and duplicate date validation, window and
`ddof` validation, and non-numeric input rejection.

This stage does not fetch real data, add vendor access, add credentials,
connect to a broker, place orders, support live or paper trading, modify the
backtester, generate reports, or make profitability claims.

Validation at the time of this entry:

```text
python -m pytest -q tests/test_volatility.py
20 passed
```

Full validation is recorded in the associated PR summary.

---

## 2026-06-06 - Short-Term Reversal Feature

This code milestone implemented the next safe stage recommended by
`docs/post_liquidity_checkpoint_report.md`: a small close-price
short-term reversal research feature.

Assumption: the reversal score convention should make higher values represent
stronger contrarian candidates. `calculate_short_term_reversal()` therefore
computes the negative trailing return over a configurable lookback window:

```text
-(price[t] / price[t - lookback_periods] - 1)
```

The feature uses explicit current and trailing price anchors only. It preserves
the input dates and asset columns, does not sort or reindex input data, does
not fill missing values, and returns `NaN` when either required anchor is
missing or non-positive. Execution timing, signal lag, portfolio construction,
costs, slippage, backtesting, and interpretation remain separate later-stage
responsibilities.

Focused tests in `tests/test_reversal.py` cover hand-calculated sign
convention, no-lookahead behavior, date/column alignment, missing anchor
handling without fills, non-positive anchor handling, sorted and duplicate date
validation, lookback validation, and non-numeric input rejection.

This stage does not fetch real data, add vendor access, add credentials,
connect to a broker, place orders, support live or paper trading, modify the
backtester, generate reports, or make profitability claims.

Validation at the time of this entry:

```text
python -m pytest -q tests/test_reversal.py
13 passed
```

Full validation is recorded in the associated PR summary.

---

## 2026-06-06 - Post-Liquidity Roadmap Checkpoint

This documentation checkpoint refreshed the roadmap after PR #58 merged the
synthetic local-fixture liquidity eligibility count smoke check.

Assumption: after the OHLCV and liquidity sequence, the next safest PR-sized
stage is to reconcile stale roadmap recommendations before starting another
feature implementation. `docs/original_goal_gap_analysis.md` and
`docs/current_roadmap_gap_refresh.md` still contain useful original-goal
context, but they predate several completed stages: IC / Rank IC diagnostics,
quantile spread diagnostics, validation split helpers, local CSV fixture
workflow, strict OHLCV loading, synthetic liquidity eligibility helpers, and
the local fixture liquidity count smoke check.

`docs/post_liquidity_checkpoint_report.md` now records the current
implementation state, completed roadmap items, remaining gaps, guardrail
review, and a next-stage recommendation. The report identifies
`src/features/reversal.py` and `src/features/volatility.py` as placeholder
modules only and recommends short-term reversal feature design or
implementation as the next safe stage, subject to explicit score-sign and
missing-value tests.

This stage is documentation-only. It does not modify source code, tests,
research scripts, generated reports, strategy logic, backtester behavior,
metrics, data access, execution assumptions, real data handling, vendor
access, credentials, live or paper trading, brokerage integration, order
execution, or profitability claims.

Validation before this checkpoint:

```text
python -m pytest -q
358 passed

python -m compileall src tests research
passed
```

Full validation is recorded in the associated PR summary.

---

## 2026-06-06 - Synthetic Liquidity Eligibility Fixture Smoke Check

This code milestone extended the committed synthetic local CSV fixture workflow
with a narrow liquidity eligibility count smoke check after the synthetic-only
liquidity helper merged.

Assumption: the next safe PR-sized stage is not universe construction,
strategy validation, backtesting, or real-data interpretation. It is a wiring
check that proves the existing strict local CSV workflow can load the committed
synthetic OHLCV fixture, pivot `adjusted_close` and `volume`, align those panels
to the synthetic adjusted-close fixture, and report lagged ADV and
dollar-volume eligibility counts without filling missing volume.

`research/local_csv_fixture_workflow_demo.py` now loads the synthetic OHLCV
fixture with `load_ohlcv_csv()`, computes lagged eligibility masks with
`average_daily_volume_eligibility()` and
`average_dollar_volume_eligibility()`, and writes decision-date count
diagnostics to the synthetic report and JSON experiment log. The default smoke
parameters use a two-row window, one-row eligibility lag, a minimum average
volume threshold, and a minimum average dollar-volume threshold. Missing and
zero-volume counts remain visible in the report; no forward-fill,
backward-fill, interpolation, zero default, universe construction, portfolio,
backtest, external data access, broker connection, order execution, or
profitability claim is added.

Focused tests in `tests/test_local_csv_fixture_workflow_demo.py` assert the
aligned liquidity panels, expected lagged eligibility counts, missing-volume
counts, zero-volume counts, report caveats, JSON diagnostics, and integration
with the existing loader and liquidity helpers.

Validation at the time of this entry:

```text
python -m pytest -q tests/test_local_csv_fixture_workflow_demo.py
13 passed
```

Full validation is recorded in the associated PR summary.

---

## 2026-06-06 - Synthetic Liquidity Eligibility Helper

This code milestone implemented the next safe stage after
`docs/liquidity_dollar_volume_universe_plan.md`: a narrow synthetic-only
liquidity eligibility helper with deterministic tests.

Assumption: the reviewed liquidity and dollar-volume planning gate made the
function boundary clear enough to implement a small helper rather than adding
another design-only checkpoint. The implementation is limited to already
prepared numeric panels and does not connect to the CSV loader, fetch data,
select a portfolio, run a backtest, modify alpha formulas, alter diagnostics,
generate reports, add vendor access, add credentials, connect to a broker,
place orders, support live or paper trading, or make profitability claims.

`src/features/liquidity.py` now provides rolling average daily volume and
rolling average dollar-volume helpers plus lagged eligibility masks. The
eligibility helpers use full rolling windows only, preserve missing values as
ineligible observations, reject negative volume and non-positive prices,
require positive finite thresholds, default to a one-row eligibility lag, and
require each rolling volume window to contain strictly positive volume by
default. That default keeps zero-volume rows from being silently accepted as
liquid while still allowing an explicit non-default policy for synthetic tests.

Focused tests in `tests/test_liquidity.py` cover hand-calculated ADV and
dollar-volume calculations, date-lag semantics, warm-up ineligibility, missing
values without filling, default zero-volume exclusion, explicit zero-volume
policy override, configurable positive lags, invalid thresholds, invalid
windows, mismatched panels, negative volume, non-positive prices, non-numeric
inputs, and forbidden import boundaries.

Validation at the time of this entry:

```text
python -m pytest -q tests/test_liquidity.py
30 passed

python -m pytest -q
357 passed

python -m compileall src tests research
passed

.\scripts\audit-skills.ps1
passed for 2 Skill files
```

---

## 2026-06-06 - Liquidity And Dollar-Volume Universe Planning Gate

This documentation-only milestone added
`docs/liquidity_dollar_volume_universe_plan.md` after the strict OHLCV loader
and synthetic OHLCV loader smoke coverage merged.

Assumption: the next safe stage after OHLCV validation and smoke coverage is
not volume-based filtering code or a volume-dependent alpha. The safer
PR-sized step is to define local-only liquidity and dollar-volume universe
rules, date-alignment requirements, zero-volume handling, missing-data
behavior, and future implementation gates before any code filters assets by
volume.

The plan defines candidate inputs, average daily volume, dollar-volume, and
rolling dollar-volume formulas, explicit observation/decision/signal/execution
date boundaries, strict missing-value and zero-volume policy, candidate
universe rules, future deterministic test requirements, research risks, and
future PR-sized stages. It preserves the existing research-only boundary and
does not implement a universe filter, modify loaders, modify features, modify
backtests, add research scripts, generate reports, fetch data, add vendor
access, add credentials, connect to a broker, place orders, support live or
paper trading, or make profitability claims.

`docs/volume_ohlcv_schema_plan.md` now records the liquidity planning note as
the completed planning gate before volume-based filtering. The WorldQuant
alpha catalog now points future liquidity or dollar-volume universe work to
this plan before implementation.

Validation at the time of this entry:

```text
python -m pytest -q
327 passed

python -m compileall src tests research
passed
```

---

## 2026-06-06 - Synthetic OHLCV Loader Smoke Demo

This test milestone added fixture-level smoke coverage for the strict local
OHLCV CSV loader after the loader implementation merged.

Assumption: after the strict `load_ohlcv_csv()` stage, the next safe
PR-sized step is Stage 3 from `docs/volume_ohlcv_schema_plan.md`: validate the
committed synthetic OHLCV fixture at the smoke-demo level before any
liquidity filter, dollar-volume workflow, OHLC-dependent alpha, strategy
logic, or generated report is added.

The stage extends `tests/test_local_csv_loader_smoke_demo.py` rather than
creating a research script. That keeps the work focused on loader wiring and
audit metadata: the committed synthetic OHLCV fixture loads with the expected
schema, sorted dates, duplicate-free date-symbol pairs, float numeric fields,
positive OHLC relationships, summary metadata, and required adjusted-close
policy. Additional synthetic temporary files test that missing values remain
strict by default and invalid OHLC relationships are rejected.

`docs/volume_ohlcv_schema_plan.md` now reflects the completed loader and smoke
coverage and recommends a future liquidity or dollar-volume universe planning
note before any code filters assets by volume. This change remains local and
synthetic only. It does not modify source code, research scripts, reports,
feature formulas, alpha modules, diagnostics, backtester behavior, metrics,
real-data access, vendor downloads, credentials, live or paper trading,
brokerage or order execution, or profitability claims.

Validation at the time of this entry:

```text
python -m pytest -q tests/test_local_csv_loader_smoke_demo.py
6 passed

python -m pytest -q
327 passed

python -m compileall src tests research
passed
```

---

## 2026-06-06 - Strict Local OHLCV CSV Loader

This code milestone implemented the next stage recommended by
`docs/volume_ohlcv_schema_plan.md`: a strict local OHLCV long-format CSV
loader using committed synthetic fixtures only.

Assumption: the reviewed OHLCV schema plan made the implementation scope clear
enough to proceed without an additional documentation-only checklist. The
stage is limited to local CSV validation and does not compute a strategy,
generate reports, modify alpha formulas, modify diagnostics, modify the
backtester, fetch data, add vendor APIs, add credentials, connect to a broker,
place orders, support live or paper trading, or make profitability claims.

`src/data/csv_loader.py` now exposes `load_ohlcv_csv()` and
`ValidatedCSVFrame`. The loader preserves raw CSV strings through validation,
requires local `.csv` paths, rejects duplicate headers, validates required
`date`, `symbol`, `open`, `high`, `low`, `close`, and `volume` columns,
supports optional or required `adjusted_close`, rejects duplicate
`(date, symbol)` rows, rejects missing symbols, rejects missing or invalid
numeric sentinels by default, preserves missing values only when
`allow_missing=True`, requires positive OHLC and `adjusted_close` values when
present, allows zero volume but rejects negative volume, and rejects impossible
OHLC relationships.

The zero-volume decision is intentionally narrow: zero volume is accepted as a
non-negative local loader value so the loader does not impose liquidity-policy
assumptions. Future liquidity or dollar-volume stages must explicitly report,
filter, or reject zero-volume rows in their own tests and documentation.

Test coverage in `tests/test_csv_loader.py` and
`tests/fixtures/local_csv_loader_smoke/synthetic_ohlcv.csv` covers valid
synthetic OHLCV loading, summary metadata, strict missing-value rejection,
explicit missing preservation, duplicate date-symbol pairs, missing symbols,
required adjusted close, negative and zero volume behavior, non-positive
prices, and invalid OHLC relationships.

Validation at the time of this entry:

```text
python -m pytest -q tests/test_csv_loader.py
34 passed

python -m pytest -q
324 passed

python -m compileall src tests research
passed
```

---

## 2026-06-06 - Volume And OHLCV Schema Planning Gate

This documentation-only milestone added
`docs/volume_ohlcv_schema_plan.md` after the local CSV fixture split metadata
workflow merged.

Assumption: after Stage C in `docs/current_roadmap_gap_refresh.md` was
completed by the local CSV fixture split metadata workflow, the next safe
roadmap stage is Stage D: volume/OHLCV schema planning. The planning gate is
needed before implementing volume-dependent factors, OHLC-dependent
WorldQuant-style alphas, or liquidity-based universe filters.

The plan defines future local volume-only and OHLCV long-format schemas,
optional metadata sidecar expectations, strict validation rules, alignment
requirements with existing feature and backtest modules, research risks, and
future PR-sized stages. It preserves the existing local-file-only boundary and
does not implement a loader, add fixtures, modify `src/`, modify tests,
generate reports, fetch data, add vendor access, add credentials, connect to a
broker, place orders, support live or paper trading, or make profitability
claims.

`docs/csv_data_interface_plan.md` now points to this plan as the schema gate
before volume or OHLCV loader support. `docs/worldquant_alpha_catalog.md` now
points future volume or OHLC-dependent alpha work to the plan before code is
added.

Validation at the time of this entry:

```text
python -m pytest -q
309 passed

python -m compileall src tests research
passed

git diff --check
passed with Windows line-ending conversion warnings only
```

---

## 2026-06-05 - Local CSV Fixture Split Metadata Workflow Update

This code milestone updated the committed synthetic local CSV fixture workflow
after the split helper and split-aware IC / Rank IC demo had merged.

Assumption: after the split-aware diagnostic demo, the next safe roadmap stage
is the local fixture split-aware workflow update recommended by
`docs/current_roadmap_gap_refresh.md`. The stage applies existing
train/validation/test metadata to the already-committed synthetic local CSV
fixture workflow. It remains a fixture wiring and diagnostic coverage check,
not a real-data study, model-selection result, backtest, strategy validation,
or performance claim.

The workflow now configures chronological fixture split boundaries, creates a
`TrainValidationTestSplit` from the loaded price index, slices the `alpha_009`
factor panel and forward-return target panel with
`split_panel_by_train_validation_test()`, and computes IC, Rank IC, and
quantile-spread diagnostics both overall and by split. The generated Markdown
report and JSON experiment log now include split boundaries, split coverage,
per-split diagnostic metadata, explicit signal-date split timing caveats, and
caveats that the output is synthetic, fixture-only, not model selection, and
not strategy validation.

Test coverage was expanded to check the expected train, validation, and test
fixture windows; alignment of split factor and target panels; deterministic
split outputs; caveated report/log fields; helper-use monkeypatch counts;
invalid split-boundary rejection; forbidden-import checks; and caveated
profitability language.

This change does not modify CSV loader behavior, alpha formulas, diagnostic
helper behavior, validation helper behavior, backtester behavior, metrics,
LEAN code, normalization, combination, real-data access, vendor downloads,
credentials, live or paper trading, brokerage or order execution, or
profitability claims.

Validation at the time of this entry:

```text
python -m pytest -q tests/test_local_csv_fixture_workflow_demo.py
12 passed

python -m pytest -q
309 passed

python -m compileall src tests research
passed
```

---

## 2026-06-05 - Synthetic Split-Aware IC / Rank IC Demo

This code milestone added `research/synthetic_split_ic_rank_ic_demo.py` and
`tests/test_synthetic_split_ic_rank_ic_demo.py` after the
train/validation/test split helper merged.

Assumption: after PR #48 merged, the next safe roadmap stage is the
split-aware diagnostic demo recommended by
`docs/current_roadmap_gap_refresh.md`. The stage applies the existing
chronological split helper to deterministic synthetic factor and
forward-return panels before computing IC and Rank IC diagnostics. It is a
wiring and coverage demonstration only, not model selection, strategy
validation, a backtest, or evidence of factor performance.

The demo builds a small synthetic factor panel, derives synthetic
forward-return evaluation targets by split, preserves missing values, slices
both panels through `split_panel_by_train_validation_test()`, computes
`factor_information_coefficient()` and
`factor_rank_information_coefficient()` separately for train, validation, and
test windows, and summarizes date counts, valid observations, valid diagnostic
dates, mean IC, and mean Rank IC. Optional report and JSON log outputs are
caveated and can be redirected to temporary paths in tests.

The test coverage includes expected split windows, alignment checks,
missing-value preservation, deterministic reruns, hand-checked split summary
diagnostics, skipped output mode, caveated report and log creation, helper-use
monkeypatch checks, invalid configuration rejection, `main()` output writing,
forbidden import checks, and caveated profitability-language checks.

This change does not modify source feature formulas, diagnostics helper
behavior, validation helper behavior, CSV loader behavior, generated reports,
backtester behavior, metrics, LEAN code, alpha modules, normalization,
combination, or strategy logic. It does not fetch real data, download data,
add vendor APIs, add credentials, add live or paper trading, add brokerage or
order execution, or make profitability claims.

Validation at the time of this entry:

```text
python -m pytest -q tests/test_synthetic_split_ic_rank_ic_demo.py
11 passed

python -m pytest -q
308 passed

python -m compileall src tests research
passed

git diff --check
passed with Windows line-ending conversion warnings only
```

---

## 2026-06-05 - Public Repository Metadata And License Polish

This documentation-stage checkpoint records the owner decision to publish the
repository under Apache-2.0 and updates the public GitHub shell around the
already-polished README landing page.

The file changes add the official Apache-2.0 root `LICENSE`, add a concise
`CITATION.cff` using only the repository URL, SPDX license identifier, GitHub
owner login, and observed git author name, and add
`docs/assets/social_preview.svg` as an original source asset for a possible
future GitHub social-preview upload. The README license badge now links to the
root license file, and the current-status language now states the Apache-2.0
license selection.

Assumption: this stage is public-presentation metadata work only. It does not
change `src/`, `tests/`, `research/`, `reports/`, data loading, factor formulas,
diagnostics, backtester behavior, generated result numbers, private-data
protections, LEAN behavior, live or paper trading scope, brokerage integration,
order execution, or profitability claims.

Validation at the time of this entry:

```text
python -m pytest -q
297 passed

python -m compileall src tests research
passed

python -m compileall lean
passed

git diff --check
passed with Windows line-ending conversion warnings only

gh api licenses/apache-2.0 --jq .spdx_id
Apache-2.0
```

---

## 2026-06-05 - Synthetic Train/Validation/Test Split Helper

This code milestone added `src/features/validation.py` and
`tests/test_validation.py` after the current roadmap gap refresh merged.

Assumption: the next safe implementation stage is the deterministic
train/validation/test split helper recommended by
`docs/current_roadmap_gap_refresh.md`. The helper is deliberately limited to
already-prepared date indexes and numeric factor panels. It does not fetch
data, calculate returns, choose parameters, run a backtest, modify reports, or
interpret performance.

The new `make_train_validation_test_split()` helper validates a
`DatetimeIndex`, preserves chronological order, rejects duplicate or unsorted
dates, applies inclusive train, validation, and test boundaries, requires
non-empty windows, and returns a `TrainValidationTestSplit` dataclass. The new
`split_panel_by_train_validation_test()` helper slices an already-prepared
numeric panel by those dates and preserves missing values instead of filling
or coercing them into synthetic observations.

The test coverage includes hand-calculated date windows, timestamp boundary
handling, split ordering, panel slicing, missing-value preservation, invalid
date indexes, invalid boundary order, empty windows, non-date boundaries,
invalid timestamp strings, non-numeric panels, mismatched indexes, and an
import guardrail check.

This change does not modify research scripts, generated reports, CSV loader
behavior, diagnostics behavior, backtester behavior, metrics, factor formulas,
normalization, combination, LEAN code, or strategy logic. It does not add real
data fetching, downloads, credentials, live or paper trading, brokerage,
order execution, a LEAN run, or profitability claims.

Validation at the time of this entry:

```text
python -m pytest -q tests/test_validation.py
25 passed

python -m pytest -q
297 passed

python -m compileall src tests research
passed

git diff --check
passed with Windows line-ending conversion warnings only
```

---

## 2026-06-05 - Current Roadmap Gap Refresh

This documentation-only checkpoint added
`docs/current_roadmap_gap_refresh.md` after PR #46 merged.

Assumption: after the LEAN signal-only momentum draft merged, the safest next
stage is to refresh the roadmap before adding more code. The older
`docs/original_goal_gap_analysis.md` still captures the original objective,
but several of its recommended next stages are now complete: local CSV fixture
smoke/demo work, IC and Rank IC helpers, quantile spread diagnostics, LEAN
planning, the non-executing LEAN scaffold, and the LEAN signal-only metadata
draft.

The checkpoint records current implementation traceability, remaining gaps,
guardrail status, and a refreshed roadmap. It recommends the next
implementation stage as a synthetic train/validation/test split helper because
validation-discipline support is now a larger gap than adding another factor
or duplicating already-implemented diagnostics.

This change does not modify `src/`, tests, research scripts, generated
reports, CSV loader behavior, diagnostics behavior, backtester behavior,
metrics, factor formulas, normalization, combination, LEAN code, or strategy
logic. It does not add real data fetching, downloads, credentials, live or
paper trading, brokerage, order execution, a LEAN run, or profitability
claims.

Validation at the time of this entry:

```text
python -m pytest -q
272 passed

python -m compileall src tests research
passed

git diff --check
passed with Windows line-ending conversion warnings only
```

---

## 2026-06-05 - LEAN Signal-Only Momentum Draft

This code milestone added a pure-Python LEAN-adjacent signal-only draft after
the signal-only design merged and later public-facing README/CI stages were
also merged.

Assumption: the current next safe stage is the implementation recommended by
`docs/lean_signal_only_draft_design.md`: a metadata-only
`lean/signal_only_momentum_draft.py` plus static guardrail tests. The stage is
code-changing, but it remains pre-runtime and signal-only. It does not import
LEAN runtime symbols, create a runnable QuantConnect algorithm, create
`config.json`, run LEAN, fetch data, read credentials, configure brokerage,
define orders, calculate returns, produce reports, or claim profitability.

The new draft records the signal name, 12-1 momentum lookback and skip-window
metadata, required input fields, timing contract fields, diagnostic field
names, guardrails, and caveats. It exposes
`describe_signal_only_momentum_draft()` so reviewers can inspect the metadata
without calculating a signal or touching data.

The new `tests/test_lean_signal_only_draft_scope.py` statically checks that
the draft exists, remains non-runnable, avoids banned runtime/data/credential
imports, avoids LEAN runtime and order/brokerage calls, declares the required
timing and diagnostic metadata, returns no performance or order outputs, and
keeps README guardrail language visible. `lean/README.md` now documents the
signal-only draft and its focused validation command.

This change does not modify `src/`, research scripts, generated reports, CSV
loader behavior, diagnostics behavior, backtester behavior, metrics, factor
formulas, normalization, combination, or strategy logic. It does not add real
data fetching, downloads, credentials, live or paper trading, brokerage,
order execution, runnable LEAN code, a LEAN run, or profitability claims.

Validation at the time of this entry:

```text
python -m pytest -q tests/test_lean_signal_only_draft_scope.py
8 passed

python -m pytest -q tests/test_lean_smoke_test_scope.py tests/test_lean_signal_only_draft_scope.py
14 passed

python -m pytest -q
272 passed

python -m compileall src tests research
passed

python -m compileall lean
passed

git diff --check
passed with Windows line-ending conversion warnings only
```

---

## 2026-06-04 - GitHub Actions CI Badge

This CI/documentation milestone adds the first repository GitHub Actions
workflow after the public landing-page polish merged.

Assumption: the next safe public-facing stage is a minimal CI workflow that
uses the repository's existing Python packaging and validation commands. The
workflow installs dependencies with `python -m pip install -e ".[dev]"`, which
matches the existing `pyproject.toml` optional dev dependency setup, and uses
Python 3.11 to satisfy the documented `requires-python >=3.11` boundary.

The new `.github/workflows/ci.yml` workflow is named `CI` and runs on pull
requests targeting `main` and pushes to `main`. It checks out the repository,
sets up Python 3.11, installs project and dev dependencies, runs
`python -m pytest -q`, runs `python -m compileall src tests research`, and
runs `python -m compileall lean`. The README replaces the static local-test
status label with a live badge for the new workflow file.

This change does not modify `src/`, tests, research scripts, generated reports,
CSV loader behavior, diagnostics behavior, backtester behavior, metrics, factor
formulas, normalization, combination, LEAN scaffold behavior, strategy logic,
private-data protections, result numbers, repository visibility, or license
state. It does not add real data fetching, credentials, live trading,
brokerage integration, order execution, or profitability claims.

Validation at the time of this entry:

```text
python -m pytest -q
264 passed

python -m compileall src tests research
passed

python -m compileall lean
passed

git diff --check
passed with Windows line-ending conversion warnings only

README badge/workflow target check
passed
```

---

## 2026-06-04 - Public GitHub Landing Page Polish

This documentation-only milestone improves the public README as a newcomer
landing page after the LEAN signal-only draft design merged.

Assumption: the next safe public-facing stage is presentation polish rather
than additional research logic. The update keeps the current research scope
unchanged and makes the repository easier to evaluate from the GitHub first
screen.

The README now has a concise tagline, truthful static status labels, a short
description of what the repository is, runnable synthetic/local-fixture demo
commands, a beginner-friendly PowerShell Quick Start, a local CSV fixture demo
walkthrough, a project map, links to key reports and demo files, and an
explicit safety/scope section. The new `docs/assets/research_workflow.svg`
diagram is an original workflow visual that explains the research process
without implying live trading, brokerage integration, order execution, or
profitability.

This change does not modify `src/`, tests, research scripts, generated reports,
CSV loader behavior, diagnostics behavior, backtester behavior, metrics, factor
formulas, normalization, combination, LEAN scaffold behavior, strategy logic,
private-data protections, or result numbers. It does not add a license file,
GitHub Actions workflow, real data fetching, credentials, live trading,
brokerage integration, order execution, or profitability claims.

Validation at the time of this entry:

```text
python -m pytest -q
264 passed

python -m compileall src tests research
passed

python -m compileall lean
passed

README relative-link sanity check
passed

git diff --check
passed with Windows line-ending conversion warnings only
```

---

## 2026-06-04 - LEAN Signal-Only Draft Design

This documentation-only milestone added
`docs/lean_signal_only_draft_design.md` after the runnable draft readiness
decision merged.

Assumption: after PR #42 merged, the next unblocked safe stage is the
signal-only draft design that PR #42 explicitly recommended. The design keeps
the next LEAN-adjacent code boundary pure Python and metadata-only, without
LEAN runtime imports, local or cloud LEAN execution, real data access,
credentials, live trading, paper trading, brokerage integration, order
execution, or profitability claims.

The design defines the purpose, decision, future file boundary, timing
contract, static validation plan, out-of-scope items, stop conditions, and the
recommended next stage. It narrows the next possible code PR to
`lean/signal_only_momentum_draft.py` and
`tests/test_lean_signal_only_draft_scope.py`, with optional updates to
`lean/README.md`, durable logs, and `CHANGELOG.md` if that future PR documents
the scope.

This change does not modify `src/`, tests, research scripts, generated
reports, LEAN code, CSV loader behavior, diagnostics behavior, backtester
behavior, metrics, factor formulas, normalization, combination, or strategy
logic. It does not add `AlgorithmImports`, `QCAlgorithm`, `config.json`, data
fetching, downloads, credentials, live or paper trading, brokerage, order
execution, a LEAN run, or profitability claims.

Validation at the time of this entry:

```text
python -m pytest -q
264 passed

python -m compileall src tests research
passed

python -m compileall lean
passed

git diff --check
passed with Windows line-ending conversion warnings only
```

---

## 2026-06-04 - LEAN Runnable Draft Readiness Decision

This documentation-only milestone added
`docs/lean_runnable_draft_readiness_decision.md` after the LEAN scaffold review
checklist merged.

Assumption: after PR #41 merged, the next safe stage is an
implementation-readiness decision rather than a runnable LEAN algorithm draft.
The current guardrails still prohibit real market data fetching, downloads,
credentials, live trading, paper trading, brokerage integration, order
execution, and profitability claims. A normal runnable LEAN draft would likely
introduce runtime imports, platform data semantics, portfolio target calls,
orders, fills, fee models, slippage models, and backtest outputs before those
boundaries are explicitly approved.

The decision records that the repository is not yet ready for runnable LEAN
code under current guardrails. It identifies blockers around runtime imports,
data-source semantics, order semantics, credential/account boundaries, and
result interpretation. It recommends the next stage as a documentation-only
LEAN signal-only draft design that can define whether any future code PR may
import LEAN runtime symbols and how static validation should separate signal
metadata from order execution.

This change does not modify `src/`, tests, research scripts, generated
reports, the LEAN scaffold code, CSV loader behavior, diagnostics behavior,
backtester behavior, metrics, factor formulas, normalization, combination, or
strategy logic. It does not add `AlgorithmImports`, `QCAlgorithm`,
`config.json`, data access, credentials, live or paper trading, brokerage,
order execution, a LEAN run, or profitability claims.

Validation at the time of this entry:

```text
python -m pytest -q
264 passed

python -m compileall src tests research
passed

python -m compileall lean
passed

git diff --check
passed with Windows line-ending conversion warnings only
```

---

## 2026-06-04 - LEAN Scaffold Review Checklist

This documentation-only milestone added `docs/lean_scaffold_review_checklist.md`
after the minimal non-executing LEAN scaffold merged.

Assumption: after PR #40 merged, the next unblocked safe stage is a scaffold
review checklist before deciding whether a future PR can safely create a
runnable LEAN draft. This keeps the workflow moving while avoiding a premature
runtime implementation that could require platform access, credentials, real
data, brokerage integration, order execution, live trading, paper trading, or
performance interpretation.

The checklist defines the current scaffold files under review, required review
questions, static checks, safe expansion criteria, stop conditions, and the
recommended next stage: a narrow implementation-readiness decision. It does
not approve a runnable LEAN algorithm, `config.json`, local or cloud LEAN run,
data download, credential path, order path, or profitability claim.

This change does not modify `src/`, tests, research scripts, generated
reports, the LEAN scaffold code, CSV loader behavior, diagnostics behavior,
backtester behavior, metrics, factor formulas, normalization, combination, or
strategy logic.

Validation at the time of this entry:

```text
python -m pytest -q
264 passed

python -m compileall src tests research
passed

python -m compileall lean
passed

git diff --check
passed with Windows line-ending conversion warnings only
```

---

## 2026-06-04 - Minimal Non-Executing LEAN Smoke-Test Scaffold

This scaffold milestone added a first `lean/` directory after the LEAN
implementation planning checkpoint merged.

Assumption: after PR #39 merged, the next unblocked safe stage is the planned
minimal non-executing LEAN scaffold with static guardrail tests. The scaffold
is deliberately metadata-only and does not import the LEAN runtime, create a
`config.json`, run a local or cloud backtest, fetch data, read credentials,
connect to a broker, enable live trading or paper trading, submit orders, or
interpret performance.

The new `lean/README.md` records the scaffold purpose, current files, local
validation commands, and stop conditions. The new
`lean/smoke_test_algorithm.py` defines review metadata, configuration fields,
the timing contract, diagnostic field names, and guardrail constants without
creating a runnable QuantConnect algorithm. The new
`tests/test_lean_smoke_test_scope.py` statically validates the scaffold file
boundary, rejects external data and credential imports, rejects order and
brokerage calls, and checks for timing, diagnostic, and caveat coverage.

This change does not modify `src/`, research scripts, generated reports, CSV
loader behavior, diagnostics behavior, backtester behavior, metrics, factor
formulas, normalization, combination, or strategy logic. It does not fetch
data, download data, connect to a broker, place orders, add credentials,
enable live trading, add paper trading, or make profitability claims.

Validation at the time of this entry:

```text
python -m pytest -q tests/test_lean_smoke_test_scope.py
6 passed

python -m pytest -q
264 passed

python -m compileall src tests research
passed

python -m compileall lean
passed

git diff --check
passed with Windows line-ending conversion warnings only
```

---

## 2026-06-04 - LEAN Implementation Planning Checkpoint

This documentation-only milestone added
`docs/lean_implementation_planning_checkpoint.md` after PR #38 merged.

Assumption: after the LEAN smoke-test design note merged, the next unblocked
safe LEAN-related stage is an implementation planning checkpoint before any
LEAN algorithm file or project scaffold. This keeps the workflow moving while
preserving the merge gate and avoiding external platform access, credentials,
real data downloads, brokerage integration, order execution, live trading,
paper trading, and performance interpretation.

The checkpoint chooses the intended boundary for the first future LEAN code
PR: `lean/README.md`, `lean/smoke_test_algorithm.py`,
`tests/test_lean_smoke_test_scope.py`, `docs/engineering_log.md`, and
`CHANGELOG.md`. It also defines the future algorithm draft scope, static local
validation strategy, review gates, stop conditions, and the recommended next
stage: a minimal non-executing LEAN scaffold with static guardrail tests.

This change does not modify source code, tests, research scripts, generated
reports, CSV loader behavior, diagnostics behavior, backtester behavior,
metrics, data access, or strategy logic. It does not fetch data, download data,
connect to a broker, place orders, add credentials, enable live trading, add
paper trading, or make profitability claims.

Validation at the time of this entry:

```text
python -m pytest -q
258 passed

python -m compileall src tests research
passed

git diff --check
passed with Windows line-ending conversion warnings only
```

---

## 2026-06-04 - LEAN Smoke-Test Design Note

This documentation-only milestone added `docs/lean_smoke_test_design.md` after
the LEAN parity checklist merged.

Assumption: after PR #37 merged, the next unblocked safe LEAN-related stage is
a smoke-test design note, not LEAN algorithm code or a project scaffold. This
keeps the stage aligned with the checklist recommendation while avoiding
external platform access, credentials, real data downloads, brokerage
integration, order execution, live trading, paper trading, or performance
interpretation.

The design note defines future smoke-test preconditions, a minimal future
scenario, a timing contract, smoke-test assertions, diagnostics to preserve,
local-vs-LEAN comparison priorities, experiment-record shape, stop conditions,
and the next planning checkpoint before any future LEAN code PR.

This change does not modify source code, tests, research scripts, generated
reports, CSV loader behavior, diagnostics behavior, backtester behavior,
metrics, data access, or strategy logic. It does not fetch data, download data,
connect to a broker, place orders, add credentials, enable live trading, add
paper trading, or make profitability claims.

Validation at the time of this entry:

```text
python -m pytest -q
258 passed

python -m compileall src tests research
passed

git diff --check
passed with Windows line-ending conversion warnings only
```

---

## 2026-06-04 - LEAN Parity Checklist Planning

This documentation-only milestone added `docs/lean_parity_checklist.md` after
the refreshed QuantConnect/LEAN plan merged.

Assumption: after PR #36 merged and baseline validation passed, the next
unblocked safe stage from `docs/quantconnect_lean_plan.md` is a LEAN parity
checklist or smoke-test plan. The stage is kept documentation-only because the
repository still needs explicit parity gates before any LEAN algorithm,
platform scaffold, real data, credentials, brokerage integration, order
execution, live trading, or performance interpretation.

The checklist maps current local evidence to future LEAN smoke-test
assertions: 12-1 momentum timing, `alpha_009` feature-only status, strict data
validation mindset, IC / Rank IC / quantile spread diagnostics, benchmark
configuration, fees, slippage, cash buffer, simulated order-accounting caveats,
experiment-log requirements, local-vs-LEAN parity review, and stop conditions.

This change does not modify source code, tests, research scripts, generated
reports, CSV loader behavior, diagnostics behavior, backtester behavior,
metrics, data access, or strategy logic. It does not fetch data, download data,
connect to a broker, place orders, add credentials, enable live trading, or
make profitability claims.

Validation at the time of this entry:

```text
python -m pytest -q
258 passed

python -m compileall src tests research
passed

git diff --check
passed with Windows line-ending conversion warnings only
```

---

## 2026-06-04 - QuantConnect/LEAN Plan Refresh After CSV Diagnostics

This documentation-only milestone refreshed `docs/quantconnect_lean_plan.md`
after the local CSV fixture workflow demo merged.

Assumption: after PR #35 merged and baseline validation passed, the next
unblocked safe stage from `docs/original_goal_gap_analysis.md` is Stage F:
refresh the QuantConnect/LEAN plan from the current local modules. The stage is
kept plan-only because the repository is not ready for LEAN algorithm code,
real data, platform access, credentials, brokerage integration, order
execution, or performance interpretation.

The updated plan now records the current local status before any LEAN code:
strict local CSV loaders, committed synthetic CSV fixtures, the local CSV
fixture workflow demo, `alpha_009`, IC / Rank IC diagnostics, quantile spread
diagnostics, experiment logs, and the experiment registry. It maps those local
components to future LEAN planning concepts while preserving the distinction
between local synthetic fixtures, user-provided local CSV work, and platform
subscriptions/history.

The plan also adds diagnostic mapping guidance for IC, Rank IC, and quantile
spread exports from a future LEAN smoke run. Forward returns remain evaluation
targets only and must not become signal inputs. Quantile spread remains a
diagnostic, not a strategy-validation or profitability claim. The recommended
next LEAN-related stage is a parity checklist or smoke-test plan, not an
algorithm implementation.

This change does not modify source code, tests, research scripts, generated
reports, CSV loader behavior, diagnostics behavior, backtester behavior,
metrics, data access, or strategy logic. It does not fetch data, download data,
connect to a broker, place orders, add credentials, enable live trading, or
make profitability claims.

Validation at the time of this entry:

```text
python -m pytest -q
258 passed

python -m compileall src tests research
passed

git diff --check
passed with Windows line-ending conversion warnings only
```

---

## 2026-06-04 - Local CSV Fixture Research Workflow Demo

This code-and-report milestone added a synthetic local CSV fixture workflow
demo after the local CSV loader smoke tests, synthetic IC / Rank IC
diagnostics, and synthetic quantile spread diagnostics had merged.

Assumption: after PR #34 merged, the next unblocked safe stage from
`docs/original_goal_gap_analysis.md` is Stage E: run a complete local-file
workflow on committed synthetic CSV fixtures only. The stage is intentionally
small and uses the already-reviewed local CSV loader, `alpha_009`, IC, Rank IC,
and quantile spread helpers instead of introducing new source-layer behavior.

The new `research/local_csv_fixture_workflow_demo.py` script loads the
committed synthetic adjusted-close and benchmark fixtures under
`tests/fixtures/local_csv_loader_smoke/`, verifies benchmark date alignment,
computes `alpha_009` as a close-only research feature with a one-row diagnostic
window, computes next-row forward returns as evaluation targets only, and runs
IC, Rank IC, and quantile spread diagnostics. The forward returns are not
feature inputs, not a portfolio rule, and not an execution assumption.

The generated report and JSON sidecar log are synthetic fixture diagnostics
only. They are included to prove that the local CSV path can participate in a
caveated, auditable workflow without using real data, downloads, vendor APIs,
credentials, live trading, brokerage integration, order execution, or
profitability claims. The experiment registry is refreshed so the new
synthetic local CSV workflow log is discoverable alongside earlier synthetic
demos.

Focused tests in `tests/test_local_csv_fixture_workflow_demo.py` cover fixture
loading, date and asset alignment, deterministic outputs, report and log
caveats, output-suppression behavior for tests, use of existing loader/feature
and diagnostic helpers, rejection of absolute fixture paths, config
validation, import guardrails, and caveated profitability language.

This change does not modify CSV loader behavior, feature formulas,
normalization, factor combination, diagnostics, backtester behavior, metrics,
or external data access. It does not run a backtest or claim that `alpha_009`
is useful on real market data.

Validation at the time of this entry:

```text
python -m pytest -q tests/test_local_csv_fixture_workflow_demo.py
11 passed

python -m pytest -q
258 passed

python -m compileall src tests research
passed
```

---

## 2026-06-04 - Synthetic Quantile Spread Diagnostics

This code milestone added synthetic-first quantile spread diagnostics to
`src/features/diagnostics.py`.

Assumption: after the synthetic IC / Rank IC diagnostics PR merged, the next
unblocked safe stage from `docs/original_goal_gap_analysis.md` is Stage D: add
a quantile-bucket diagnostic helper using synthetic panels first. The helper is
kept in the existing diagnostics module because it is research visibility
infrastructure, not a strategy, backtest integration, report generator, or data
loader.

The new `factor_quantile_spread` helper computes per-date cross-sectional
factor quantile diagnostics against an already-aligned forward-return
evaluation panel. The helper reports bottom-quantile mean return,
top-quantile mean return, top-minus-bottom spread, valid asset count, and edge
quantile counts. `forward_returns` is treated as an evaluation target supplied
by the caller, not as a feature input.

Missing values are handled conservatively: each date uses only overlapping
non-missing factor and return pairs; missing values are not filled,
forward-filled, backward-filled, or converted to zeros. Dates with too few
valid assets, too few distinct factor values to form the requested quantiles,
or too few assets in either edge quantile return `NaN` for the return and
spread columns while preserving coverage counts.

Focused tests in `tests/test_diagnostics.py` cover hand-calculated
top-minus-bottom spreads, pairwise missing-value overlap without filling,
low-coverage dates, insufficient distinct factor values, minimum edge-bucket
size checks, date and asset alignment validation, invalid string-value
rejection, and quantile-parameter validation.

This change does not modify CSV loader behavior, local CSV fixtures, synthetic
reports, research scripts, feature formulas, normalization, factor combination,
backtester behavior, metrics, data access, execution assumptions, or
performance claims. It does not fetch data, download data, add vendor access,
introduce live trading, add brokerage or order-execution logic, store
credentials, or make profitability claims.

Validation:

```text
python -m pytest -q tests/test_diagnostics.py
58 passed

python -m pytest -q
247 passed

python -m compileall src tests research
passed
```

---

## 2026-06-04 - Synthetic IC And Rank IC Diagnostics

This code milestone added synthetic-first information coefficient diagnostics
to `src/features/diagnostics.py`.

Assumption: after the local CSV loader smoke demo merged, the next unblocked
safe stage from `docs/original_goal_gap_analysis.md` is Stage C: add IC and
Rank IC helpers using synthetic panels first. The implementation is kept in the
existing diagnostics module because the helper is diagnostic research
infrastructure, not a strategy, backtest integration, report generator, or data
loader.

The new `factor_information_coefficient` helper computes a per-date
cross-sectional correlation between an already-prepared factor panel and an
already-aligned forward-return evaluation panel. The helper does not compute
returns, shift dates, select assets, fill missing values, connect to the
backtester, or interpret results. `forward_returns` is explicitly treated as an
evaluation target supplied by the caller, not as a feature input.

The new `factor_rank_information_coefficient` helper wraps the same alignment
and missing-data behavior with Spearman correlation for Rank IC. Dates with
fewer than `min_periods` overlapping valid assets return `NaN`; missing values
are not filled, forward-filled, backward-filled, or converted to zeros.

Focused tests in `tests/test_diagnostics.py` cover hand-calculated Pearson IC,
hand-calculated Spearman Rank IC, pairwise missing-value overlap without
filling, low-coverage dates returning `NaN`, date and asset alignment
validation, invalid string-value rejection, method validation, and
`min_periods` validation. The existing diagnostics import-boundary test still
guards against adding backtest, alpha, reporting, vendor download, or real-data
imports to the diagnostics module.

This change does not modify CSV loader behavior, local CSV fixtures, synthetic
reports, research scripts, feature formulas, normalization, factor combination,
backtester behavior, metrics, data access, execution assumptions, or
performance claims. It does not fetch data, download data, add vendor access,
introduce live trading, add brokerage or order-execution logic, store
credentials, or make profitability claims.

Validation:

```text
python -m pytest -q tests/test_diagnostics.py
38 passed

python -m pytest -q
227 passed

python -m compileall src tests research
passed
```

---

## 2026-06-03 - Local CSV Loader Synthetic Fixture Smoke Demo

This test-focused milestone added a committed synthetic local CSV fixture set
and smoke tests for the existing strict local CSV loader.

Assumption: the next stage recommended by
`docs/original_goal_gap_analysis.md` should be implemented as a focused test
and fixture stage, not as a research script or generated report. This keeps the
stage deterministic and avoids interpreting any result as market evidence.

The new fixtures under `tests/fixtures/local_csv_loader_smoke/` are synthetic,
small, local-only CSV files:

- `synthetic_adjusted_close.csv`
- `synthetic_adjusted_close_with_missing.csv`
- `synthetic_benchmark.csv`

The new smoke tests in `tests/test_local_csv_loader_smoke_demo.py` verify that
the existing loader can read a local wide adjusted-close panel, preserve
expected date indexes and asset columns, produce float-valued panels, align a
benchmark series to the same dates, expose audit summary metadata, and enforce
the missing-value policy. Missing values are rejected by default and preserved
only through explicit `allow_missing=True`; no fill, forward-fill,
backward-fill, or zero default is introduced.

This change does not modify CSV loader source code, feature calculations,
backtester behavior, metrics, research scripts, generated reports,
normalization, factor combination, diagnostics, data access, execution
assumptions, or performance claims. It does not fetch data, download data, add
vendor access, introduce live trading, add brokerage or order-execution logic,
store credentials, or make profitability claims.

Validation:

```text
python -m pytest -q tests/test_local_csv_loader_smoke_demo.py tests/test_csv_loader.py
22 passed

python -m pytest -q
212 passed

python -m compileall src tests research
passed
```

---

## 2026-06-03 - Original Goal Gap Analysis Checkpoint

This documentation-only checkpoint added
`docs/original_goal_gap_analysis.md` before starting any new feature stage.

The analysis compares the original project objective from `PROJECT_SPEC.md`,
`README.md`, and `docs/project_overview.md` against the current implemented
state recorded in checkpoint reports, `docs/engineering_log.md`,
`CHANGELOG.md`, `EXPERIMENT_LOG.md`, `docs/worldquant_alpha_catalog.md`, and
`docs/quantconnect_lean_plan.md`.

The current repository has progressed from governance and skeleton work to a
tested simulated research pipeline with 12-1 momentum, a long-only backtester,
synthetic demos, synthetic experiment logs and registry, WorldQuant catalog and
`alpha_009`, reusable operators, normalization, winsorization, factor
combination, diagnostics, local CSV interface planning, a strict local CSV
loader, real-data readiness documentation, and QuantConnect/LEAN planning.

The main remaining gap is that the project has not yet completed a full
local-CSV-based research study. No real-data IC, Rank IC, quantile spread,
train/validation/test split, benchmark/universe study, or LEAN implementation
exists yet. Paper and live trading remain intentionally out of scope.

The recommended next stage after this checkpoint PR is a local CSV loader smoke
demo using a committed synthetic local fixture only. That stage should verify
local-file workflow wiring without fetching data, interpreting market evidence,
or adding trading functionality.

During the startup checks for this checkpoint, a low-risk workflow command
issue occurred:

- Original mistake: a GitHub PR state command used Bash-style `|| true` inside
  PowerShell.
- Consequence: PowerShell rejected the command before `gh pr view 30` could
  run.
- Evidence: `The token '||' is not a valid statement separator in this
  version.`
- Investigation: the command was written with a Bash fallback despite the
  repository running in a Windows PowerShell shell.
- Correction attempt: reran PR checks as separate PowerShell-compatible
  commands.
- Final fix: `gh pr list --state open` returned no open PRs, and
  `gh pr view 30` confirmed PR #30 was merged.
- Verification: baseline validation passed before the documentation was
  created: `python -m pytest -q` reported 209 passed and
  `python -m compileall src tests research` passed.
- Remaining caveat: future shell snippets in this repository should use
  PowerShell-compatible fallbacks rather than Bash `|| true`.
- Prevention: split optional `gh` probes into separate PowerShell commands or
  use explicit PowerShell error handling.

An additional pre-publish formatting issue occurred during commit:

- Original mistake: `git diff --cached --check` and `git commit` were run in
  the same PowerShell command block.
- Consequence: the whitespace check reported an issue, but the commit still
  completed because the command block did not stop after the failed check.
- Evidence: `docs/original_goal_gap_analysis.md:214: new blank line at EOF.`
- Investigation: the new checkpoint document ended with an extra blank line,
  and the command sequencing allowed the commit to proceed before fixing it.
- Correction attempt: inspected the end of the document, removed the extra EOF
  blank line, and amended the same commit instead of creating a second cleanup
  commit.
- Final fix: the final branch commit contains the corrected document and
  updated engineering log.
- Verification: `git diff --check origin/main..HEAD` was rerun after the amend
  and passed.
- Remaining caveat: Windows LF-to-CRLF warnings can still appear, but they are
  not whitespace errors.
- Prevention: run `git diff --cached --check` as a separate gating command
  before `git commit`, or explicitly stop on failure before committing.

This change does not modify source code, tests, research scripts, generated
reports, feature calculations, backtester behavior, metrics, CSV loader
behavior, normalization, factor combination, diagnostics, data access,
execution assumptions, or performance claims. It does not fetch data, download
data, add vendor access, introduce live trading, add brokerage or
order-execution logic, store credentials, or make profitability claims.

Validation:

```text
python -m pytest -q
209 passed

python -m compileall src tests research
passed
```

---

## 2026-06-03 - WorldQuant Alpha Catalog Status Refresh

This documentation-only milestone refreshed `docs/worldquant_alpha_catalog.md`
after the post-CSV checkpoint identified stale catalog-era wording.

Assumption: the post-CSV checkpoint recommendation to refresh the WorldQuant
catalog is the next unblocked safe stage because PR #29 was merged, `main` was
synced, baseline validation passed, and there were no open pull requests.

The catalog now distinguishes the original Stage 1 classification from the
current repository status: the reusable operator layer exists, `alpha_009` is
implemented and tested as a close-only research feature, other
WorldQuant-style alphas remain unimplemented, and there is no dedicated
WorldQuant-style alpha backtest integration.

The refresh also clarifies that `alpha_009` is not a full strategy, not a
trading recommendation, not connected to a dedicated alpha strategy backtest,
and not evidence of profitability. Remaining close-only candidates require
separate formula review and tests. `alpha_012` remains blocked on volume plus
close schema support, `alpha_101` remains blocked on OHLC support, and VWAP,
market-cap, and industry-neutral categories remain deferred.

This change does not modify source code, tests, research scripts, generated
reports, feature calculations, backtester behavior, metrics, CSV loader
behavior, normalization, factor combination, diagnostics, data access,
execution assumptions, or performance claims. It does not fetch data, download
data, add vendor access, introduce live trading, add brokerage or
order-execution logic, store credentials, or make profitability claims.

Validation:

```text
python -m pytest -q
209 passed

python -m compileall src tests research
passed
```

---

## 2026-06-03 - Active Goal Behavior Rules

This workflow-control milestone updated the long-running staged workflow rules
for bounded autonomous execution.

Assumption: the user's active-goal clarification should be persisted as
controller and Skill guidance, not implemented as source-code behavior.

The controller now states that low-risk ambiguity should be handled by making a
reasonable assumption, recording it in the final report and relevant durable
log, and continuing. It also distinguishes missing workflow/documentation
scaffolds, which can be created in separate workflow-control PRs, from missing
product-behavior artifacts, which require a stop report.

The stop conditions were expanded to cover dirty working trees before new
stages, unclear requirements that could cause destructive or broad
architecture changes, missing credentials or external access, new production
dependencies, unsafe test failures, high or medium review issues, security,
privacy, data-loss, or irreversible-operation risks, scope conflicts with
project governance, and ready PR gates requiring human review or merge.

The staged workflow Skill was updated with the same low-risk ambiguity and
missing-file behavior so future sessions do not require a fresh prompt after
every small step while remaining bounded by safety, scope, validation, and PR
review gates.

This change does not modify source code, tests, research scripts, generated
reports, feature calculations, backtester behavior, metrics, CSV loader
behavior, alpha formulas, normalization, factor combination, diagnostics, data
access, execution assumptions, or performance claims. It does not fetch data,
download data, add vendor access, introduce live trading, add brokerage or
order-execution logic, store credentials, or make profitability claims.

Validation:

```text
python -m pytest -q
209 passed

python -m compileall src tests research
passed

.\scripts\audit-skills.ps1
passed
```

---

## 2026-06-03 - Long-Running Workflow Control Scaffolding

This workflow-control milestone added the supporting process artifacts that the
long-running staged workflow now expects to read before continuing:
`docs/codex_long_running_controller.md`, `docs/decision_log.md`,
`docs/troubleshooting_log.md`, `CHANGELOG.md`, and
`scripts/audit-skills.ps1`.

The controller defines startup checks, merge gates, stage-selection guidance,
stop conditions, logging requirements, validation checks, Skill audit use, and
the rule to pause after PR creation without merging. The decision and
troubleshooting logs capture durable workflow decisions and detailed
failure-to-fix records. The changelog records user-visible repository changes.
The Skill audit script checks local repository Skill files for required
frontmatter, headings, and balanced Markdown code fences.

The staged workflow Skill was updated to read the new controller/log artifacts
and to run `.\scripts\audit-skills.ps1` for workflow-control or Skill changes.

This change does not modify source code, tests, research scripts, generated
reports, feature calculations, backtester behavior, metrics, CSV loader
behavior, alpha formulas, normalization, factor combination, diagnostics, data
access, execution assumptions, or performance claims. It does not fetch data,
download data, add vendor access, introduce live trading, add brokerage or
order-execution logic, store credentials, or make profitability claims.

Validation:

```text
python -m pytest -q
209 passed

python -m compileall src tests research
passed

.\scripts\audit-skills.ps1
passed
```

---

## 2026-06-03 - Beginner-Facing Project Overview

This documentation-only milestone added `docs/project_overview.md` and linked
it from `README.md`.

The overview explains the repository as an AI-assisted, simulated, auditable
equity factor research pipeline. It defines factor, signal, portfolio,
strategy, and conclusion; summarizes current components; lists what the project
is not; records evaluation standards for factor research; and keeps current
limitations visible for synthetic-only results, `alpha_009`, staged local CSV
readiness, and future QuantConnect/LEAN work.

This change does not modify source code, tests, research scripts, generated
reports, feature calculations, backtester behavior, metrics, CSV loader
behavior, alpha formulas, normalization, factor combination, diagnostics, data
access, execution assumptions, or performance claims. It does not fetch data,
download data, add vendor access, introduce live trading, add brokerage or
order-execution logic, store credentials, or make profitability claims.

Validation:

```text
python -m pytest -q
209 passed

python -m compileall src tests research
passed
```

---

## 2026-06-02 - Project Staged Workflow Skill

This research-process milestone added
`.agents/skills/staged-quant-workflow/SKILL.md` so future Codex sessions can
resume the long-running staged workflow without requiring the user to paste a
fresh detailed prompt for every phase.

The Skill records the recurring workflow gates: verify current repo and PR
state, stop at unmerged PR gates, sync latest `main` after a merge, rerun
baseline validation, choose the next stage from current checkpoint evidence,
keep each branch and PR narrowly scoped, open documentation-only or low-risk
checkpoint PRs ready for review, gate code-changing PRs on tests plus read-only
review, and pause after PR creation without merging.

It also preserves the project guardrails: no real data fetching, downloads,
vendor APIs, live trading, brokerage integration, order execution, credentials,
or profitability claims. It records the problem-logging rule that technical,
methodological, environment, testing, workflow, or reasoning problems require a
durable log entry covering the initial mistake, consequence, evidence,
investigation, correction attempts, final fix, validation, remaining caveats,
reflection, and prevention.

This change does not modify source code, tests, strategy logic, feature
calculations, backtester behavior, metrics, generated reports, research scripts,
data access, execution assumptions, or performance claims.

---

## 2026-06-02 - Post-CSV Checkpoint Review

This documentation-only milestone added `docs/post_csv_checkpoint_report.md`
after the CSV interface design, local CSV loader, real-data readiness audit,
LEAN validation mapping, local CSV experiment-log requirements, and CSV loader
missing-value bugfix milestones were merged.

The checkpoint records the current state of the local CSV infrastructure,
baseline validation, read-only guardrail review, stage traceability, remaining
low-severity documentation and roadmap issues, and the recommended next stage:
refreshing the WorldQuant alpha catalog and roadmap status before any new alpha
or data-schema implementation.

This change does not modify source code, tests, research scripts, generated
reports, feature calculations, backtester behavior, CSV loader behavior, or
synthetic demos. It does not fetch data, download data, add vendor access,
introduce live trading, add brokerage or order-execution logic, store
credentials, or make profitability claims.

Validation:

```text
python -m pytest -q
209 passed

python -m compileall src tests research
passed
```

---

## 2026-06-02 - CSV Loader Missing-Value Debug And Fix

This bugfix corrected strict missing-value validation in the local CSV loader
after a WSL-only test failure exposed a pandas version difference.

Initial mistake:

- The first fix assumed that `pd.read_csv(..., keep_default_na=False,
  dtype=str)` was sufficient to preserve raw CSV values through validation.
- The missing-value detector still checked sentinel strings only when
  `values.dtype == object`.
- That assumption held in the Windows validation environment, where the focused
  CSV loader tests and full test suite passed, but it did not cover WSL with
  pandas 3.0.3.

Consequence:

- In WSL, `pd.read_csv(..., dtype=str)` produced a pandas string dtype rather
  than an `object` dtype.
- `_missing_value_mask` therefore skipped the string-sentinel branch for an
  empty wide-price value.
- The empty string was then passed to `pd.to_numeric`, which converted it to
  `NaN` instead of raising before the loader's strict default policy could
  reject it.
- As a result, `load_wide_price_csv(..., allow_missing=False)` accepted a blank
  numeric field that should have failed.

Failing evidence:

```text
tests/test_csv_loader.py::test_load_wide_price_csv_rejects_invalid_or_missing_numeric_values_by_default[]
bad_value = ""
Failed: DID NOT RAISE any of (<class 'TypeError'>, <class 'ValueError'>)
```

The WSL run also showed large apparent diffs across docs, reports, research
scripts, source modules, and tests. Review showed those broad diffs were
line-ending noise from the Windows/WSL working tree, not intended source
changes.

Investigation:

- Confirmed WSL imported the expected module:
  `src/data/csv_loader.py`.
- Confirmed WSL was using pandas 3.0.3.
- Printed `_read_local_csv` and verified it already used
  `keep_default_na=False, dtype=str`.
- Probed a temporary CSV containing a blank `AAPL` field. WSL read the column
  with dtype `str`, represented the blank as `""`, and returned
  `_missing_value_mask == [False, False]`.
- Confirmed `_parse_numeric_column` then returned `[100.0, NaN]` and the loader
  accepted the file instead of raising.

Correction attempts:

- The first Windows-side correction added `dtype=str` and expanded tests for
  `NA` and whitespace-only values. That made Windows tests pass, but it did not
  address pandas string dtype in WSL.
- Applying the saved WSL patch directly on the independent bugfix branch worked
  functionally but introduced whole-file CRLF/LF whitespace noise. That patch
  was restored before commit.

Final fix:

- `_read_local_csv` now reads local CSV files with
  `pd.read_csv(path, keep_default_na=False, dtype=str)` so raw string values are
  preserved before validation.
- `_missing_value_mask` now checks both `object` dtype and pandas string dtype
  via `pd.api.types.is_string_dtype(values.dtype)` before applying the sentinel
  set.
- `tests/test_csv_loader.py` now covers `""`, whitespace-only strings, `nan`,
  `NaN`, `NA`, `null`, and a nonnumeric `bad` value for strict default
  validation.

Verification:

```text
WSL python -m pytest -q tests/test_csv_loader.py
19 passed

WSL python -m pytest -q
209 passed

WSL python -m compileall src tests research
passed

git diff --check origin/main..HEAD
passed
```

Scope review:

- Meaningful branch diff was limited to `src/data/csv_loader.py` and
  `tests/test_csv_loader.py`.
- The direct WSL patch application was rejected as a commit candidate because
  it carried line-ending noise.
- The committed branch used only the minimal semantic patch.

Remaining caveats:

- Windows and WSL can still display noisy diffs if line endings are touched
  broadly.
- Future CSV loader changes should inspect both normal diffs and
  `git diff --ignore-space-at-eol` before staging.
- Environment-specific behavior should be checked when pandas dtype handling is
  part of the bug.

Prevention:

- Treat pandas dtype assumptions as version-sensitive.
- Keep missing-value checks independent of only one dtype spelling.
- When fixing validation behavior, probe the raw value, dtype, missing mask,
  conversion result, and final loader behavior in the environment that reported
  the failure.
- Do not consider a technical fix complete until this type of full debug chain
  is recorded in the relevant engineering log.

This fix did not fetch real data, add vendor access, add live trading, add
brokerage or order-execution logic, store credentials, modify backtester or
metrics behavior, modify synthetic reports, or make profitability claims.

---

## 2026-06-02 - Local CSV Experiment-Log Requirements

This documentation-only milestone updated `EXPERIMENT_LOG.md` with required
record fields for future user-provided local CSV research runs.

The new section requires local source paths, file hashes or version identifiers,
schemas, validation summaries, provenance, price adjustment policy, universe
rules, feature and signal timing, sample splits, benchmark assumptions, costs,
slippage, limitations, failure modes, and next actions before local CSV results
are interpreted.

This change does not modify source code, tests, research scripts, generated
reports, feature calculations, backtester behavior, or synthetic demos. It does
not fetch data, download data, add vendor access, introduce live trading, add
brokerage or order-execution logic, store credentials, or make profitability
claims.

Validation:

```text
python -m pytest -q
passed

python -m compileall src tests research
passed
```

---

## 2026-06-02 - QuantConnect/LEAN CSV Validation Mapping

This documentation-only milestone updated `docs/quantconnect_lean_plan.md` to
map the future local CSV validation checklist to QuantConnect/LEAN data,
calendar, universe, benchmark, fee, slippage, and execution assumptions.

The new mapping treats local CSV validation and LEAN backtests as separate
research artifacts. Local CSV checks improve auditability of user-provided
files, but LEAN runs must still document platform datasets, data normalization,
scheduled event timing, skipped symbols, benchmark configuration, brokerage
model, fee model, slippage model, order type, cash buffer, and diagnostics.

This change does not modify source code, tests, research scripts, generated
reports, feature calculations, backtester behavior, or synthetic demos. It does
not fetch data, download data, add vendor access, introduce live trading, add
brokerage or order-execution logic, store credentials, or make profitability
claims.

Validation:

```text
python -m pytest -q
passed

python -m compileall src tests research
passed
```

---

## 2026-06-02 - Real-Data Readiness Audit Checklist

This documentation-only milestone added `docs/real_data_readiness_audit.md` as a pre-experiment checklist for using user-provided local CSV data.

The checklist covers scope statements, data provenance, schema and loader checks, price adjustment policy, universe construction, benchmark choice, feature and signal timing, sample splits, costs, slippage, experiment-log fields, stop conditions, and an approval gate before any local CSV run is interpreted.

It does not fetch data, download data, choose a vendor, implement a loader, change feature calculations, modify backtester behavior, alter reports, introduce live trading, add brokerage or order-execution logic, store credentials, or make profitability claims.

Validation:

```text
python -m pytest -q
passed

python -m compileall src tests research
passed
```

---

## 2026-06-02 - Local CSV Loader

This milestone added a strict local CSV loader module for user-provided files under `src/data/csv_loader.py`.

The loader supports wide adjusted-close price panels, long adjusted-close price rows that are pivoted to a date-asset panel, and benchmark price series. It reads local `.csv` files only, rejects remote URL-like paths, validates parseable dates, rejects duplicate or unsorted dates where order matters, rejects duplicate long `(date, symbol)` rows, parses numeric fields with explicit errors, preserves missing values only when requested, and rejects non-positive prices.

This does not fetch real data, choose a vendor, add downloads, change feature calculations, modify backtester behavior, alter reports, introduce live trading, add brokerage or order-execution logic, store credentials, or make profitability claims.

Validation:

```text
python -m pytest -q
passed

python -m compileall src tests research
passed
```

---

## 2026-06-02 - CSV Data Interface Design Plan

This documentation-only milestone added `docs/csv_data_interface_plan.md` as a design plan for a future local CSV research interface.

The plan defines intended local CSV data types, proposed wide and long schemas, validation rules, alignment expectations for existing feature/backtest modules, and risks around survivorship bias, corporate actions, delistings, adjusted versus raw prices, vendor differences, and benchmark mismatch.

It does not implement a loader, fetch real data, add remote downloads, change feature calculations, modify backtester behavior, alter reports, introduce live trading, add brokerage or order-execution logic, store credentials, or make profitability claims.

Validation:

```text
python -m pytest -q
passed

python -m compileall src tests research
passed
```

---

## 2026-06-02 - Synthetic Multi-Factor Parameter Sweep

This research-process milestone added a deterministic synthetic-only parameter sweep for the combined-score backtest workflow.

The sweep varies only explicit factor weight sets and selected-asset counts while holding synthetic seeds, date range, transaction cost, signal lag, benchmark, and execution assumptions fixed. It reports every configured case in `reports/synthetic_multifactor_parameter_sweep.md`, writes a JSON log under `reports/experiment_logs/`, and refreshes the synthetic experiment registry.

This is a sensitivity smoke test, not parameter selection or strategy validation. It does not change feature calculations, backtester behavior, strategy logic, real-data access, live trading functionality, brokerage integration, order execution, or profitability claims.

Validation:

```text
python -m pytest -q
passed

python -m compileall src tests research
passed
```

---

## 2026-06-02 - Structured Synthetic Experiment Registry

This research-process milestone added a structured registry helper for the synthetic JSON experiment logs.

The helper validates required log fields and synthetic-research caveats, rejects duplicate experiment IDs, builds a deterministic registry table, and writes `reports/experiment_registry.md` as a caveated review report. The report summarizes existing synthetic logs only; it does not run experiments, recalculate metrics, choose parameters, fetch real data, or make profitability claims.

This does not change feature calculations, strategy logic, backtester behavior, report metrics, data access, live trading functionality, brokerage integration, order execution, or credential handling.

Validation:

```text
python -m pytest -q
passed

python -m compileall src tests research
passed
```

---

## 2026-06-02 - Synthetic Demo Experiment Logging Automation

This research-process milestone added deterministic JSON experiment-log sidecars for the existing synthetic demos.

The logs capture each demo's configuration, synthetic-only data assumptions, caveats, output paths, and diagnostics or metrics. Backtest smoke-test logs also record benchmark choice, transaction-cost assumptions, signal lag, execution-timing assumptions, and the explicit caveat that slippage is not separately modeled.

This does not change feature calculations, strategy logic, backtester behavior, portfolio construction, report metrics, real-data access, brokerage integration, live trading functionality, or profitability claims. The logs are reproducibility and auditability metadata for synthetic workflows only.

Validation:

```text
python -m pytest -q
passed

python -m compileall src tests research
passed
```

---

## 2026-06-02 - Post-4H Checkpoint Review

This documentation-only checkpoint reviewed the repository after the synthetic combined-score backtest smoke test was merged to `main`.

The review synced `main`, confirmed the latest reviewed commit was `6811b58`, reran the full test suite and compile check, and interpreted guardrail grep matches for live trading, brokerage, real-data fetching, and profitability language. The matches were governance warnings, synthetic caveats, LEAN planning caveats, module docstrings, or tests that enforce forbidden-import and warning-language rules.

No source code, tests, strategy logic, backtester behavior, feature calculations, report-generation code, data access, live trading functionality, or profitability claims were changed.

Validation:

```text
python -m pytest -q
171 passed

python -m compileall src tests research
passed
```

---

## 2026-05-28 - Repository Checkpoint Audit And Phase Report

This documentation-only checkpoint captured the project state before moving from individual factor normalization helpers toward factor combination work.

The audit reviewed tracked files, stage traceability, test status, scope guardrails, and current limitations. It did not change source code, tests, strategy logic, reports, real data access, backtester behavior, metrics, or profitability claims.

---

## 2026-05-28 - Factor Correlation Diagnostics

This milestone added diagnostic-only factor correlation infrastructure for aligned factor panels.

The helper measures pairwise Pearson or Spearman relationships across flattened factor panels using overlapping non-missing observations only. It preserves factor names, validates panel alignment, and does not fill missing values.

Factor selection, model training, backtest integration, performance reporting, real data fetching, new alpha formulas, and profitability claims remain deferred.

---

## 2026-05-28 - Factor Combination Helper

This milestone added a narrow helper for combining already-preprocessed factor panels with explicit weights.

The helper enforces exact date and asset alignment, finite non-boolean weights, at least one nonzero weight, and strict missing-value behavior before producing a weighted combined score.

Normalization, factor correlation diagnostics, synthetic alpha smoke demos, backtest integration, real data fetching, new alpha formulas, reports, and profitability claims remain deferred.

---

## 2026-05-28 - Cross-Sectional Factor Winsorization Helper

This milestone added a row-wise winsorization helper for date-indexed asset factor panels.

The helper is intentionally limited to factor preprocessing. It preserves missing values, reuses strict panel validation, and clips each date's cross-section independently using explicit lower and upper quantile bounds.

Factor combination, factor correlation diagnostics, synthetic alpha smoke demos, and backtest integration remain deferred to later PRs.

No backtester behavior, metrics, WorldQuant alpha formulas, reports, real data fetching, or profitability claims were changed.

---

## 2026-05-28 - Synthetic Combined-Score Backtest Smoke Test

This milestone added a synthetic-only smoke test that passes a deterministic combined factor score into the existing long-only backtester.

The workflow generates synthetic prices and synthetic factor panels, applies existing factor preprocessing and normalization helpers, combines z-scored factors with explicit weights, and runs the existing backtester with transaction costs and signal lag.

The output is a workflow diagnostic only. It does not modify backtester or feature helper behavior, fetch real market data, add broker or live trading logic, introduce order execution, or make profitability claims.

---

## 2026-05-28 - Synthetic Multi-Factor Workflow Demo

This milestone added a synthetic-only workflow demo showing how existing factor preprocessing, normalization, diagnostics, and combination helpers can be used together on deterministic factor panels.

The demo applies row-wise winsorization, z-score normalization, rank-based normalization, factor correlation diagnostics, and explicit weighted factor combination before writing a synthetic workflow report.

It does not add backtest integration, portfolio construction, real market data, new alpha formulas, reports beyond the synthetic demo report, live trading functionality, or profitability claims.

---

## 2026-05-27 - Cross-Sectional Z-Score Normalization Helper

This milestone added the first factor normalization helper: cross-sectional z-score normalization for date-indexed asset factor panels.

The helper is intentionally narrow. It reuses the existing strict operator-layer validation and row-wise z-score behavior so missing factor values remain visible, zero-dispersion cross-sections produce `NaN`, and index and asset alignment are preserved.

Rank normalization, factor combination, factor diagnostics, synthetic alpha smoke demos, and backtest integration remain deferred to later PRs.

No backtester behavior, metrics, WorldQuant alpha formulas, reports, real data fetching, or profitability claims were changed.

---

## 2026-05-27 - Rank-Based Factor Normalization Helpers

This milestone added rank-based factor normalization helpers for date-indexed asset factor panels: ordinal cross-sectional ranks and pandas-style percentile ranks.

The helpers are intentionally limited to row-wise ranking across assets. They preserve missing values, reuse strict panel validation, and document that pandas percentile ranks use `pct=True` semantics rather than min-max percentile scaling.

Winsorization, factor combination, factor correlation diagnostics, synthetic alpha smoke demos, and backtest integration remain deferred to later PRs.

No backtester behavior, metrics, WorldQuant alpha formulas, reports, real data fetching, or profitability claims were changed.

---

## 2026-05-25 - Stage 3 Planning Rationale: Start With alpha_009 Only

Stage 3 intentionally starts with a single WorldQuant-style alpha candidate: `alpha_009`. This is a scope-control decision, not a rejection of `alpha_012`, `alpha_101`, or the broader WorldQuant 101 set as future research candidates. The project is deliberately avoiding a bulk implementation milestone because formulaic alpha work is only useful if each formula has clear data requirements, date alignment, missing-data behavior, and tests.

`alpha_009` is the safest first candidate because it is close-only. The repository already has close-price-based feature work, and the Stage 2 reusable operator layer now provides the primitives needed for this formula: strict panel validation, one-period deltas, and full trailing rolling minimum and maximum operators. It does not require volume, OHLC, VWAP, market cap, or industry classification schemas. That makes it a good first formulaic alpha for testing operator reuse, date alignment, missing-data propagation, strict input validation, and no-look-ahead behavior without expanding the data model.

Other candidates remain staged. `alpha_012` requires volume + close data, so it should wait until the project defines a volume schema and adds volume-specific validation tests. `alpha_101` requires OHLC inputs, so it should wait until the project has explicit open, high, low, and close schemas plus safe denominator handling and OHLC alignment tests. VWAP, market cap, and industry-neutral alphas remain deferred until the project has explicit data support and validation rules for those inputs.

The WorldQuant 101 Formulaic Alphas are treated here as educational formulaic alpha references, not guaranteed profitable trading strategies. A formulaic alpha is not a complete strategy. It still requires universe selection, data cleaning, date alignment, signal lag, ranking or normalization, portfolio construction, transaction costs, slippage assumptions, risk controls, benchmark comparison, and out-of-sample validation before it can be evaluated as part of a research workflow.

The implementation philosophy for this project is to keep milestones small and reviewable. Reusable operators are tested before formulas. Formulas are implemented one at a time. Alpha outputs are not connected to the backtester until formula correctness has been reviewed. Real market data is deferred until synthetic and unit-test behavior is stable. No profitability claim is made from implementing a formula alone.

Codex is being used as an engineering agent, not as a strategy oracle. Stage 3 prompts use hard preflight checks, strict allowed-file lists, no-go conditions, self-checks after implementation, read-only review before commit, and separate commit and PR steps. When subagents are used, their role is read-only review or scoped analysis; they are not used to modify the same files concurrently.

The prompt workflow is also designed to be queue-safe. Each prompt checks the active branch, working-tree cleanliness, test status, and allowed file set before proceeding. If a prerequisite fails, the prompt must stop instead of continuing. This prevents later queued tasks from blindly building on a broken, stale, or dirty state.

Explicit Stage 3 non-goals:

- no `alpha_012`
- no `alpha_101`
- no full WQ101 implementation
- no backtester integration
- no performance report
- no real data fetching
- no live trading
- no profitability claim

---

## 2026-05-25 - WorldQuant Alpha#009 Stage 3

This milestone implemented `alpha_009` as the first close-only WorldQuant-style alpha candidate. The function is a research feature only: it calculates a point-in-time-safe signal from close prices and does not define portfolio construction, execution timing, backtest integration, or expected profitability.

The implementation uses the reusable operator layer from Stage 2. It computes one-period close deltas, evaluates full trailing rolling windows over those deltas, and applies the Alpha#009 rule: continue the current delta when the trailing delta window is strictly all positive or strictly all negative; otherwise use the negative current delta. A zero delta falls into the mixed-window branch because the conditions are strict.

Date alignment is explicit: the feature at date `t` may use `close[t]` and earlier closes only, so it is known after the close at `t`. Trading lag remains the responsibility of a later strategy or backtest layer.

Tests were added for hand-calculated positive, negative, mixed, and zero-delta cases; output shape preservation; future-row isolation; missing close behavior; strict input validation; window validation; and absence of backtest integration imports.

No real market data was fetched. No reports were modified. No profitability claim or strategy performance result was added.

Validation at the time of this entry:

```text
python -m pytest -q
60 passed
```

---

## 2026-05-25 - Pull Request and Commit Hygiene Rules

This documentation-only governance update added explicit pull request and commit discipline to `AGENTS.md`.

The project is adopting small, meaningful PR and commit practices to improve reviewability and traceability. The goal is not artificial PR or commit inflation. Trivial edits should not be split just to increase counts, and unrelated changes should not be combined into one PR.

Future alpha work should continue to be split by clear milestones, such as planning, tests or documentation, implementation, read-only review, and PR review.

No source code, tests, strategy logic, backtester behavior, metrics, reports, real data fetching, or profitability claims were changed.

---

## 2026-05-25 - Factor Normalization And Combination Roadmap

This documentation-only roadmap defines the next research infrastructure step before combining factor outputs or connecting WorldQuant-style alphas to the backtester.

The roadmap explains why raw factor values should not be combined directly, distinguishes raw factors from normalized factors, combined scores, and full strategies, and records expected policies for cross-sectional normalization, ranking, winsorization, missing values, factor alignment, and correlation diagnostics.

The intended future sequence is normalization helpers first, factor combination helpers second, factor correlation diagnostics third, an `alpha_009` synthetic feature smoke demo fourth, and backtest integration only after those pieces are tested.

No source code, tests, strategy logic, backtester behavior, metrics, reports, real data fetching, or profitability claims were changed.

---

## 2026-05-23 - WorldQuant Operator Layer Stage 2

This milestone added a reusable pandas operator layer for future WorldQuant-style alpha research. The work is infrastructure only: no alpha formulas, backtest integration, real data fetching, live trading, or profitability claims were added.

The key correctness decisions were to require sorted date-indexed DataFrames, preserve index and columns, use full trailing windows for rolling operators, reject invalid non-numeric panel values instead of silently coercing them to missing data, and require exact index/column matches for pairwise operators such as rolling correlation, rolling covariance, and safe division.

Tests were added for hand-calculated examples, missing-data propagation, invalid input handling, tie behavior in ranks, zero-denominator division, zero cross-sectional standard deviation, full-window rolling behavior, and future-row isolation for time-series operators.

Follow-up review note:

The read-only review found one subtle validation gap: `astype(float)` correctly rejects values such as `"bad"`, but can silently convert string sentinel values such as `"nan"` into real missing values. That behavior would blur the difference between an intentional missing value and an invalid non-numeric data error. The validator was tightened to require numeric, non-boolean dtypes before conversion to a float copy, rejecting object, string, category, boolean, and numeric-looking string columns. Regression tests were added for `"nan"`, `"NaN"`, and `"1.0"` string inputs while preserving support for real numeric `NaN` values in numeric columns. The `ts_rank` docstring was also clarified to state that ties use average rank by default and that `pct=True` returns percentile ranks.

Validation at the time of this entry:

```text
python -m pytest -q
46 passed
```

---

## 2026-05-22 - Backtester Correctness Review: Silent Data Failures, Leakage Tests, and Return Semantics

### Context

This work was part of a correctness audit for a local equity factor research pipeline. The system already had a 12-1 month momentum feature, a minimal long-only cross-sectional backtester, basic metrics, a synthetic-data demo, and a QuantConnect/LEAN implementation plan.

The goal was not to add new strategy features. The goal was to run a strict read-only review first, identify subtle correctness risks, then make targeted fixes with tests. The review focused on failure modes that are especially dangerous in quantitative research: silent data fallbacks, hidden future leakage, ambiguous return semantics, benchmark alignment problems, and weak tests that pass on happy-path examples but fail to protect core invariants.

### What I Was Looking For

The review strategy was to look for places where the system could appear to work while producing misleading research output.

The main checks were:

- Where missing data could be silently converted into plausible market behavior.
- Where default values could make metrics look normal while hiding data-quality issues.
- Where signal and return alignment could allow same-day or future information leakage.
- Where tests asserted surface behavior but not the underlying correctness invariant.
- Whether benchmark handling had the same data-quality discipline as strategy returns.
- Whether momentum window tests covered nontrivial skip windows, not only the simplest case.
- Whether the backtest output exposed enough diagnostics to evaluate whether the result was trustworthy.

This was a correctness audit, not a performance optimization pass.

### Issues Found And Fixed

#### 1. Missing Held-Asset Prices Were Silently Treated As 0% Return

The issue:

The backtester computed asset returns and then filled missing returns with zero. That meant if an asset was already held and its next price was missing, the system treated the missing return as a real 0% return.

Why it was subtle:

This does not crash. The equity curve remains smooth, metrics still compute, and tests using complete synthetic data all pass. The failure only appears when real data has gaps, stale symbols, delistings, vendor issues, or incomplete histories.

Risk:

A missing price is not the same as a flat price. Treating missing data as 0% return can silently contaminate the equity curve, drawdown, volatility, turnover-adjusted performance, and benchmark-relative metrics.

Correct behavior:

For a first-phase research engine, the safest default is to fail loudly when a held asset has missing return data.

Fix:

Added an explicit missing held-price policy in `src/backtest/portfolio.py`:

- default: `missing_price_policy="raise"`
- diagnostic fallback: `missing_price_policy="zero_return"`

The default now raises `ValueError` when a held asset has a missing return. The zero-return behavior still exists only as an explicit, documented fallback.

Verification:

Added tests in `tests/test_backtest_portfolio.py` that confirm:

- default behavior raises when a held asset has missing return data.
- explicit `zero_return` policy allows the fallback and records the assumption.

#### 2. Future-Signal Leakage Test Was Too Weak

The issue:

The original future-signal test did not force a disagreement between the lagged signal and the same-day signal on the checked rebalance date. As a result, the test could still pass even if the backtester accidentally used same-day signals.

Why it was subtle:

The implementation was correct, but the test was not strong enough to protect the invariant. A test can give false confidence when it checks a scenario where both the correct and incorrect implementations produce the same output.

Risk:

In a backtest, using same-day or future signals can create inflated performance that looks legitimate. This is one of the most dangerous classes of research bugs because it often improves results instead of causing failures.

Correct behavior:

A rebalance on date `t` with `signal_lag_periods=1` must use the signal from the previous available date, not the signal stamped at `t`.

Fix:

Strengthened the test setup:

- date 0 signal ranks asset A highest.
- date 1 signal ranks asset B highest.
- date 1 rebalance must still hold asset A.
- if signal shifting is removed, the test fails because date 1 would hold asset B.

Verification:

The updated test directly protects the signal-lag invariant.

#### 3. `total_return` Used `equity_curve.iloc[0]` Instead Of Explicit Initial Capital

The issue:

The metrics function calculated total return as:

```text
final_equity / equity_curve.iloc[0] - 1
```

This assumes the first equity curve value is always the starting capital.

Why it was subtle:

With the default signal lag, first-row equity often remains equal to initial capital, so the issue is hidden. But if first-row trading costs or other initial adjustments exist, `equity_curve.iloc[0]` is no longer the true capital base.

Risk:

Return metrics can understate or hide first-period costs. The meaning of total return becomes dependent on how the equity curve is indexed rather than on an explicit capital convention.

Correct behavior:

Total return should be measured against the known initial capital base.

Fix:

Updated `src/backtest/metrics.py` so `calculate_basic_metrics` accepts and uses explicit `initial_capital`:

```text
total_return = final_equity / initial_capital - 1
```

Benchmark total return now uses the same explicit base.

While adding the test, I also found that first-row turnover was not being counted correctly when `signal_lag_periods=0`. That was fixed so first-row entry costs can be represented.

Verification:

Added a test where first-row trading costs exist. The test verifies that total return includes those costs instead of using the already-cost-adjusted first equity value as the denominator.

#### 4. Missing Benchmark Prices Were Silently Filled As Zero Returns

The issue:

Benchmark prices were reindexed to strategy dates. Missing benchmark returns were then filled with zero.

Why it was subtle:

This makes benchmark series look complete even when benchmark data is missing. The benchmark equity curve remains usable, so the problem is easy to miss.

Risk:

A missing benchmark return is not neutral. Filling it with zero makes a concrete assumption that the benchmark was flat. That can distort benchmark total return, excess return, alpha-like diagnostics, and performance interpretation.

Correct behavior:

Benchmark data gaps should be explicit.

Fix:

Added a benchmark missing-data policy in `src/backtest/portfolio.py`:

- default: `benchmark_missing_policy="raise"`
- diagnostic fallback: `benchmark_missing_policy="zero_return"`

The default raises `ValueError` if benchmark prices are missing on strategy dates.

Verification:

Added tests for both default raise behavior and explicit zero-return fallback.

#### 5. Momentum Skip-Window Tests Did Not Cover Wider Skipped Windows

The issue:

Momentum tests covered a simple skip case, but not `skip_periods > 1`.

Why it was subtle:

The implementation used explicit shifts correctly, but off-by-one errors in momentum features often appear only when the skipped window is wider than one period.

Risk:

A wrong implementation could accidentally use prices inside the skipped recent window, or use the wrong boundary price, while still passing simple tests.

Correct behavior:

For a signal date `t`, the formula should be:

```text
momentum[t] = price[t - skip_periods] / price[t - lookback_periods] - 1
```

Interior prices between `t - skip_periods + 1` and `t` should not affect the signal.

Fix:

Added a test with `skip_periods=3` in `tests/test_momentum.py`:

- changing an interior skipped-window price does not change momentum.
- changing the boundary price at `t - skip_periods` does change momentum.

Verification:

The test protects both sides of the invariant: ignored interior prices and included boundary price.

#### 6. Signal Coverage Was Not Exposed

The issue:

After aligning signals to the price index and columns, the caller had no quick way to see how much signal data remained non-null.

Why it was subtle:

The backtester can still run with sparse signals. It may simply hold fewer names, skip assets, or produce plausible results. Without signal coverage diagnostics, a user may not realize the backtest is running on weak or incomplete signal data.

Risk:

A strategy can appear valid while most of its intended universe has missing signals.

Correct behavior:

Signal coverage should be visible as part of backtest assumptions or diagnostics.

Fix:

Added aligned signal coverage to the backtest result assumptions:

```text
result.assumptions["aligned_signal_coverage"]
```

Verification:

Added a test asserting full coverage in a complete signal example.

### Deep Reasoning

These issues share a common pattern: the system was mostly correct on clean synthetic data, but several defaults could hide problems once the data became messy.

The biggest engineering risk in a backtester is not always a crash. Often the bigger risk is a plausible number produced from bad assumptions.

Examples:

- A missing held-asset return filled with `0.0` is not neutral. It converts a data-quality issue into a fake market observation.
- `equity_curve.iloc[0]` looks like a convenient base, but it conflates starting capital with first recorded portfolio value.
- A missing benchmark return filled with zero does not mean unknown; it means the benchmark was flat.
- A future-leakage test must use inputs where the correct and incorrect implementations diverge. Otherwise the test only verifies that code runs.
- Signal coverage is part of backtest credibility. It is not just debugging metadata.

The broader lesson is that a research pipeline needs explicit semantics at the boundaries: data availability, signal timing, return calculation, benchmark alignment, and missing-data behavior.

### Tests Added Or Strengthened

The test suite was strengthened around specific invariants.

- Held asset missing price: verifies default behavior raises when a held asset has missing return data.
- Explicit zero-return fallback: verifies the fallback is opt-in and visible in assumptions.
- Future-signal leakage: verifies date `t` rebalance uses date `t-1` signal when `signal_lag_periods=1`.
- Total return base: verifies first-row costs are included when measuring return against `initial_capital`.
- Benchmark missing data: verifies missing benchmark dates raise by default.
- Benchmark zero-return fallback: verifies benchmark zero-return behavior is opt-in and documented through assumptions.
- Momentum `skip_periods > 1`: verifies skipped-window interior prices do not affect the signal, while the boundary price does.
- Signal coverage: verifies aligned signal coverage is exposed in backtest assumptions.

These tests are not just coverage additions. Each one protects a correctness invariant that could otherwise silently fail.

### Outcome

The system moved from "runs correctly on clean examples" toward "fails loudly on dangerous data assumptions."

Key improvements:

- Missing held-asset prices no longer silently freeze P&L.
- Benchmark data gaps no longer silently become flat benchmark returns.
- Total return now has an explicit capital base.
- Signal lag behavior is protected by a stronger leakage test.
- Momentum window behavior is tested for wider skip periods.
- Signal coverage is exposed as a first-pass observability diagnostic.

No real market data was fetched. No live trading was added. No profitability claims were made.

Validation at the time of this entry:

```text
python -m pytest -q
24 passed

python -m compileall src tests research
passed

python -m research.synthetic_momentum_demo
passed
```

### Interview Story Version

Situation:

I was building a local quantitative research pipeline with a 12-1 momentum feature, a long-only cross-sectional backtester, basic metrics, and a synthetic-data demo. Before adding more features, I wanted to audit the implementation for correctness risks that could invalidate future research.

Task:

The goal was to perform a strict read-only review first, identify subtle bugs, then make targeted fixes without changing project scope. I focused on look-ahead bias, missing data behavior, return semantics, benchmark alignment, and whether the tests actually protected the intended invariants.

Action:

I inspected the momentum calculation, portfolio return path, benchmark handling, metrics calculation, and tests. The code was mostly correct on the happy path, but I found several silent failure modes. Held-asset missing returns were being filled as 0%, benchmark gaps were also effectively frozen, and total return inferred its base from the first equity curve value. I also found that the future-signal leakage test would not necessarily fail if signal lagging were removed.

I fixed these with explicit policies and stronger tests. Missing held-asset prices now raise by default. Benchmark gaps raise by default. Total return uses explicit initial capital. The future-leakage test now constructs a case where same-day and lagged signals choose different assets. I also added a wider momentum skip-window test and exposed signal coverage in the backtest assumptions.

Result:

The backtester became more auditable and less likely to produce misleading results from bad data or ambiguous accounting. The final checks passed: the full pytest suite, compile check, and synthetic demo all ran successfully. More importantly, the tests now protect the correctness assumptions that matter most for a financial research pipeline.

### Resume / Performance Review Bullets

- Performed a correctness audit of a Python quantitative backtesting pipeline, identifying silent data-quality failures in held-asset returns, benchmark alignment, and return-base semantics.
- Strengthened backtest invariants by adding explicit missing-data policies, signal-lag validation, initial-capital-based return calculation, and signal coverage diagnostics.
- Improved unit tests to catch future-signal leakage, momentum window off-by-one errors, benchmark data gaps, and missing held-price behavior.
- Converted ambiguous silent fallbacks into explicit default failures with opt-in diagnostic policies for synthetic or controlled research scenarios.
- Preserved project scope by fixing correctness issues without adding live trading, external data fetching, or unsupported profitability claims.

### PR Summary Draft

This change tightens correctness guarantees in the research backtester and momentum tests. Missing held-asset returns and missing benchmark prices now raise by default instead of being silently treated as zero-return observations. Total return is now calculated against explicit `initial_capital`, avoiding ambiguity when the first equity-curve row already includes costs. The signal-lag test was strengthened so it fails if same-day signals are accidentally used. Momentum tests now cover wider skipped windows, and the backtest result exposes aligned signal coverage for basic observability.

Tests added or strengthened cover held-asset missing prices, explicit zero-return fallback policies, future-signal leakage, total-return base semantics, benchmark missing-data handling, `skip_periods > 1` momentum behavior, and signal coverage exposure.

---

## 2026-05-22 - WorldQuant Alpha Catalog Stage 1

This was a documentation-only, catalog-first milestone for adding WorldQuant-style alpha research to the project. The work created `docs/worldquant_alpha_catalog.md` to classify the 101 Formulaic Alpha references by data requirement and priority before any implementation work.

No alpha code, operator layer, real market data, or backtest integration was added. The catalog explicitly treats the formulas as educational research references, not trading recommendations or guaranteed profitable strategies.

The next milestone is operator-layer implementation and tests, not alpha backtesting.

Validation:

```text
python -m pytest -q
24 passed
```

---
