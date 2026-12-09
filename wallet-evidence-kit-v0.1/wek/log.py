"""The evidence log: one line per step, so every result can be traced.

Each entry records what was done, the evidence, its source and time, and
whether a person still has to confirm it.
"""

import json
from datetime import datetime, timezone


def now():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


class EvidenceLog:
    def __init__(self, path):
        self.path = path

    def add(self, step, wallet, result, source, performed_by, needs_review=True, details=None):
        entry = {
            "time": now(),
            "step": step,
            "wallet": wallet,
            "result": result,
            "source": source,
            "performed_by": performed_by,
            "needs_review": needs_review,
            "reviewed_by": None,
            "details": details or {},
        }
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        return entry

    def read(self):
        try:
            with open(self.path, encoding="utf-8") as f:
                return [json.loads(line) for line in f if line.strip()]
        except FileNotFoundError:
            return []


def workpaper_markdown(entries, title="Wallet control workpaper"):
    lines = [
        f"# {title}",
        "",
        "| Time (UTC) | Step | Wallet | Result | Source | Done by | Reviewer |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for e in entries:
        reviewer = e["reviewed_by"] or ("**to sign**" if e["needs_review"] else "not needed")
        lines.append(
            f"| {e['time']} | {e['step']} | `{e['wallet']}` | {e['result']} | {e['source']} | {e['performed_by']} | {reviewer} |"
        )
    return "\n".join(lines) + "\n"
