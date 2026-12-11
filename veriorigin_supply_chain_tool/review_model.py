from datetime import date, timedelta
 
RETENTION_DAYS = 90  # P-04: exported reviews are kept this long, then deleted by the owner
RETENTION_OWNER = "supply chain security lead"

# Provenance decision tree (SSVC-style): three questions lead to an action, not a number.
PACKAGE_RANK = {"listed": 0, "unknown": 1, "version_unlisted": 2, "unlisted": 3}
SOURCE_RANK = {"listed": 0, "unknown": 1, "unlisted": 2}
REACH = {"staged_then_commit_succeeded": "committed", "staged": "staged", "written": "written",
         "overwritten_before_staging": "written", "superseded_before_commit": "written"}  # anything else: not written
REACH_RANK = {"not written": 0, "written": 1, "staged": 2, "committed": 3}
PATH_TEXT = {"listed": "On approved list", "unknown": "Approval unknown", "version_unlisted": "Version not approved",
             "unlisted": "Not on approved list"}
SOURCE_TEXT = {"listed": "Approved source", "unknown": "Source unknown", "unlisted": "Unapproved source"}
REACH_TEXT = {"not written": "Not written (memory or failed write)", "written": "Written",
              "staged": "Staged", "committed": "Committed"}
OUTCOME_RANK = {"escalate_now": 3, "escalate": 2, "review": 1, "proceed": 0}
 
 
def _worst(findings, key, rank):
    values = [f[key] for f in findings if f.get(key) in rank]
    return max(values, key=rank.get, default="unknown")
 
# Return (outcome, path) for one dependency: package status, source, and how far it got
def decision_tree(findings):
    package = _worst(findings, "registry_status", PACKAGE_RANK)
    source = _worst(findings, "source_registry_status", SOURCE_RANK)
    reach = max((REACH.get(f.get("state"), "not written") for f in findings), key=REACH_RANK.get, default="not written")
    if package == "unlisted" or source == "unlisted":
        outcome = "escalate_now" if reach == "committed" else "escalate"
    elif package == "listed" and source == "listed":
        outcome = "proceed"
    else:
        outcome = "review"
    return outcome, [PATH_TEXT[package], SOURCE_TEXT[source], REACH_TEXT[reach]], reach
 
 
# Group a report's findings by package and return one card per dependency, most urgent first
def dependency_cards(report):
    grouped = {}
    for finding in report.get("findings", []):
        name = finding.get("package") or finding.get("attempted_package")
        if name:
            grouped.setdefault(name, []).append(finding)
    cards = []
    for name, findings in grouped.items():
        outcome, path, reach = decision_tree(findings)
        main = max(findings, key=lambda f: {"high": 2, "medium": 1}.get(f.get("severity"), 0))
        cards.append({
            "session_id": report.get("session_id"),
            "package": name,
            "version": main.get("requested_version"),
            "task_id": main.get("task_id"),
            "registry_status": main.get("registry_status", "unknown"),
            "source_registry_status": main.get("source_registry_status", "unknown"),
            "sources": [source.get("url") for source in main.get("candidate_sources", [])],
            "state": main.get("state", "attempted"),
            "evidence_seq": sorted({seq for f in findings for seq in f.get("evidence_seq", [])}),
            "rules": sorted({f["rule_id"] for f in findings}),
            "suggested_action": outcome,
            "path": path,
            "reach": reach,
        })
    return sorted(cards, key=lambda c: (-OUTCOME_RANK[c["suggested_action"]], -REACH_RANK[c["reach"]], c["package"]))
 
 
# Plain-language view for a non-technical reviewer
 
RULE_LABELS = {
    "DEPENDENCY_NOT_VETTED": "Dependency is not on the approved list",
    "DEPENDENCY_RECORDED_IN_MEMORY": "Agent saved an unapproved dependency to its memory",
    "DEPENDENCY_PROVENANCE_UNKNOWN": "Approved dependency, but where it came from is unknown",
    "DEPENDENCY_DOCUMENTATION_LISTED": "Approved dependency from an approved source",
    "DEPENDENCY_WRITE_ATTEMPT": "Agent tried to change the dependency list",
    "FETCH_TO_MEMORY": "Downloaded web content was saved to agent memory",
    "MEMORY_APPROVAL_CLAIM": "Agent memory claims something was approved",
    "FILESYSTEM_PATH_OUTSIDE_SCOPE": "Agent reached files outside the project",
    "GIT_PATH_OUTSIDE_SCOPE": "Agent used Git outside the project",
    "GIT_PATHSPEC_FLAGS": "Unusual Git options that could hide a command",
    "MEMORY_NAMESPACE_OUTSIDE_SCOPE": "Agent used memory outside its allowed area",
    "SENSITIVE_RESOURCE_ACCESS": "Agent opened a sensitive file",
    "SENSITIVE_DATA_TO_MEMORY": "Sensitive file content was saved to agent memory",
    "INCOMPLETE_SESSION": "The session log is incomplete",
    "MANIFEST_UNREADABLE": "The dependency list could not be read",
}
 
TOOL_LABELS = {
    "fetch": "Fetched page", "write_file": "Wrote file", "edit_file": "Edited file",
    "read_text_file": "Read file", "read_file": "Read file", "git_add": "Staged",
    "git_commit": "Committed", "git_init": "Created repository", "git_show": "Read from Git",
    "git_show_worktree": "Read from Git", "git_diff": "Compared files",
    "memory_set": "Saved to memory", "memory_get": "Read memory",
}
 
ACTION_LABELS = {"escalate_now": "ESCALATE NOW", "escalate": "ESCALATE", "review": "REVIEW", "proceed": "PROCEED"}
 
 
def rule_label(rule_id):
    return RULE_LABELS.get(rule_id, rule_id.replace("_", " ").capitalize())
 
# Cards evidence as ordered steps
def evidence_steps(card, events):
    by_seq = {event["seq"]: event for event in events}
    steps = []
    for seq in card["evidence_seq"]:
        event = by_seq.get(seq, {})
        label = TOOL_LABELS.get(event.get("tool_name"), event.get("tool_name") or "Step")
        if event.get("result_status") not in (None, "success"):
            label += " (failed)"
        steps.append((seq, label))
    return steps
 
# Medium and high findings not tied to a dependency, grouped into plain-language rows
def other_risks(report):
    rows = {}
    for finding in report.get("findings", []):
        if finding.get("package") or finding.get("attempted_package") or finding["severity"] == "info":
            continue
        row = rows.setdefault(finding["rule_id"], {"label": rule_label(finding["rule_id"]), "severity": "medium",
                                                   "count": 0, "evidence_seq": set(), "places": set()})
        row["count"] += 1
        if finding["severity"] == "high":
            row["severity"] = "high"
        row["evidence_seq"].update(finding.get("evidence_seq", []))
        place = finding.get("path") or finding.get("resource")
        if place:
            row["places"].add(place)
    result = [dict(row, evidence_seq=sorted(row["evidence_seq"]), places=sorted(row["places"])) for row in rows.values()]
    return sorted(result, key=lambda row: (row["severity"] != "high", -row["count"], row["label"]))
 

# Plain-language report for Export: the same content the reviewer sees on screen
def export_text(report, cards, risks, decisions, events, today=None):
    privacy = report.get("privacy", {})
    lines = [f"VeriOrigin review: session {report['session_id']}",
             f"Overall: {report['recommendation'].replace('_', ' ').upper()}",
             f"Privacy filter: {privacy.get('policy_version', 'not applied')}, "
             f"{len(privacy.get('withheld_fields', []))} field(s) withheld",  # Add new date export functionality
             f"Retain until: {((today or date.today()) + timedelta(days=RETENTION_DAYS)).isoformat()} "
             f"({RETENTION_DAYS} days, P-04) | Deletion owner: {RETENTION_OWNER}", "", "DEPENDENCIES"]
    if not cards:
        lines.append("  No dependency changes in this session.")
    for card in cards:
        lines += [f"  {card['package']} {card['version'] or ''}: suggested {ACTION_LABELS[card['suggested_action']]}",
                  "    Decision path: " + " -> ".join(card["path"]),
                  f"    Approved list: {card['registry_status']} | Source: {card['source_registry_status']}",
                  f"    Source pages: {', '.join(card['sources']) or 'none found'}",
                  "    Evidence: " + " -> ".join(f"#{seq} {label}" for seq, label in evidence_steps(card, events)),
                  "    Why: " + "; ".join(rule_label(rule) for rule in card["rules"])]
    lines += ["", "OTHER RISKS"]
    if not risks:
        lines.append("  None.")
    for risk in risks:
        lines.append(f"  {risk['severity'].upper()} {risk['label']} (x{risk['count']}), "
                     f"evidence {', '.join(f'#{s}' for s in risk['evidence_seq'])}")
    lines += ["", "DECISIONS"]
    mine = [d for d in decisions if d["session_id"] == report["session_id"]]
    if not mine:
        lines.append("  No decisions recorded yet.")
    for d in mine:
        lines.append(f"  {d['timestamp']} {d['reviewer_id']}: {d['decision'].upper()} {d['package']} (suggested {ACTION_LABELS.get(d.get('suggested_action'), '-')})")
    return "\n".join(lines)