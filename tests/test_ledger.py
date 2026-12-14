#!/usr/bin/env python3
"""Smoke tests for the ledger scripts. Stdlib only; run with:

    python3 -m unittest discover -s tests -v

Each test builds a throwaway corpus in a temp directory, so nothing here
touches a real ledger.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACKET = os.path.join(ROOT, "scripts", "packet.py")
NEW_ENTRY = os.path.join(ROOT, "scripts", "new-entry.py")


def slurp(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def build(d, n_due=16, n_pending=12, indexed=True):
    """A minimal ledger: board, watch queue, source index, two entries."""
    write(os.path.join(d, "STATE.md"),
          "# State board\n\n**Updated:** 2026-01-02 (entry 3). The log wins.\n\n"
          "## Live rows\n\n- a row (2)\n- another row (3)\n")
    due = [{"date": f"2026-02-{i:02d}", "item": f"due item {i}",
            "instrument": "row A", "source_entry": "2"} for i in range(1, n_due + 1)]
    pending = [{"item": f"pending item {i}", "source_entry": "3"} for i in range(n_pending)]
    write(os.path.join(d, "WATCH.json"),
          json.dumps({"schema": 1, "updated": "2026-01-02",
                      "due": due, "pending": pending, "resolved": [], "triggers": []}, indent=1))
    write(os.path.join(d, "note2026-01-01.md"),
          "# note — 2026-01-01 (entry 2)\n\nProvenance: test.\n\n## 1. Findings\n\n- first entry\n")
    write(os.path.join(d, "note2026-01-02.md"),
          "# note — 2026-01-02 (entry 3)\n\nProvenance: test.\n\n## 1. Findings\n\n- second entry\n")
    write(os.path.join(d, "source-a.txt"), "raw archive\n")
    if indexed:
        write(os.path.join(d, "SOURCES.md"),
              "# Sources\n\n## 2026-01-02 — `source-a.txt`\n*test archive*\n")


def run(script, *args):
    return subprocess.run([sys.executable, script] + list(args),
                          capture_output=True, text=True)


class PacketTests(unittest.TestCase):
    def test_sections_and_counts(self):
        with tempfile.TemporaryDirectory() as d:
            build(d)
            r = run(PACKET, "--corpus", d, "--budget", "20000", "--entries", "2")
            self.assertEqual(r.returncode, 0, r.stderr)
            out = r.stdout
            for header in ("## 1. State board", "## 2. Watch queue", "## 3. Month rollup",
                           "## 4. Newest record entries", "## 5. Source index",
                           "## 6. Packet manifest"):
                self.assertIn(header, out)
            # counts come from the header, so a reader never has to count bullets
            self.assertIn("showing 14 of 16", out)
            self.assertIn("showing 10 of 12", out)
            self.assertNotIn("warnings:", out)
            self.assertIn("note2026-01-02.md", out)

    def test_order_is_by_filename_not_mtime(self):
        with tempfile.TemporaryDirectory() as d:
            build(d)
            # make the OLDER entry look newer on disk
            os.utime(os.path.join(d, "note2026-01-01.md"), (2e9, 2e9))
            os.utime(os.path.join(d, "note2026-01-02.md"), (1e9, 1e9))
            out = run(PACKET, "--corpus", d, "--entries", "2").stdout
            last = [l for l in out.splitlines() if l.startswith("### `")][-1]
            self.assertIn("note2026-01-02.md", last)

    def test_unindexed_source_warns_and_strict_fails(self):
        with tempfile.TemporaryDirectory() as d:
            build(d)
            write(os.path.join(d, "source-b.txt"), "not in the index\n")
            r = run(PACKET, "--corpus", d)
            self.assertIn("not named in the index", r.stdout)
            self.assertEqual(r.returncode, 0)
            s = run(PACKET, "--corpus", d, "--strict")
            self.assertEqual(s.returncode, 1)

    def test_missing_board_warns(self):
        with tempfile.TemporaryDirectory() as d:
            build(d)
            os.remove(os.path.join(d, "STATE.md"))
            out = run(PACKET, "--corpus", d).stdout
            self.assertIn("state board not found", out)

    def test_oversized_entry_is_skipped_loudly(self):
        with tempfile.TemporaryDirectory() as d:
            build(d)
            write(os.path.join(d, "note2026-01-03.md"), "# note — 2026-01-03 (entry 4)\n" + "x" * 5000)
            out = run(PACKET, "--corpus", d, "--max-entry-bytes", "1000").stdout
            self.assertIn("skipped oversized record file", out)

    def test_read_only(self):
        with tempfile.TemporaryDirectory() as d:
            build(d)
            before = sorted(os.listdir(d))
            run(PACKET, "--corpus", d)
            self.assertEqual(before, sorted(os.listdir(d)))


class NewEntryTests(unittest.TestCase):
    def test_suffix_and_numbering(self):
        with tempfile.TemporaryDirectory() as d:
            build(d)
            r1 = run(NEW_ENTRY, "--corpus", d, "--date", "2026-03-04")
            self.assertEqual(r1.returncode, 0, r1.stderr)
            first = os.path.join(d, "note2026-03-04.md")
            self.assertTrue(os.path.isfile(first))
            self.assertIn("(entry 4)", slurp(first))

            r2 = run(NEW_ENTRY, "--corpus", d, "--date", "2026-03-04")
            second = os.path.join(d, "note2026-03-04a.md")
            self.assertTrue(os.path.isfile(second), r2.stdout + r2.stderr)
            self.assertIn("(entry 5)", slurp(second))

    def test_dry_run_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            build(d)
            before = sorted(os.listdir(d))
            r = run(NEW_ENTRY, "--corpus", d, "--date", "2026-03-04", "--dry-run")
            self.assertIn("would create", r.stdout)
            self.assertEqual(before, sorted(os.listdir(d)))

    def test_bad_date_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            build(d)
            r = run(NEW_ENTRY, "--corpus", d, "--date", "March 4")
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("--date must be YYYY-MM-DD", r.stderr)

    def test_entry_number_is_max_not_first_match(self):
        """A stale board header must not mint a duplicate number."""
        with tempfile.TemporaryDirectory() as d:
            build(d)
            write(os.path.join(d, "STATE.md"), "# State board\n\n**Updated:** entry 2.\n")
            write(os.path.join(d, "note2026-01-09.md"),
                  "# note — 2026-01-09 (entry 9)\n")
            r = run(NEW_ENTRY, "--corpus", d, "--date", "2026-03-04", "--dry-run")
            self.assertIn("entry number: 10", r.stdout)


if __name__ == "__main__":
    unittest.main()
