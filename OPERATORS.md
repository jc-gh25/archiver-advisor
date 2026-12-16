# OPERATORS.md — one-page ops for any model writing to the ledger

Written for a cold reader: a model with no prior context, touching this ledger
for the first time. If this page and the state board disagree, the **dated log
wins** and this page gets fixed.

## What this is

An external memory system for long-running research conversations: an
append-only dated log (the **record**), a state board plus watch queue (the
**working layer**), source archives (the **raw layer**), and derived indexes
(regenerable, never authoritative). It is not a paper. The goal is cold-start
fidelity — a fresh model given a slice reconstructs the picture accurately and
cheaply, without inventing anything.

## Read order (cheapest first)

1. The state board (`STATE.md`) — an index, not the record.
2. The watch queue (`WATCH.json`) — `due` (dated) / `pending` (undated) /
   `resolved` / `triggers`. **Quote counts from the headers, never by counting
   bullets.**
3. The newest dated entry file(s) only. Large frozen theory files are read by
   section, never whole.
4. Prefer the generated packet over manual assembly:
   `scripts/packet.py --corpus DIR --out FILE` (token-budgeted; `--exclude`
   for retests). Never hand-assemble a packet; never strip its reading-rules
   header.

## Running a transfer test

Rule 8 is testable; do it rather than assuming it.

1. `scripts/packet.py --corpus DIR --out packet.md` — the whole ledger, nothing
   hand-assembled.
2. Fresh thread, model that has never seen the project, packet attached, no
   briefing.
3. Ask for: the thesis, the evidence rules, the three most active items, what is
   unresolved, what is due next week.
4. Score against a key **written before the run**.
5. Fix what it exposes. To re-run fairly, exclude the entry that reports the
   result: `--exclude <that-file>`.

Expect three kinds of finding, all actionable: defects in the packet, errors in
your key, and miscounted lists (quote header counts, never count bullets).

## When the packet prints a warning

Warnings are not noise; each names a defect in the ledger. `state board not
found` / `source index not found` mean a filename drifted. `N source file(s) not
named in the index` means the index is behind the archive. `skipped oversized
record file` means an entry exceeded `--max-entry-bytes` and was left out — if
that entry is current, raise the limit rather than shipping a packet that omits
it. `watch file unreadable` means the queue no longer parses; fix it before
writing anything else.

## Write rules

- **One writer per artifact.** Two threads writing equals two boards and a
  suffix collision. If another session owns the files, stay read-only.
- New entry: run `scripts/new-entry.py --corpus DIR` (computes the next letter
  suffix, refuses collisions, computes the entry number as the max over the
  board and every H1 on disk). Never invent filenames; never edit, rename, or
  reorder frozen files.
- Corrections are **new dated entries**, never silent edits. Absence claims
  ("never / already / missed") require a grep of the whole corpus first.
- Copy any incoming paste into a `source-*` file the same turn it arrives.
- If a paste, extraction, or URL yields only a fragment (paywall, gating, a
  truncated body), stop and say so — never file the partial as if complete.
- Grade claims A (primary-verified) / B (relayed) / C (inference); advisor-model
  output is B until checked. Counts and numbers come from headers and primaries,
  not memory.
- After writing, mirror the changed files and verify each byte-for-byte. A copy
  command exiting 0 is not proof.

## Failure modes actually hit (don't rediscover them)

1. **Read-before-write truncation:** `open(p,'w').write(open(p).read()+add)`
   truncates before reading. Read into a variable first, write once.
2. **Substring collisions:** guard checks on filename fragments matched older
   names and silently no-oped. Compare full filenames.
3. **Bullet counting:** cold readers miscount queue items from "…N more" lists.
   The generator prints "showing N of M"; quote it, don't recount.
4. **Entry numbers unreliable in old files:** only recent entries carry
   `(entry N)` in the H1. Never infer sequence from filenames.
5. **Board is byte-capped.** When it fills, roll settled history into a monthly
   digest and keep only live rows here — don't trim argument, and don't just
   raise the cap. Cut duplication and process narration, never argument.

## Where the details live

- `README.md` — layout and the method.
- `templates/` — the watch-queue schema and an entry scaffold.
- A source index (`SOURCES.md`) — one row per archive, with key links.