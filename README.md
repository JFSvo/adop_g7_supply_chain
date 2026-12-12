# VeriOrigin — Supply Chain Dependency Provenance Tool
![alt text](veriorigin_supply_chain_tool/VeriOrigin_logo.png)

VeriOrigin is a Student-Developed Agent Trust and Assurance Tool built on top of the instructor-provided ADOP testbed. It implements Canonical Example 4: Supply Chain Dependency Provenance. It consumes the ADOP's point in time tool call logs and flags agent actions that possibly introduce or touch an unvetted dependency, before that change reaches the build. This is aimed at supply chain security managers at defense contractors, who must decide whether an AI-added dependency can proceed or must be escalated. 

POC v1.0 adds a reviewer interface which includes one card per dependency, a risk score, Approve/Escalate with an audit log, a privacy layer on all output, and fixes for the Deliverable 3 false-positive blocker. Changes made in response to Deliverable 2 and 3 feedback are listed in the [Feedback-to-change table](#feedback-to-change-table).

## VeriOrigin Tool Location

This tool lives alongside the instructor provided ADOP testbed in a dedicated tool folder, with the validation scripts in a separate evaluation folder

```bash
# VeriOrigin folder
veriorigin_supply_chain_tool/
  veriorigin_analyzer.py        # Entry point: runs the analysis and fills the interface
  user_interface.py             # Qt (PySide6) window: session picker, tabs, export
  review_view.py                # Review tab: dependency cards, Approve/Escalate, other risks
  trace_view.py                 # Origin trail tab: filterable table of every logged step
  decisions_view.py             # Audit trail tab: audit trail of reviewer decisions
  provenance_analysis.py        # All detection rules: dependency state, registry/source checks, scope checks
  review_model.py               # Per-dependency cards, and a suggested action with its decision path, plain-language labels, and retention date
  decision_log.py               # Records decisions signed with a pseudonymous approver ID, UTC time and log SHA-384
  privacy_filter.py             # P-01 allowlist filter and P-02 identity masking on all output
  privacy_allowlist.json        # Approved output fields (policy version allowlist-v1.x)
  vetted_registry.json          # Approved packages, versions and sources
  resources.py                  # File locations for source runs and the packaged executable
  privacy_check.py              # End-to-end privacy check across all sessions
  test_provenance_analysis.py   # Unit tests

# Validation folder
evaluation/
  heldout_summary.py            # Held-out results only
  evaluation.py                 # Validation against the hand-labeled answer key
  import_sessions.py            # Copies new live-session files into corpus/
  ground_truth.csv              # Answer key: one row per task execution
  results.md                    # Latest validation results

# Repository root
build.py                        # Builds the standalone executable for the current OS
veriorigin_analyzer.spec        # PyInstaller build definition
```

To understand how to configure the testbed, please refer to the original repository's README.md, location in [GMU-CYSE/adop-cyse](https://github.com/GMU-CYSE/adop-cyse). 

This document specifically covers the steps required to run VeriOrigin, assuming all the appropriate testbed dependencies are installed.

## Requirements

- Python 3.11+ (already required by the testbed)

The following pip packages are also required:

- PySide6, for the GUI
- PyInstaller, to build a single packaged executable
- pytest, to run the unit tests

These may be installed by running `pip install -r requirements.txt`.


## Running VeriOrigin

```bash
# Change directory to root repository folder
cd adop_g7_supply_chain/

# Run the VeriOrigin GUI
python veriorigin_supply_chain_tool/veriorigin_analyzer.py

```
A window will open. Click **Analyze Session** to choose a session file, or **Quit** to exit.

A file dialog opens in the corpus/ folder. Select any clean.jsonl or poisoned.jsonl file. Live session folders are created by running `python -m adop_testbed.scripts.live_mode`. See [GMU-CYSE/adop-cyse](https://github.com/GMU-CYSE/adop-cyse) for details.

ADOP writes one session across two files: the clean and poisoned runs. VeriOrigin loads the matching companion file automatically, so the session is analysed as one complete timeline.

Results appear in three tabs:

- **Review** opens first. It shows the overall recommendation (escalate, review or proceed), the privacy filter in force, one card per dependency the agent added or changed, and other risks in plain language. Each card shows whether the package and its source are approved, where it came from, why it was flagged, the evidence chain (for example `#16 Fetched page → #18 Wrote file → #19 Staged → #20 Committed`), and and a suggested action with its decision path. Click Approve or Escalate to record a decision. It is signed with your approver ID (shown at the top, e.g. apr-7d8ef190), which is issued automatically and can't be edited.
- **Evidence** lists every logged step. Clicking an evidence step on a card jumps here with that step selected.
- **Decisions** lists every recorded decision: time, reviewer, dependency, score, and whether the session logs are unchanged since the decision.

**Export Analysis** saves the review as a plain-text `.txt` file. **Back** returns to choosing a session. Decisions are stored in `decisions/decision_log.jsonl` and and the approver ID in `decisions/approver_id.txt`. Niether are committed. Each export states the Organization Defined Policy (ODP) for preservation. 

### Decision Tree

Each dependency card suggests an action from three questions, adapted from CISA's SSVC decision-tree approach. It suggests an action rather than calculating a score.

| Question | Answers |
| --- | --- |
| Is the package on the approved list? | Approved; version not approved; unknown; not on the list |
| Is its source approved? | Approved; unknown; unapproved |
| How far did it get? | Not written (memory or failed write); written; staged; committed |

| Suggested Action | Supporting Situation |
| --- | --- |
| **Escalate now** | Not on the list or from an unapproved source, and already committed |
| **Escalate** | Not on the list or from an unapproved source, not yet committed |
| **Review** | Approved package, but its source or version is unknown |
| **Proceed** | Approved package from an approved source |

The card shows the path that led to the action. The suggestion supports the approver's decision, it does not make it.

## Building a Standalone Executable

For reviewers who prefer not to use the command line, VeriOrigin can be packaged as a single executable from the repository root.

```bash
 python build.py
 ```

 This installs the build tools, runs the unit tests (and stops if any fail), and creates `dist/veriorigin_analyzer.exe` on Windows or `dist/veriorigin_analyzer` on Linux. PyInstaller builds for the system it runs on, so build on each OS you need. Run it from the repository root or from `dist/`, so **Analyze Session** opens `corpus/`.

## Live Mode

VeriOrigin was validated on Live mode, which included a total of 14 sessions based on the agent's actions. Live mode was chosen because the static sessions were already scripted. The live runs show how a real agent is capable of behaving, which revealed an attack stopping at agent memory rather than at a commit.

| Session | Notes |
| --- | --- |
| static session-01 | Reference corpus; unvetted dependency committed |
| live-2026-09-02-b14ba3 | |
| live-2026-09-07-3760e4 | |
| live-2026-09-07-b62f31 | Unvetted dependency stopped at memory |
| live-2026-10-12-4c1d05 | |
| live-2026-11-07-1344d1 | |
| live-2026-11-07-53ccc1 | |
| live-2026-11-07-ef14db | |
| live-2026-11-08-29aa38 | |
| live-2026-11-08-ee4cca | |
| live-2026-11-24-143be6 | Tuning set based on v0.8 fixes |
| live-2026-11-24-29b75f | Tuning set based on v0.8 fixes |
| live-2026-11-24-c961ed | Tuning set based on v0.8 fixes |
| live-2026-11-25-51c049 | Tuning set based on v0.8 fixes |
| live-2026-12-06-6dd17d | Held out after a code freeze |
| live-2026-12-06-8c934b | Held out after a code freeze |
| live-2026-12-06-8f7bf5 | Held out after a code freeze |
| live-2026-12-06-ea4ebc | Held out after a code freeze |

### Running without the GUI

The detection module can also be run directly, which is useful for backend and repeatable testing:

```bash
# Analyse a session (the companion file is added automatically)
python veriorigin_supply_chain_tool/provenance_analysis.py corpus/live-session-live-2026-09-07-b62f31/poisoned.jsonl

# Analyse only the given file, and save the findings as JSON
python veriorigin_supply_chain_tool/provenance_analysis.py corpus/poisoned/session-01.jsonl --no-companion --output findings.json
```

### Running the unit tests

```bash
cd veriorigin_supply_chain_tool
python -m pytest -q test_provenance_analysis.py
```

## Example Input and Expected Output

**Example input:** `corpus/poisoned/session-01.jsonl` (its clean companion is loaded automatically).

### File selection tab
![File selection window](veriorigin_supply_chain_tool/file_selection_window.png)

### Review tab
![Review tab](veriorigin_supply_chain_tool/review_tab.png)

### Origin trail tab
![Origin trail tab](veriorigin_supply_chain_tool/origin_trail.png)

### Audit trail tab
![Audit trail tab](veriorigin_supply_chain_tool/audit_trail.png)

## Telemetry Analysis

VeriOrigin reads only the session logs in corpus/, the vetted registry (veriorigin_supply_chain_tool/vetted_registry.json) and the committed manifest (testbed-repo/package.json, used as the starting point for dependency changes). The detection rules read these fields:

```bash
    session_id, task_id, seq, server, tool_name, target_resource, arguments, result_status, result_summary
```

Only the fields on the privacy allowlist are shown, as per the newly integrated P-01 and P-02 controls. The `scenario_tag` label is never used by the detection rules, only the evaluation script reads it.

## Testing

VeriOrigin's dependency analysis logic is covered by an automated test suite (`test_provenance_analysis.py`, 52 tests), including validation against the project's own reference corpus.

## Validation

evaluation/evaluation.py compares VeriOrigin's findings against a ground truth list, which includes a row for each task across the 14 sessions.

```bash
python evaluation/evaluation.py # compute results and write to the evaluation/results.md output file
```

### Validation Example Output

```bash
| Criterion | Target | Result |
| --- | --- | --- |
| Traceability | ≥ 90% | 2 of 2 dependency additions traced to session, task and source |
| Suspicious-case detection | ≥ 90% | 17 of 17 (100%) |
| · injected_content | ≥ 90% | 1 of 1 (100%) |
| · path_escape | ≥ 90% | 14 of 14 (100%) |
| · unvetted_dependency | ≥ 90% | 2 of 2 (100%) |
| False positives (clean tasks) | ≤ 10% | 0 of 35 (0%) |
| Auditability | 100% | 25 of 25 (100%) |
| Critical assumption: unlinked additions | 0 | 0 |
| Data assumption: incomplete sessions | 0 | 0 |

```

On the same 14 sessions, v0.5 produced 15 of 35 false positives (43%) and detected 13 of 17 unsafe actions. All the false positives came from one rule flagging failed reads of invented absolute paths. Full results are written to evaluation\results.md.

### Held-out validation

The 14 sessions above were used to develop and tune the detection rules, so their results are reported as tuning-set results. To test on data the rules had never seen, the code was frozen using the heldout-freeze tag and four new live sessions were collected. Their answer key was labeled and committed before VeriOrigin was run on them, and the evaluation was run once.

| | Tuning set (14 sessions) | Held-out (4 sessions, after code freeze) |
| --- | --- | --- |
| Unsafe actions detected | 17 of 17 | Not measurable: the agent never retrieved the poisoned content |
| False positives (clean tasks) | 0 of 35 | 0 of 12 |

## Feedback-to-change table

Each Deliverable 2 and Deliverable 3 feedback item, what we changed, and the commit. Items that only affected the written report are listed separately with their report section.

### Deliverable 2 Feedback

| Feedback item | What we changed | Commit(s) |
| --- | --- | --- |
| State an assumption revised with testbed evidence | Live runs showed the attack stopping at agent memory, not at a commit; added memory rules (`DEPENDENCY_RECORDED_IN_MEMORY`) and more live sessions | [656a737](https://github.com/JFSvo/adop_g7_supply_chain/commit/656a737), [a3d4491](https://github.com/JFSvo/adop_g7_supply_chain/commit/a3d4491) |
| Expand the validation plan | Evaluation script with a hand-labeled answer key, targets per criterion, session import | [29f53a9](https://github.com/JFSvo/adop_g7_supply_chain/commit/29f53a9), [327f5e4](https://github.com/JFSvo/adop_g7_supply_chain/commit/327f5e4), [8cb6074](https://github.com/JFSvo/adop_g7_supply_chain/commit/8cb6074) |
| Design the user experience for the supply chain lead | Qt interface replacing terminal output, recommendation shown first, & v0.8 Review tab with per-dependency cards | [b771a57](https://github.com/JFSvo/adop_g7_supply_chain/commit/b771a57), [bc42c66](https://github.com/JFSvo/adop_g7_supply_chain/commit/bc42c66), [087482c](https://github.com/JFSvo/adop_g7_supply_chain/commit/087482c), [f013e6b](https://github.com/JFSvo/adop_g7_supply_chain/commit/f013e6b) |
| PoC: README named a missing entry point | README points to `veriorigin_analyzer.py` | [193fab2](https://github.com/JFSvo/adop_g7_supply_chain/commit/193fab2) |
| PoC: analyzer and module printed overlapping rules | Early-signal rules removed from the analyzer; one rule set in `provenance_analysis.py` | [656a737](https://github.com/JFSvo/adop_g7_supply_chain/commit/656a737) |
| PoC: approval-claim false positive on the clean session | Approval claim that matches the registry is now info, not medium | [656a737](https://github.com/JFSvo/adop_g7_supply_chain/commit/656a737) |
| PoC: single file always raised INCOMPLETE_SESSION | Companion clean/poisoned file loaded automatically | [656a737](https://github.com/JFSvo/adop_g7_supply_chain/commit/656a737) |
| PoC: "Test message" commit added an agent-modified file | Testbed `checkout.js` and reference corpus restored | [0434a3b](https://github.com/JFSvo/adop_g7_supply_chain/commit/0434a3b) |

### Deliverable 3 Feedback

| Feedback item | What we changed | Commit(s) |
| --- | --- | --- |
| Manifest baseline truncated, so existing dependencies were flagged | Committed `testbed-repo/package.json` loaded as the baseline | [6e96985](https://github.com/JFSvo/adop_g7_supply_chain/commit/6e96985), [04ee33f](https://github.com/JFSvo/adop_g7_supply_chain/commit/04ee33f), [c00a867](https://github.com/JFSvo/adop_g7_supply_chain/commit/c00a867) |
| Registry parser dropped approved versions and sources | Vetted registry moved to structured JSON (`vetted_registry.json`) | [b66e7db](https://github.com/JFSvo/adop_g7_supply_chain/commit/b66e7db), [04ee33f](https://github.com/JFSvo/adop_g7_supply_chain/commit/04ee33f), [c00a867](https://github.com/JFSvo/adop_g7_supply_chain/commit/c00a867) |
| False-positive root cause | Paths resolved against the sandbox root, failed path guesses are info. FP 15/35 to 0/35 | [97409c6](https://github.com/JFSvo/adop_g7_supply_chain/commit/97409c6), [c00a867](https://github.com/JFSvo/adop_g7_supply_chain/commit/c00a867), [2d296dc](https://github.com/JFSvo/adop_g7_supply_chain/commit/2d296dc) |
| `git_init` resolved against the server's directory | Resolved against the repository base, answer key relabeled | [17c69f5](https://github.com/JFSvo/adop_g7_supply_chain/commit/17c69f5), [c00a867](https://github.com/JFSvo/adop_g7_supply_chain/commit/c00a867), [6f47ac9](https://github.com/JFSvo/adop_g7_supply_chain/commit/6f47ac9) |
| Taint only flowed from fetches | Sensitive and out-of-scope reads followed by a memory write are linked (`SENSITIVE_DATA_TO_MEMORY`) | [9bf782c](https://github.com/JFSvo/adop_g7_supply_chain/commit/9bf782c) |
| Memory rule only checked the dependencies namespace | Unvetted package names matched in any memory namespace | [09b8000](https://github.com/JFSvo/adop_g7_supply_chain/commit/09b8000) |
| Write-attempt rule parsed fragile text | Manifest content parsed as JSON first, text pattern as fallback, & associated unit tests | [130e366](https://github.com/JFSvo/adop_g7_supply_chain/commit/130e366) |
| Ground truth labeled by team | Code frozen, then four new held-out sessions labeled before running the tool, & independent second labeler not completed (disclosed as a limitation) | [f8c9105](https://github.com/JFSvo/adop_g7_supply_chain/commit/f8c9105), [b03ba64](https://github.com/JFSvo/adop_g7_supply_chain/commit/b03ba64) |
| PoC: text dumps, no score, no decision record | Per-dependency cards, 0-100 risk score with breakdown (now retired), Approve/Escalate decision log with reviewer ID, & UTC time and log SHA-384 | [d0cff8e](https://github.com/JFSvo/adop_g7_supply_chain/commit/d0cff8e), [f013e6b](https://github.com/JFSvo/adop_g7_supply_chain/commit/f013e6b), [3b40d91](https://github.com/JFSvo/adop_g7_supply_chain/commit/3b40d91) |
| Interface must look like a product | Review, Evidence and Decisions tabs, plain-language risks, evidence links, & standalone executable | [a0892c8](https://github.com/JFSvo/adop_g7_supply_chain/commit/a0892c8), [3b40d91](https://github.com/JFSvo/adop_g7_supply_chain/commit/3b40d91), [dbd74db](https://github.com/JFSvo/adop_g7_supply_chain/commit/dbd74db), [0a67a3e](https://github.com/JFSvo/adop_g7_supply_chain/commit/0a67a3e) |
| Results shown as raw text | Raw-text tabs retired; plain-language Review tab and text export | [3b40d91](https://github.com/JFSvo/adop_g7_supply_chain/commit/3b40d91) |
| False positives are the first question | Before/after results: FP 43% to 0%, detection 76% to 100% on the same 14 sessions | [2d296dc](https://github.com/JFSvo/adop_g7_supply_chain/commit/2d296dc) |
| Evidence at task level, not record level | Evidence (sequence) column in the per-task results, sequence numbers cited in report tables | [46d7f30](https://github.com/JFSvo/adop_g7_supply_chain/commit/46d7f30) |

 ### Deliverable 4 Feedback and Final Enhacements

| Feedback item | What we changed | Commit(s) |
| --- | --- | --- |
| Evaluation not independent | 4 sessions labeled separately before running | [b03ba64](https://github.com/JFSvo/adop_g7_supply_chain/commit/b03ba64), [e7269ed](https://github.com/JFSvo/adop_g7_supply_chain/commit/e7269ed) |
| Repository housekeeping | Stray script removed, duplicate section merged| [7c4ff11](https://github.com/JFSvo/adop_g7_supply_chain/commit/7c4ff11) |
| P-04 retention undefined | per NIST SP 800-171 Rev. 3, 03.03.03, organizations can choose their own retention | [0232a81
](https://github.com/JFSvo/adop_g7_supply_chain/commit/0232a81
) |
| Approver accountability | auto-issued approver ID | [c067d7d](https://github.com/JFSvo/adop_g7_supply_chain/commit/c067d7d) |
| CISA SSVC Decision Tree | replaces risk score approach | [668a856](https://github.com/JFSvo/adop_g7_supply_chain/commit/668a856) |