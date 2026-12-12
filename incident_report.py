"""Create a portable ZIP report from a completed triage run."""

import io
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


def report_bytes(alert: str, diagnosis: dict, *, scenario: str | None = None) -> bytes:
    """Package the alert and diagnosis without raw tool logs or credentials."""
    fields = ("root_cause_service", "fault_type", "evidence")
    if any(not isinstance(diagnosis.get(key), str) or not diagnosis[key].strip() for key in fields):
        raise ValueError("diagnosis must provide a service, fault type, and evidence")

    report = {
        "schema_version": 1,
        "scenario": scenario,
        "alert": alert,
        "diagnosis": {key: diagnosis[key] for key in fields},
    }
    buffer = io.BytesIO()
    with ZipFile(buffer, "w", compression=ZIP_DEFLATED) as archive:
        archive.writestr("incident-report.json", json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    return buffer.getvalue()


def write_report(path: Path, alert: str, diagnosis: dict, *, scenario: str | None = None) -> None:
    """Save the report without overwriting an existing file."""
    package = report_bytes(alert, diagnosis, scenario=scenario)
    with path.open("xb") as output:
        output.write(package)
