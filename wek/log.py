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


def _table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + " --- |" * len(headers)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return out


def _short(a):
    return f"`{a[:10]}...`" if a and a.startswith("0x") and len(a) > 14 else (a or "")


def workpaper_markdown(entries, title="Wallet control workpaper", balances=None, cross_check=None,
                       balance_recon=None, tx_matches=None, client_list=None, rollforward=None, funding=None, documents=None,
                       assertions=False):
    """Build one workpaper. Every section is optional except the evidence log."""
    lines = [f"# {title}", "", "## Evidence log", ""]
    rows = []
    for e in entries:
        reviewer = e["reviewed_by"] or ("**to sign**" if e["needs_review"] else "not needed")
        rows.append([e["time"], e["step"], f"`{e['wallet']}`", e["result"], e["source"], e["performed_by"],
                     reviewer])
    lines += _table(["Time (UTC)", "Step", "Wallet", "Result", "Source", "Done by", "Reviewer"], rows)

    if balances:
        b0 = balances[0]
        lines += ["", "## Step 3: balances at period end", "",
                  f"Cut-off: {b0['cutoff_local']}. Block {b0['block_number']} at {b0['block_time_utc']} "
                  f"(hash `{b0['block_hash'][:18]}...`). Source: {b0['source']}.", ""]
        lines += _table(["Wallet", "Asset", "Balance", "Raw units", "Decimals"],
                        [[f"`{b['wallet']}`", b["asset"], b["balance"], b["raw_units"], b["decimals"]]
                         for b in balances])

    if cross_check:
        c = cross_check
        lines += ["", "## Step 3+: two independent sources", "",
                  f"**{'Pass' if c['passed'] else 'Fail'}.** {c['note']}", ""]
        lines += _table(["Check", "Source A", "Source B", "Same?"], [
            ["Source", c["source_a"], c["source_b"], ""],
            ["Cut-off block", c["block_a"], c["block_b"], "Yes" if c["same_block"] else "**No**"],
            ["Block hash", f"`{c['hash_a'][:18]}...`", f"`{c['hash_b'][:18]}...`",
             "Yes" if c["same_hash"] else "**No**"],
            ["Balances", "", "", "Yes" if c["same_balances"] else f"**No** ({len(c['differences'])})"],
        ])

    if balance_recon:
        lines += ["", "## Step 4a: closing balances, chain vs books", ""]
        lines += _table(["Wallet", "Asset", "On chain", "Ledger", "Difference", "Status"],
                        [[_short(r["wallet"]), r["asset"], r["on_chain"], r["ledger"], r["difference"],
                          r["status"] if r["status"].startswith("Agreed") else f"**{r['status']}**"]
                         for r in balance_recon])

    if tx_matches:
        counts = {}
        for m in tx_matches:
            counts[m["status"]] = counts.get(m["status"], 0) + 1
        lines += ["", "## Step 4b: the year, transfer by transfer", "",
                  "; ".join(f"{k}: {v}" for k, v in counts.items()) + ".", ""]
        lines += _table(["Status", "Wallet", "Asset", "In/out", "On chain", "Ledger", "Chain time (UTC)",
                         "Ledger date", "Tx hash", "Ledger ref", "Counterparty"],
                        [[m["status"] if m["status"].startswith("Matched") else f"**{m['status']}**",
                          _short(m["wallet"]), m["asset"], m["direction"], m["on_chain_amount"],
                          m["ledger_amount"], m["on_chain_time"], m["ledger_date"], _short(m["tx_hash"]),
                          m["reference"], _short(m["counterparty"])] for m in tx_matches])

    if client_list:
        fc, rows = client_list["file_check"], client_list["matches"]
        counts = {}
        for m in rows:
            counts[m["status"]] = counts.get(m["status"], 0) + 1
        lines += ["", "## Step 4b-: the client's own transfer list, tested against the chain", "",
                  f"Client file: {fc['lines']} lines, {fc['first_time']} to {fc['last_time']}. "
                  + "; ".join(f"{k}: {v}" for k, v in counts.items()) + ".", ""]
        lines += [f"- {n} **to sign**" for n in fc["notes"]]
        if fc["notes"]:
            lines.append("")
        lines += _table(["Status", "Wallet", "Asset", "In/out", "Chain", "Client", "Chain lines", "Client lines",
                         "Tx hash", "Note"],
                        [[m["status"] if m["status"] == "Matched" else f"**{m['status']}**", _short(m["wallet"]),
                          m["asset"], m["direction"], m["chain_amount"], m["client_amount"], m["chain_lines"],
                          m["client_lines"], _short(m["tx_hash"]), m["note"]] for m in rows])

    if rollforward:
        r0 = rollforward[0]
        lines += ["", "## Step 4b+: rollforward, is the transfer list complete?", "",
                  f"Opening balance at block {r0['opening_block']}, closing balance at block "
                  f"{r0['closing_block']}, both read from the chain. Opening + in - out - fees should equal "
                  "closing. If it does not, something moved that the transfer list does not show.", ""]
        lines += _table(["Wallet", "Asset", "Opening", "In", "Out", "Fees", "Expected", "Chain", "Difference",
                         "Status"],
                        [[_short(r["wallet"]), r["asset"], r["opening"], r["money_in"], r["money_out"], r["fees"],
                          r["expected_closing"], r["closing"], r["difference"],
                          r["status"] if r["status"] == "Rolls forward" else f"**{r['status']}**"]
                         for r in rollforward])
        notes = [r for r in rollforward if r["status"] != "Rolls forward"]
        if notes:
            lines.append("")
            lines += [f"- {_short(r['wallet'])} {r['asset']}: {r['note']} **to sign**" for r in notes]

    if funding or documents:
        lines += ["", "## Linking the wallet to the entity", ""]
    for f in funding or []:
        known = ", ".join(f"{v} {k}" for k, v in f["from_known"].items()) or "none"
        unknown = ", ".join(f"{v} {k}" for k, v in f["from_unknown"].items()) or "none"
        lines += [f"**Funding trace {_short(f['wallet'])}.** {f['inflows']} inflow(s). From known entity "
                  f"accounts: {known}. From unknown addresses: {unknown}. {f['note']} **to sign**", ""]
        if f["flags"]:
            lines += _table(["Time (UTC)", "Asset", "Amount", "From", "Why flagged"],
                            [[x["time"], x["asset"], x["amount"], _short(x["from"]), x["why"]] for x in f["flags"]])
            lines.append("")
    if documents:
        lines += _table(["Wallet", "Document", "Dated", "Names address", "Obtained from", "Status", "Reviewer"],
                        [[_short(d["wallet"]), d["document"], d["document_date"],
                          "Yes" if d["names_this_address"] else "No", d["obtained_from"], d["status"],
                          "**to sign**"] for d in documents])

    if assertions:
        from .assertions import matrix_markdown
        lines += ["", "## What this workpaper supports", "", matrix_markdown().rstrip()]

    return "\n".join(lines) + "\n"
