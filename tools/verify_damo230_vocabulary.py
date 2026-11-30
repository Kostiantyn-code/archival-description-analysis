"""Check every lexical attestation against the identified archival workbook."""

import argparse
from collections import defaultdict
import hashlib
from pathlib import Path
import sys

from openpyxl import load_workbook

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from inventory_vocabulary import inventory_profile
from text_matching import tokenize


def verify(path):
    profile = inventory_profile()
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != profile["workbook_sha256"]:
        raise ValueError(f"Workbook SHA-256 mismatch: {digest}")

    by_sheet = defaultdict(lambda: defaultdict(list))
    for group in profile["groups"].values():
        for term, locator in group["attestations"].items():
            inventory, row = locator.split(":")
            by_sheet[f"Опис {inventory}"][int(row)].append(term)

    verified = 0
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        for sheet, rows in by_sheet.items():
            cells = workbook[sheet].iter_rows(min_col=2, max_col=2, values_only=True)
            for row, (title,) in enumerate(cells, 1):
                terms = rows.pop(row, ())
                if terms:
                    words = tokenize(str(title or ""))
                    for term in terms:
                        needle = tokenize(term)
                        if not any(words[i:i + len(needle)] == needle for i in range(len(words))):
                            raise ValueError(f"{sheet}!B{row}: {term!r} missing")
                        verified += 1
            if rows:
                raise ValueError(f"{sheet}: missing rows {sorted(rows)}")
    finally:
        workbook.close()
    return verified


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path)
    args = parser.parse_args()
    print(f"{inventory_profile()['version']}: {verify(args.workbook)} verified attestations")
