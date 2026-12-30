"""Synthetic sessions only. Run from the skill directory with python3 -B -m unittest discover -s tests."""

import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from uuid import uuid4

from scripts.verify_runtime import verify


MAIN, CHILD = str(uuid4()), str(uuid4())
PATH = "/root/data"
ASTRA, SOL = "gpt-6.3-astra", "gpt-6.2-sol"


def header(thread):
    source = "cli"
    if thread == CHILD:
        source = {"subagent": {"thread_spawn": {"parent_thread_id": MAIN, "agent_path": PATH}}}
    return {"type": "session_meta", "payload": {"id": thread, "source": source}}


def turn(model, turn_id="first", root="main", effort="medium"):
    ids = {"turn_id": turn_id, "root_turn_id": root}
    return [
        {"type": "event_msg", "payload": dict(ids, type="task_started")},
        {"type": "turn_context", "payload": dict(ids, model=model, effort=effort)},
    ]


class LocalEvidence(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        self.logs = self.home / "sessions/2026/01/01"
        self.logs.mkdir(parents=True)
        self.db = self.home / "state_test.sqlite"

    def log(self, *records, thread=CHILD):
        path = self.logs / f"rollout-date-{thread}.jsonl"
        path.write_text("".join(json.dumps(r) + "\n" for r in records))
        return path

    def worker(self, model=SOL, **kwargs):
        return verify(self.home, CHILD, model, MAIN, PATH, **kwargs)

    def test_allocations(self):
        for main, worker in [(ASTRA, SOL), (SOL, ASTRA), (SOL, SOL), (ASTRA, ASTRA)]:
            with self.subTest(main=main, worker=worker):
                self.log(header(MAIN), *turn(main, "main"), thread=MAIN)
                self.log(header(CHILD), *turn(worker))
                self.assertEqual(verify(self.home, MAIN, main)["status"], "MATCH")
                self.assertEqual(self.worker(worker)["status"], "MATCH")

    def test_main_and_worker_mismatch(self):
        self.log(header(MAIN), *turn(SOL, "main"), thread=MAIN)
        self.log(header(CHILD), *turn(ASTRA))
        self.assertEqual(verify(self.home, MAIN, ASTRA)["status"], "MISMATCH")
        self.assertEqual(self.worker()["status"], "MISMATCH")
        self.assertEqual(self.worker()["observed"], ASTRA)

    def test_missing_and_unrequested(self):
        self.assertEqual(self.worker()["status"], "UNVERIFIED")
        self.assertEqual(self.worker(None)["status"], "NOT_REQUESTED")
        self.log(header(CHILD), *turn(SOL, effort=None))
        self.assertEqual(self.worker(None)["status"], "NOT_REQUESTED")
        self.assertIsNone(self.worker()["effort"])

    def test_parent_history_cannot_verify_child(self):
        inherited = [header(CHILD), *turn(ASTRA, "main")]
        self.log(*inherited)
        self.assertEqual(self.worker(ASTRA)["status"], "UNVERIFIED")
        self.log(*inherited, *turn(SOL))
        self.assertEqual(self.worker()["status"], "MATCH")
        self.assertEqual(verify(self.home, CHILD, SOL, MAIN, "/root/other")["status"], "UNVERIFIED")
        self.assertEqual(verify(self.home, CHILD, SOL)["status"], "UNVERIFIED")

    def test_no_stale_match(self):
        self.log(header(CHILD), *turn(SOL), turn(ASTRA, "new")[0])
        self.assertEqual(self.worker()["status"], "UNVERIFIED")
        self.log(header(CHILD), *turn(SOL), turn(ASTRA)[1])
        self.assertEqual(self.worker()["status"], "UNVERIFIED")

    def test_intermediate_change_and_return(self):
        self.log(header(CHILD), *turn(SOL), *turn(ASTRA, "next", effort="high"), *turn(SOL, "last"))
        result = self.worker(from_turn="first")
        self.assertEqual(result["models"], [SOL, ASTRA, SOL])
        self.assertEqual(result["efforts"], ["medium", "high", "medium"])
        self.assertEqual(result["status"], "MISMATCH")
        self.assertEqual(self.worker(from_turn="missing")["status"], "UNVERIFIED")

    def test_reroute_blocks_match(self):
        self.log(header(CHILD), *turn(SOL), {"type": "event_msg", "payload": {"type": "model_reroute"}})
        self.assertEqual(self.worker()["status"], "UNVERIFIED")

    def test_unknown_schema_and_corrupt_input(self):
        with closing(sqlite3.connect(self.db)) as db:
            db.execute("CREATE TABLE threads (unknown TEXT)")
        self.assertEqual(self.worker()["status"], "UNVERIFIED")
        path = self.log(header(CHILD), *turn(SOL))
        self.assertEqual(self.worker()["status"], "MATCH")
        path.write_text('{"private":"not for output"')
        result = self.worker()
        self.assertEqual(result["status"], "UNVERIFIED")
        self.assertNotIn("private", str(result))

    def test_read_only_state_corroboration_and_conflicts(self):
        path = self.log(header(CHILD), *turn(SOL))
        with closing(sqlite3.connect(self.db)) as db:
            db.execute("CREATE TABLE threads (id, model, reasoning_effort, agent_path)")
            db.execute("CREATE TABLE thread_spawn_edges (parent_thread_id, child_thread_id)")
            db.execute("INSERT INTO threads VALUES (?,?,?,?)", (CHILD, SOL, "high", PATH))
            db.execute("INSERT INTO threads VALUES (?,?,?,?)", (MAIN, ASTRA, "low", "/root"))
            db.execute("INSERT INTO thread_spawn_edges VALUES (?,?)", (MAIN, CHILD))
            db.commit()
            before = (path.read_bytes(), self.db.read_bytes())
            result = self.worker()
            self.assertEqual(result["status"], "MATCH")
            self.assertIn("effort_issue", result)
            self.assertIsNone(result["effort"])
            self.assertEqual(before, (path.read_bytes(), self.db.read_bytes()))
            db.execute("UPDATE threads SET model=?", (ASTRA,))
            db.commit()
            self.assertEqual(self.worker()["status"], "UNVERIFIED")
            db.execute("UPDATE thread_spawn_edges SET parent_thread_id=?", (CHILD,))
            db.execute("UPDATE threads SET model=?", (SOL,))
            db.commit()
            self.assertEqual(self.worker()["status"], "UNVERIFIED")
