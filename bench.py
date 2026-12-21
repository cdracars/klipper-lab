"""Deterministic, offline fixture simulator. No Klipper script execution."""
import argparse
import json
from pathlib import Path


def evidence_summary(path: Path) -> dict:
    """Read a Printer Evidence report as inert data, never as simulator input."""
    with path.open(encoding='utf-8') as f:
        data = json.load(f)
    if not isinstance(data, dict) or data.get('format_version') != 1 or not isinstance(data.get('findings'), dict):
        raise ValueError('Expected a Printer Evidence format_version 1 report with findings')
    findings = data['findings']
    logs = findings.get('log_errors', [])
    aliases = findings.get('pin_alias_errors', [])
    if not isinstance(logs, list) or not isinstance(aliases, list):
        raise ValueError('Invalid findings in Printer Evidence report')
    return {'log_error_count': len(logs), 'pin_alias_error_count': len(aliases),
            'log_error_types': sorted({item['type'] for item in logs if isinstance(item, dict) and isinstance(item.get('type'), str)}),
            'simulation_uses_evidence': False}


def run(*, jam: bool) -> dict:
    state = {"parked": False, "lane": None, "filament_detected": False, "paused": False}
    events = []

    def event(kind: str, **details) -> None:
        events.append({"step": len(events), "type": kind, "state": state.copy(), **details})

    report = {"schema_version": 1, "profile": "fictional-magpie-afc",
              "scenario": "filament-change", "jam": jam, "events": events}
    event("run.started")
    state["parked"] = True
    event("toolhead.parked")
    state["lane"] = "B"
    event("lane.selected")
    for attempt in (1, 2):
        event("load.attempt", attempt=attempt)
        if not jam:
            state["filament_detected"] = True
            event("sensor.detected", attempt=attempt)
            event("load.complete")
            return {**report, "outcome": "complete"}
        event("sensor.timeout", attempt=attempt)
        if attempt == 1:
            event("load.retry", next_attempt=2)
    state["paused"] = True
    event("printer.paused", reason="sensor_not_triggered")
    return {**report, "outcome": "paused", "reason": "sensor_not_triggered"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jam", action="store_true", help="Inject persistent sensor miss")
    parser.add_argument("--json", action="store_true", help="Emit versioned JSON report")
    parser.add_argument('--evidence', type=Path, help='Read a Printer Evidence JSON report for a separate summary')
    args = parser.parse_args()
    report = run(jam=args.jam)
    if args.evidence:
        try:
            report['evidence_summary'] = evidence_summary(args.evidence)
        except (OSError, ValueError, UnicodeError) as exc:
            parser.exit(1, f'Cannot read printer evidence: {exc}\n')
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"{report['profile']} / {report['scenario']} (simulation only)")
        for event in report["events"]:
            details = {key: value for key, value in event.items()
                       if key not in {"step", "type", "state"}}
            print(f"{event['step']:02d} {event['type']}"
                  + (f"  {json.dumps(details)}" if details else ""))
        print(f"Outcome: {report['outcome']}")
        if 'evidence_summary' in report:
            print('Evidence summary (does not affect fictional simulation): ' + json.dumps(report['evidence_summary']))
    return 0 if report["outcome"] == "complete" else 2


if __name__ == "__main__":
    raise SystemExit(main())
