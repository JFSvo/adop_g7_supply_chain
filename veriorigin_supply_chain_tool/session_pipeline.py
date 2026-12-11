from dataclasses import dataclass
from pathlib import Path

from decision_log import file_label
from privacy_filter import filter_event, filter_report
from provenance_analysis import (analyze_events, load_baseline_manifest, load_events,
                                 load_registry, with_companions)
from review_model import dependency_cards, other_risks
from review_model import export_text as build_export


@dataclass
class SessionResult:
    session_id: str
    paths: list          # the session file plus its companion
    events: list         # allowlisted, identity-masked trace events
    report: dict         # allowlisted, identity-masked report
    cards: list          # one per dependency
    risks: list          # one per rule, for non-dependency risks

    @property
    def red(self):
        """Escalate-level dependencies plus high risks."""
        return (sum(card["suggested_action"] in ("escalate_now", "escalate") for card in self.cards)
                + sum(risk["severity"] == "high" for risk in self.risks))

    @property
    def yellow(self):
        """Review-level dependencies plus medium risks."""
        return (sum(card["suggested_action"] == "review" for card in self.cards)
                + sum(risk["severity"] == "medium" for risk in self.risks))
        
    def export_text(self, decisions):
        return build_export(self.report, self.cards, self.risks, decisions, self.events)


def analyze_session(path, registry=None, baseline=None):
    """Load, analyse and filter one session. Raises OSError or ValueError on bad input."""
    paths = with_companions([path])
    events = load_events(paths)
    reports = analyze_events(
        events,
        load_registry() if registry is None else registry,
        load_baseline_manifest() if baseline is None else baseline,
    )
    if not reports:
        raise ValueError("the log contains no events")
    report = filter_report(reports[0])   # one session per file pair
    return SessionResult(
        session_id=report["session_id"],
        paths=paths,
        events=[filter_event(event) for event in events],
        report=report,
        cards=dependency_cards(report),
        risks=other_risks(report),
    )


def find_sessions(root):
    """One representative file per session. A clean/poisoned pair is only listed once."""
    seen, representatives = set(), []
    for path in sorted(Path(root).rglob("*.jsonl")):
        key = frozenset(p.resolve() for p in with_companions([path]))
        if key not in seen:
            seen.add(key)
            representatives.append(path)
    return representatives


def scan_corpus(root):
    """Analyse every session under root. Returns (results, failed_labels)."""
    registry, baseline = load_registry(), load_baseline_manifest()
    results, failed = [], []
    for path in find_sessions(root):
        try:
            results.append(analyze_session(path, registry, baseline))
        except (OSError, ValueError) as exc:
            # Full detail goes to the console only. The UI shows the file label.
            print(f"{file_label(path)}: {exc}")
            failed.append(file_label(path))
    return results, failed