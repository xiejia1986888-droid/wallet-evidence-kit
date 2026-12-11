"""Which audit assertions each step supports, and which it does not.

Auditors ask: what does this piece of evidence actually prove? This table
answers that for every step of the kit. "No" is not a weakness to hide. It
tells the reviewer what other evidence is still needed.
"""

COLUMNS = ["Existence", "Rights and control", "Completeness", "Accuracy and cut-off", "Valuation"]

# step: (Existence, Rights and control, Completeness, Accuracy and cut-off, Valuation)
MATRIX = [
    ("2 Signature", "No", "Partly: someone holds the key now", "No", "No", "No"),
    ("2+ Surprise tests", "No", "Partly: control on our timing, not just once", "No", "No", "No"),
    ("3 Balance at cut-off", "Yes: at this address, at this block", "No", "No",
     "Yes: amount at the cut-off block", "No"),
    ("3+ Two sources", "Makes step 3 reliable", "No", "No", "Makes step 3 reliable", "No"),
    ("4a Closing balances", "No", "No", "Partly: listed wallets only", "Yes: books agree with chain", "No"),
    ("4b Year, transfer by transfer", "No", "Partly: history fits the entity's books",
     "Partly: every transfer of listed wallets is booked", "Yes", "No"),
    ("4b- Client's own list", "No", "No",
     "Tests the client's list: what it left out (or made up) compared with the chain", "Tests the client's list",
     "No"),
    ("4b+ Rollforward", "No", "No",
     "Makes step 4b reliable: no transfer of a listed wallet is missing from the list", "Makes step 4b reliable",
     "No"),
    ("4c Custodian statement", "Partly: the address holds what the statement says, if the address is "
     "the entity's alone", "No", "Tests the statement: lines it left out or made up, compared with the chain",
     "Tests the statement: amounts, pending items and fees at the cut-off", "No"),
    ("Link: funding trace", "No", "Partly: money came from the entity's own accounts", "No", "No", "No"),
    ("Link: dated documents", "No", "Partly: entity named this address before period end", "No", "No", "No"),
]

STILL_NEEDED = [
    ("Rights and control", "Legal ownership and off-chain deals (loans, staking, pledges): contracts, "
                           "confirmations, minutes, enquiry."),
    ("Completeness", "Wallets the entity did not tell you about: enquiry, analysis of all on-chain counterparties, "
                     "exchange and bank records."),
    ("Valuation", "Price source and fair value at the period end (outside this kit)."),
]


def matrix_markdown():
    lines = ["| Step | " + " | ".join(COLUMNS) + " |", "| --- |" + " --- |" * len(COLUMNS)]
    for row in MATRIX:
        lines.append("| " + " | ".join(row) + " |")
    lines += ["", "Still needed from other evidence:", ""]
    lines += [f"- **{a}.** {text}" for a, text in STILL_NEEDED]
    return "\n".join(lines) + "\n"
