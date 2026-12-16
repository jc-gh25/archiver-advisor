# State board — TEMPLATE

**Updated:** YYYY-MM-DD (entry N). **Cache, not record.** Where this board and
the dated log disagree, **the log wins**; correct the board. Rewritten in place,
never appended. **Soft cap ~16 KB (~4K tokens)** — over it, distill rather than
grow. The structural fix is to roll settled history into a monthly digest and
keep only live rows here; trimming argument or just raising the cap are last
resorts, not the answer. What changed last session belongs in the newest entry,
not here.

## Boot sequence (budget ~15K tokens — do not read the log whole)

1. Read this board.
2. Read `WATCH.json` — `due` is the dated calendar; `pending` needs a date;
   `triggers` fire on a condition.
3. Read the newest dated entry file(s) only. Any large frozen theory document is
   read by section, never whole.
4. Before any *never / already / missed / first-time* claim, search the whole
   corpus including archives. Absence claims are the easiest to fabricate.
5. End of session: new dated entry → rewrite this board → update the queue →
   mirror the changed files and verify each byte-for-byte.

## Files

| role | path |
| --- | --- |
| record — newest dated entry | `<stem>YYYY-MM-DD<letter>.md` |
| record — frozen theory sections | (name the large file here, with its sections) |
| state board (this cache) | `STATE.md` |
| watch queue | `WATCH.json` (`due` / `pending` / `resolved` / `triggers`) |
| source index | `SOURCES.md` |
| packet generator | `scripts/packet.py` (read-only) |
| operator note | `OPERATORS.md` |

## What to read next

This board is the hub. Given it alone, pull these files to reconstruct context:

1. The watch queue — the dated calendar: what is live, what is coming.
2. The newest dated entry — the most recent findings; never the whole log.
3. The monthly digest — settled history the board rolled out (arc + entry↔file table).
4. The source index — provenance for any claim.
5. Any large frozen theory document — by section only, when the thesis is in question.
6. The ops note — how to write to the ledger without breaking it.

Rule: the board is cache, the dated log is record. On disagreement the log wins.

## Thesis

(Three to five lines. State the claim plainly enough that a cold reader can test
it against the entries. Name the control case and the object of study if there
is one. Mark anything held rather than concluded.)

## Live rows (one line each — detail lives in the dated entry)

- **Row name (entry N):** what is live, what would move it, next dated event.

## Open items

- (Unfunded work, missing primaries, known gaps in the record.)

## Method rules

(Keep the rules that are specific to this project. The generic eight live in
README.md; do not restate them here.)

## Register note

(Separate the author's own held theories from the analysis. Do not let the
board's vocabulary overwrite the author's own words.)
