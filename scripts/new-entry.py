#!/usr/bin/env python3
"""new-entry.py — create the next dated entry skeleton in a research ledger.

Computes the next letter suffix for today's date, refuses if the target file
exists, computes the next entry number as the MAX over every "entry N" on the
state board and every entry H1 on disk (first-match parsing is unsafe: a stale
board header will mint a duplicate), and writes a provenance/findings skeleton.

Stdlib only. De-environmented: no hardcoded paths. Point --corpus at your ledger.

Usage:
  new-entry.py --corpus ~/my-ledger
  new-entry.py --corpus ~/my-ledger --stem research-note --dry-run
"""
import argparse, glob, os, re, sys
from datetime import date

LETTERS = "abcdefghijklmnopqrstuvwxyz"


def next_entry_number(corpus, stem, board_name="STATE.md"):
    """Max of every 'entry N' on the board and every entry H1 on disk, + 1."""
    best = 0
    board = os.path.join(corpus, board_name)
    if os.path.isfile(board):
        with open(board, encoding="utf-8", errors="replace") as f:
            for m in re.finditer(r"entry (\d+)", f.read()):
                best = max(best, int(m.group(1)))
    for p in glob.glob(os.path.join(corpus, stem + "*.md")):
        with open(p, encoding="utf-8", errors="replace") as f:
            head = f.read(400)
        m = re.search(r"entry (\d+)", head)
        if m:
            best = max(best, int(m.group(1)))
    return best + 1


def next_path(corpus, stem, today):
    # Skip the bare name once any suffixed file exists for the date, so a day
    # never ends up with mixed naming styles (e.g. 13 + 13a).
    any_suffixed = bool(glob.glob(os.path.join(corpus, f"{stem}{today}[a-z].md")))
    candidates = ([] if any_suffixed else [""]) + list(LETTERS)
    for suffix in candidates:
        p = os.path.join(corpus, f"{stem}{today}{suffix}.md")
        if not os.path.exists(p):
            return p, suffix
    sys.exit(f"ERROR: exhausted letter suffixes for {today}; append a section "
             f"to the last file instead of creating a new one.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", required=True, help="ledger directory")
    ap.add_argument("--stem", default="note", help="filename prefix (default: note)")
    ap.add_argument("--board", default="STATE.md", help="state board filename (default: STATE.md)")
    ap.add_argument("--date", default=None,
                    help="override today's date (YYYY-MM-DD); for backfill and tests")
    ap.add_argument("--dry-run", action="store_true", help="print the plan, write nothing")
    a = ap.parse_args()

    corpus = os.path.expanduser(a.corpus)
    if not os.path.isdir(corpus):
        sys.exit(f"ERROR: no such corpus directory: {corpus}")

    if a.date:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", a.date):
            sys.exit(f"ERROR: --date must be YYYY-MM-DD, got {a.date!r}")
        today = a.date
    else:
        today = date.today().isoformat()
    path, suffix = next_path(corpus, a.stem, today)
    n = next_entry_number(corpus, a.stem, a.board)
    skeleton = f"""# {a.stem} — {today}{suffix} (entry {n})

Provenance: (who surfaced it, station, exposure, why chosen)

## 1. Findings (findings-on-top, ~5 lines with pointers)

-

## 2.

## 3.

## 4. Watch

## 5.
"""
    if a.dry_run:
        print(f"would create: {path}")
        print(f"entry number: {n}")
        return
    with open(path, "x") as f:
        f.write(skeleton)
    print(f"created: {path}")
    print(f"entry number: {n} (verify against the newest H1)")
    print("\nnext steps:")
    print("  1. Fill the skeleton: provenance line first, findings-on-top.")
    print("  2. Copy any incoming paste into source-* the same turn.")
    print("  3. Update the state board (pay additions with cuts).")
    print("  4. Add watch-queue rows for anything dated or conditional.")


if __name__ == "__main__":
    main()