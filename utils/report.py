# SPDX-License-Identifier: GPL-3.0-or-later
"""Deterministic local exports from plain Python values. No Blender or network I/O."""

import csv
from html import escape
from io import StringIO
import json
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile


_PRIVATE = re.compile(
    r"(?i)(?:[a-z]:[\\/]|\\\\|/(?:home|users|root|private|tmp|var|mnt|media)/).*"
    r"|(?:github_pat_|gh[pousr]_)\w{12,}|[\w.+-]+@[\w.-]+\.[a-z]{2,}"
)


def _clean(value):
    if isinstance(value, str):
        return _PRIVATE.sub("[redacted]", value)
    if isinstance(value, dict):
        return {_clean(k): _clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_clean(item) for item in value]
    return value


def _json(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True)


def _cell(value):
    if not isinstance(value, str):
        return "" if value is None else _json(value)
    if value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t", "\r", "\n")):
        return "'" + value
    return value


def _csv(report):
    stream = StringIO(newline="")
    writer = csv.writer(stream)
    fields = ("frame", "severity", "code", "objects", "message", "distance", "distance_mm", "details")
    metadata = [key for key in report if key != "results"]
    writer.writerow(("record", *fields, *metadata))
    writer.writerow(("summary", *[""] * len(fields), *[_cell(report[k]) for k in metadata]))
    for row in report["results"]:
        writer.writerow(("finding", *[_cell(row.get(k)) for k in fields], *[""] * len(metadata)))
    return stream.getvalue()


def _table(data):
    return "".join("<tr><th>" + escape(key) + "</th><td>" +
                   escape(_json(value)) + "</td></tr>" for key, value in data.items())


def _html(report):
    stats = report["statistics"]
    rows = []
    for row in report["results"]:
        details = ""
        if row.get("details"):
            details = ("<details><summary>Details</summary><table>" +
                       _table(row["details"]) + "</table></details>")
        rows.append(
            "<tr><td>{}</td><td class='{}'>{}</td><td>{}</td><td>{}{}</td></tr>".format(
                row["frame"], escape(row["severity"]), escape(row["code"]),
                escape(" · ".join(row["objects"])), escape(row["message"]), details
            )
        )
    return """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>TGK Mechanical Tools | Inspection</title>
<style>
body{font:16px/1.5 system-ui;color:#23303e;margin:4% auto;max-width:76rem;padding:1rem}
header{color:white;background:#0a213b;border-left:8px solid #ff7824;padding:1rem 2rem}
h1{margin:.2em 0}table{width:100%;border-collapse:collapse;margin-bottom:1.5em}
td,th{text-align:left;vertical-align:top;padding:.55em;border-bottom:1px solid #cdd6df;
overflow-wrap:anywhere}th{background:#eff3f6}summary{cursor:pointer}
.ERROR{color:#b62521}.WARNING{color:#984300}.INFO{color:#0c5273}
</style><header>TGK STUDIOS &nbsp; / &nbsp; MECHANICAL TOOLS """ + escape(report["extension"]) + f"""
<h1>{escape(report["mode"].title())}</h1>
{escape(report["timestamp_utc"])} · Blender {escape(report["blender"])} · {report["elapsed_seconds"]} s
</header><h2>{stats["objects"]} objects · {stats["errors"]} errors · {stats["warnings"]} warnings</h2>
<p>Surface distances are estimates. Review intended contacts and unsampled motion.</p>
<table><thead><tr><th>Frame</th><th>Finding</th><th>Components</th><th>Observation</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table>
<h2>Statistics</h2><table>{_table(stats)}</table>
<h2>Settings</h2><p>Lengths in Blender units, rotation in radians. Gaps displayed in mm.</p>
<table>{_table(report["settings"])}</table></html>"""


def serialize(report, fmt):
    clean = _clean(report)
    if fmt == "JSON":
        return json.dumps(clean, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    if fmt == "CSV":
        return _csv(clean)
    if fmt == "HTML":
        return _html(clean)
    raise ValueError("Unsupported report format")


def save(report, destination, fmt):
    path = Path(destination)
    if path.suffix.lower() != "." + fmt.lower():
        raise ValueError("Choose the matching report file extension")
    data = serialize(report, fmt)
    with NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temporary = Path(handle.name)
    try:
        temporary.write_text(data, encoding="utf-8", newline="")
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
