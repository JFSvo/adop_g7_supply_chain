# VeriOrigin decision log: the record of each Approve/Escalate decision.

import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
import secrets


# Next to the .exe when packaged (the bundle folder is temporary), else in the project root
_BASE = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent
DEFAULT_LOG = _BASE / "decisions" / "decision_log.jsonl"

PROJECT = Path(__file__).resolve().parent.parent
APPROVER_FILE = PROJECT / "decisions" / "approver_id.txt"

# A pseudonymous ID: random, created once, then reused. Never derived from a name.
def approver_id(path=None):
    path = Path(path or APPROVER_FILE)
    if path.is_file():
        return path.read_text(encoding="utf-8").strip()
    new = "apr-" + secrets.token_hex(4)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(new + "\n", encoding="utf-8")
    return new

DECISIONS = ("approve", "escalate")
REVIEWER_ID = re.compile(r"^[a-z0-9][a-z0-9-]{1,31}$")  # a role ID such as seclead-01, not a person's name


# Session folder plus file name, e.g. live-session-x/poisoned.jsonl, never the full local path
def file_label(path):
    path = Path(path)
    return f"{path.parent.name}/{path.name}"


# SHA-384: the hash NSA's CNSA 2.0 suite requires for national security systems (FIPS 180-4)
def hash_files(paths, algorithm="sha384"):
    return {file_label(path): hashlib.new(algorithm, Path(path).read_bytes()).hexdigest() for path in paths}


def record_decision(card, decision, reviewer_id, analyzed_paths, policy_version, log_path=None):
    if decision not in DECISIONS:
        raise ValueError(f"decision must be one of {DECISIONS}")
    if not REVIEWER_ID.match(reviewer_id or ""):
        raise ValueError("reviewer_id must be a role ID such as seclead-01, not a name")
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "reviewer_id": reviewer_id,
        "decision": decision,
        "session_id": card["session_id"],
        "package": card["package"],
        "version": card["version"],
        "score": card["score"],
        "suggested_action": card["suggested_action"],
        "evidence_seq": card["evidence_seq"],
        "allowlist_version": policy_version,
        "log_sha384": hash_files(analyzed_paths),
    }
    log_path = Path(log_path or DEFAULT_LOG)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry) + "\n")
    return entry


def read_decisions(log_path=None):
    log_path = Path(log_path or DEFAULT_LOG)
    if not log_path.is_file():
        return []
    return [json.loads(line) for line in log_path.read_text(encoding="utf-8").splitlines() if line.strip()]


# True if the log files still match the hashes recorded with the decision
def logs_unchanged(entry, analyzed_paths):
    if "log_sha384" in entry:
        return hash_files(analyzed_paths) == entry["log_sha384"]
    return hash_files(analyzed_paths, "sha256") == entry["log_sha256"]  # decisions recorded before the switch
