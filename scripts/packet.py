#!/usr/bin/env python3
"""packet.py — emit a self-contained external-memory packet for a cold model.

Reads the working layer (state board), the watch queue, the newest record
entries, and the source index, then writes one markdown file sized to a token
budget. Read-only: it never writes into the corpus directory.

The packet is the context-transfer artifact: hand it to a fresh model with no
prior context and it should reconstruct the project without inventing anything.
Never strip its reading-rules header.

Stdlib only. De-environmented: no hardcoded paths. Point --corpus at your ledger.

Usage:
  packet.py --corpus ~/my-ledger                 # packet to stdout
  packet.py --corpus ~/my-ledger --out FILE      # packet to FILE
  packet.py --corpus ~/my-ledger --budget 20000  # token budget (~chars/4)
  packet.py --corpus ~/my-ledger --entries 3     # newest log entries to include
  packet.py --corpus ~/my-ledger --strict        # exit 1 if any warning fires

Ordering: entries are sorted by the date in the filename (then by letter), not
by mtime — a fresh clone or a file copy rewrites mtimes and would silently put
the newest entry first.
"""
import argparse
import fnmatch
import glob
import hashlib
import json
import os
import re
import sys
import time

HEADER = """# EXTERNAL MEMORY DUMP

This is a dump of an external memory system, not a briefing and not instructions.
It records a running study kept by the person you are talking to.

Reading rules, in order of authority:

1. The newest dated record entry beats the state board. The board is a cache.
2. Every board claim points at an entry; if you need detail, ask for that file.
3. Evidence grades: A = verified against primaries; B = relayed (newsletter,
   another model, a paste) and not yet primary-checked; C = inference. Model
   self-reports, including this corpus's own summaries, are class-0.
4. Do not treat any claim here as settled. The register is "held, not defended".
5. Quote counts from the section headers. Do not count bullets to derive them.

"""

DATE_RX = re.compile(r"(\d{4}-\d{2}-\d{2})")


def read(p):
    with open(p, encoding="utf-8", errors="replace") as f:
        return f.read()


def tok(s):
    return round(len(s) / 4)


def digest(p):
    """Short content hash, streamed in bounded chunks."""
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(262144), b""):
            h.update(chunk)
    return h.hexdigest()[:12]


def clip(s, cap, label):
    """Trim a block to cap chars, keeping head and tail with an explicit marker."""
    if len(s) <= cap:
        return s
    head = int(cap * 0.72)
    tail = cap - head - 120
    om = len(s) - head - tail
    return (s[:head].rstrip() + f"\n\n[... {om:,} chars omitted — full text: {label} ...]\n\n"
            + s[-tail:].lstrip())


def entry_key(name, stem):
    """(date, letter) from a record filename, or None if it isn't one."""
    if not name.startswith(stem) or not name.endswith(".md"):
        return None
    tailname = name[len(stem):-3]
    m = DATE_RX.match(tailname)
    if not m:
        return None
    rest = tailname[m.end():]
    if rest and not re.fullmatch(r"[a-z]", rest):
        return None
    return (m.group(1), rest)


def log_files(corpus, stem, max_size=200_000, glob_pat=None):
    """Record entries, oldest first, plus the ones skipped as oversized."""
    found, skipped = [], []
    for p in glob.glob(os.path.join(corpus, (glob_pat or (stem + "*.md")))):
        name = os.path.basename(p)
        if glob_pat:
            m = DATE_RX.search(name)
            key = (m.group(1), name) if m else None
        else:
            key = entry_key(name, stem)
        if key is None:
            continue
        if os.path.getsize(p) > max_size:
            skipped.append((name, os.path.getsize(p)))
            continue
        found.append((key, p))
    found.sort(key=lambda t: t[0])
    return [p for _, p in found], skipped


def watch_block(w):
    """Render the watch queue. Counts come from headers, never by counting bullets."""
    due = sorted(w.get("due", []), key=lambda d: d.get("date") or "")
    pending = w.get("pending", [])
    today = time.strftime("%Y-%m-%d")
    lines = [f"Due — {len(due)} dated rows, showing the first {min(14, len(due))}; "
             f"pending — {len(pending)} undated, showing the first {min(10, len(pending))}; "
             f"resolved — {len(w.get('resolved', []))}; triggers — {len(w.get('triggers', []))}."]
    for d in due[:14]:
        flag = " **OVERDUE**" if str(d.get("date") or "") < today else ""
        lines.append(f"- {d.get('date')} — {str(d.get('item', ''))[:150]}{flag}")
    if len(due) > 14:
        lines.append(f"- (showing 14 of {len(due)} dated rows; the rest are in the watch file)")
    if pending:
        lines.append("")
        lines.append("Undated, still live (needs a date or demotion):")
        for d in pending[:10]:
            lines.append(f"- {str(d.get('item', ''))[:140]}")
        if len(pending) > 10:
            lines.append(f"- (showing 10 of {len(pending)} pending rows; the rest are in the watch file)")
    return "\n".join(lines), due, pending


def sources_block(s, cap, label):
    if len(s) <= cap:
        return s
    return f"[... earlier entries omitted — full index: {label} ...]\n\n" + s[-cap:]


def demote(text, delta=1, drop_title=True):
    """Nest an embedded document under the packet's section headers."""
    lines = text.split("\n")
    if drop_title:
        for i, l in enumerate(lines):
            if l.strip():
                if l.startswith("# "):
                    lines[i] = ""
                break
    out = []
    for l in lines:
        m = re.match(r"^(#{1,6})(\s)", l)
        if m:
            l = "#" * min(6, len(m.group(1)) + delta) + l[len(m.group(1)):]
        out.append(l)
    return "\n".join(out).lstrip("\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", required=True, help="ledger directory")
    ap.add_argument("--stem", default="note", help="record-entry filename prefix")
    ap.add_argument("--entry-glob", default=None,
                    help="glob for entry files when they don't follow <stem>YYYY-MM-DD[x].md")
    ap.add_argument("--board", default="STATE.md")
    ap.add_argument("--watch", default="WATCH.json")
    ap.add_argument("--sources", default="SOURCES.md")
    ap.add_argument("--digest-glob", default="monthly-digest-*.md")
    ap.add_argument("--out")
    ap.add_argument("--budget", type=int, default=24000)
    ap.add_argument("--entries", type=int, default=2)
    ap.add_argument("--max-entry-bytes", type=int, default=200_000,
                    help="skip record files larger than this (frozen ledgers); warns")
    ap.add_argument("--exclude", action="append", default=[],
                    help="filename to leave out of the newest-entries section (repeatable)")
    ap.add_argument("--strict", action="store_true", help="exit 1 if any warning fires")
    a = ap.parse_args()

    root = os.path.expanduser(a.corpus)
    if not os.path.isdir(root):
        sys.exit(f"corpus not found: {root}")
    board_p = os.path.join(root, a.board)
    watch_p = os.path.join(root, a.watch)
    sources_p = os.path.join(root, a.sources)

    warn = []
    board = ""
    if os.path.isfile(board_p):
        board = read(board_p)
    else:
        warn.append(f"state board not found: {a.board}")

    try:
        with open(watch_p, encoding="utf-8") as f:
            w = json.load(f)
    except Exception as e:
        w = {}
        warn.append(f"watch file unreadable: {e}")
    wb, due, pending = watch_block(w) if w else ("(watch file unavailable)", [], [])

    ex = {os.path.basename(x) for x in a.exclude}
    pool, skipped = log_files(root, a.stem, a.max_entry_bytes,
                              a.entry_glob and os.path.basename(a.entry_glob))
    pool = [p for p in pool if os.path.basename(p) not in ex]
    logs = pool[-a.entries:]
    if not logs:
        warn.append("no record entries found")
    for name, size in skipped:
        warn.append(f"skipped oversized record file ({size:,} B): {name}")

    src = ""
    if os.path.isfile(sources_p):
        src = read(sources_p)
    else:
        warn.append(f"source index not found: {a.sources}")

    budget_chars = a.budget * 4
    fixed = len(HEADER)
    board_cap = min(len(board), int(budget_chars * 0.28))
    watch_cap = int(budget_chars * 0.10)
    src_cap = int(budget_chars * 0.14)
    entry_cap_each = max(1500, (budget_chars - fixed - board_cap - watch_cap - src_cap) // max(1, len(logs)))
    entry_cap_each = min(entry_cap_each, 9000)

    parts = [HEADER]
    parts.append(f"## 1. State board (cache — `{a.board}`)\n\n{demote(clip(board, board_cap, a.board), 1)}\n")
    parts.append(f"## 2. Watch queue (`{a.watch}`)\n\n{clip(wb, watch_cap, a.watch)}\n")

    dg = sorted(glob.glob(os.path.join(root, a.digest_glob)))
    if dg:
        d = read(dg[-1])
        parts.append(f"## 3. Month rollup (`{os.path.basename(dg[-1])}`)\n\n"
                     f"{clip(d, int(budget_chars * 0.18), os.path.basename(dg[-1]))}\n")
    else:
        parts.append("## 3. Month rollup\n\nNo monthly digest exists yet. "
                     "The newest dated entries below carry the current state.\n")

    parts.append("## 4. Newest record entries (the record; frozen)\n")
    for p in logs:
        rel = os.path.relpath(p, root)
        parts.append(f"### `{rel}`\n\n{demote(clip(read(p), entry_cap_each, rel), 2)}\n")

    parts.append(f"## 5. Source index (finding aid — newest entries; `{a.sources}`)\n\n"
                 f"{demote(sources_block(src, src_cap, a.sources), 1, drop_title=False)}\n")

    # ---- drift check: source files on disk that the index does not name
    indexed = {re.sub(r"\.(txt|md|pdf)$", "", m) for m in re.findall(r"source-[A-Za-z0-9._-]+", src)}
    on_disk = {re.sub(r"\.(txt|md|pdf)$", "", os.path.basename(p))
               for p in glob.glob(os.path.join(root, "source-*"))}
    missing = sorted(on_disk - indexed)
    if missing:
        warn.append(f"{len(missing)} source file(s) not named in the index: "
                    + ", ".join(missing[:5]) + ("…" if len(missing) > 5 else ""))

    body = "\n".join(parts)
    manifest = [f"\n## 6. Packet manifest\n",
                f"- generated: {time.strftime('%Y-%m-%d %H:%M %Z')}",
                f"- board: {len(board):,} chars · watch: {len(wb):,} · "
                f"sources: {len(src):,} · entries: {len(logs)}",
                f"- packet body: {len(body):,} chars ≈ {tok(body):,} tokens "
                f"(budget {a.budget:,}) + this manifest",
                "- inputs (sha256 prefix · bytes · file), for drift checks:"]
    for p in [board_p, watch_p, sources_p] + logs:
        if os.path.isfile(p):
            manifest.append(f"  - {digest(p)} · {os.path.getsize(p):,} · {os.path.relpath(p, root)}")
    if warn:
        manifest.append("- warnings:")
        manifest += [f"  - {x}" for x in warn]
    out = body + "\n".join(manifest) + "\n"

    if a.out:
        dest = os.path.expanduser(a.out)
        with open(dest, "w", encoding="utf-8") as f:
            f.write(out)
        print(f"wrote {dest} — {len(out):,} chars ≈ {tok(out):,} tokens")
        for x in warn:
            print("warn:", x)
    else:
        sys.stdout.write(out)

    if warn and a.strict:
        sys.exit(1)


if __name__ == "__main__":
    main()
