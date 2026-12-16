# LLM Research Ledger

A method for keeping a long-running research project honest when it's run with
language models: an append-only record, a cache you're allowed to rewrite, a
graded evidence ladder, and a packet that lets a fresh model reconstruct the
whole thing without inventing anything.

This repo publishes the **shape** of the method, not its contents. The scripts
and templates are parameterized and empty; the live ledger they point at holds
real material and stays private. Python 3.9+, standard library only, no services,
no network calls.

## The problem

Long-running research with language models tends to fail three ways:

1. **Context doesn't survive thread breaks.** A model learns your standards
   over a session, then a new thread opens and everything must be rebuilt from
   notes.
2. **Models confabulate.** Asked to summarize, they produce confident
   conclusions that were never there, with the same prose they use for true
   things.
3. **The log becomes a diary.** Impressions and findings end up in the same
   voice, and weeks later you can't tell them apart.

The ledger is a set of file conventions and habits that address all three.

## What this is not

- Not a note-taking app, a scraper, or a service. It's four files and two scripts.
- Not a claim that a model can be trusted. It's a way to make a model's output
  checkable after the fact.
- Not a substitute for knowing your subject. The grades are only as good as the
  primaries you actually open.

## The architecture

Two model stations and one human:

- **Research station** (a cloud model with web access) proposes and verifies.
  Everything it produces is graded B until checked against a primary source.
- **Archive station** (a local model with file access) keeps custody: it runs a
  keyword search before any absence claim is written, files entries, and keeps
  the board in sync.
- **The human** originates and edits, and is the one station that can't be
  graded from inside the system.

Broad sweeps and second opinions can rotate through other models, expensive
ones included. They're graded the same way: a B is a B whoever wrote it.

Five kinds of files:

- an **append-only dated log** — the record; old entries are frozen;
- a **state board** — a cache, with "the log wins" printed at the top and a soft
  size cap so it gets distilled rather than grown; it stays a lean hub by rolling
  settled history into the digest below;
- a **monthly digest** — the derived rollup; when the board fills, settled history
  moves here so the board keeps only live rows (roll up, don't trim or raise the cap);
- a **source index** — one row per archived document, with key links;
- a **watch queue** — due (dated), pending (undated), resolved, triggers.

## The discipline

Eight rules do the most work (a ninth covers partial sources):

1. **Evidence grades.** A = verified against primaries, B = relayed, C =
   inference. Model self-reports — including the ledger's own summaries — are
   class-0. The system grades the models that run it, including itself.
2. **Every claim carries a pointer; every theory carries defeat conditions.**
3. **No absence claim without a corpus-wide search first.** "Never," "already,"
   "missed" fabricate most easily.
4. **Absent an independent second source, a claim stays a claim, not a finding.**
5. **Cost-weighted signals.** Actions over narration.
6. **Batch → verify → classify → provenance row → capped findings → coverage
   row.** Record what the sweep didn't reach.
7. **Numbered, adjudicated reviews.** Corrections are filed, never silently
   patched.
8. **Context transfer via packet.** The test isn't whether the packet reads
   well; it's whether a stranger reconstructs the project without inventing
   anything.
9. **Partial source, partial filing.** When a paste, extraction, or URL yields
   only a fragment — paywall, gating, a truncated body — say so and ask. Never
   file the fragment as if it were the whole.

## The transfer test

This is the part that makes the method measurable, and the part most people
skip. Rule 8 says a fresh model should be able to rebuild the project from the
packet. Test it instead of assuming it.

1. Generate a packet from the ledger, including everything.
2. Open a **fresh thread on a model that has never seen the project**.
3. Attach the packet and nothing else. No briefing, no framing, no hints.
4. Ask it to state, in its own words: the thesis, the evidence rules, the three
   most active questions, what is unresolved, and what is due in the next week.
5. **Write the answer key before the run**, and score against it. Do not grade
   from memory afterwards.
6. Fix what the run exposes. Then, if you changed the packet, run it again with
   the same key.

Three things to expect, all of them useful:

- **Defects in the artifact.** A cold reader will find stale pointers,
  duplicated rows, and claims whose grade outruns their evidence, because it
  has no memory smoothing over the gaps. Every one it finds is a real defect.
- **Errors in your key.** If the run says "the packet never says that," check
  the packet before the model. Keys get written from the full record, which is
  not the same document.
- **Counting failures.** Models miscount bulleted lists. Quote counts from the
  section headers ("showing 14 of 75"), never by counting items — and if a
  generator emits "…and N more," expect the miscount and remove the invitation.

A run that fails on substance is a fix to the packet, not a failure of the
model. A run that passes on substance and fails on arithmetic is usually a
formatting defect. Both are cheaper than discovering the same thing after six
weeks of compounding error.

## What's here

```
scripts/
  new-entry.py    create the next dated entry skeleton (refuses collisions,
                  computes the entry number as the max, never a first-match)
  packet.py       generate the cold-start packet (token budget + warnings)
templates/
  STATE.template.md   state-board skeleton with the boot sequence
  WATCH.sample.json   watch-queue schema (due / pending / resolved / triggers)
  entry-template.md   entry scaffold
  sample-entry.md     a fabricated entry showing the rubric in use
OPERATORS.md      one-page ops note, written for a model rather than a person
tests/            smoke tests; each builds a throwaway ledger in a temp dir
```

## Quick start

```bash
git clone https://github.com/jc-gh25/archiver-advisor.git
cd archiver-advisor
chmod +x scripts/*.py

mkdir -p ~/my-ledger
cp templates/STATE.template.md ~/my-ledger/STATE.md
cp templates/WATCH.sample.json ~/my-ledger/WATCH.json

# first entry (creates noteYYYY-MM-DD.md; the second on the same day is …a.md)
python3 scripts/new-entry.py --corpus ~/my-ledger

# the packet you hand to a cold model
python3 scripts/packet.py --corpus ~/my-ledger --budget 20000 --out packet.md
```

Naming is controlled by `--stem` (default `note`), so `--stem research-note`
gives you `research-note2026-01-08a.md`. Files must be named
`<stem>YYYY-MM-DD[x].md`; entries are ordered by the date in the filename, never
by modification time.

## Script design rules

Anything added to `scripts/` should stay boring:

- **Stdlib only.** No install step, no network calls, nothing to break offline.
- **Read-only where possible.** `packet.py` never writes into the ledger.
- **No hardcoded paths.** Everything takes `--corpus`.
- **Warn, don't guess.** A missing board, an unreadable queue, an oversized
  entry, an unindexed source: print a warning into the packet's manifest rather
  than silently omitting it. `--strict` turns warnings into a nonzero exit code
  so CI can catch drift.
- **Deterministic given inputs.** Order by filenames, not filesystem metadata;
  record content hashes in the manifest so a reader can see what changed.
- **No cleverness at write time.** `new-entry.py` refuses to overwrite and takes
  the entry number as a maximum over the board and every H1 on disk, because a
  first-match read on a stale board minted a duplicate number once.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

Ten tests cover: packet sections and header counts, filename ordering under
adversarial mtimes, warnings for unindexed sources / missing board / oversized
entries, read-only behaviour, and entry numbering (including the stale-board
regression). CI runs them on Python 3.9 and 3.12.

## Honest limits

The verifier and the commentator are the same class of model, so grading is a
discipline, not a guarantee. The ledger's own summaries are class-0 by rule.
And there is exactly one ungraded station — the human — which is why the human
edits.

The scripts enforce bookkeeping, not judgement. They can stop a duplicate entry
number or an unindexed source; they cannot tell you that a B-grade claim is
doing work in a conclusion.

This repo is a derived artifact, and derived artifacts drift. If it disagrees
with the practice it describes, the practice wins.

## License

MIT — see LICENSE.
