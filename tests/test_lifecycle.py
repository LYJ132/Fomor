import json
import tempfile
import threading
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

import support  # noqa: F401
from fomor import Home, day_lock, finish, local_day, prepare

NOW = datetime(2026, 11, 26, 3, 0, tzinfo=timezone.utc)
# The system-local day of NOW decides "today": tests use relative days so
# they pass in any timezone (e.g. NOW is 2026-11-25 local in UTC-8).
TODAY = local_day(NOW)


def shift(day: str, days: int) -> str:
    base = datetime.strptime(day, "%Y-%m-%d")
    return (base + timedelta(days=days)).strftime("%Y-%m-%d")


YESTERDAY = shift(TODAY, -1)
OLDER = shift(TODAY, -3)
TOMORROW = shift(TODAY, 1)


def write_events(home: Home, day: str, prompts, session="s1"):
    path = home.events_dir / f"{day}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    records = []
    for index, prompt in enumerate(prompts):
        unique = uuid4().hex[:8]  # real ids are uuid-based: never collide across calls
        record = {
            "event_id": f"evt_{day}_{index}_{unique}",
            "session_id": session,
            "timestamp": f"{day}T00:00:00+00:00",
            "user_message": prompt,
            "fingerprint": f"fp_{day}_{index}_{unique}",
        }
        records.append(record)
    # Same locked-append path as the real hook, so concurrent writes race
    # with prepare exactly like production.
    with path.open("a", encoding="utf-8") as handle:
        with day_lock(handle):
            for record in records:
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    return records


def survivors(home: Home):
    out = []
    for path in home.events_dir.glob("*.jsonl"):
        out.extend(
            json.loads(line)
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        )
    return out


class LifecycleTest(unittest.TestCase):
    """Event lifecycle: single analysis day; snapshot handover, no markers."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Home(Path(self.tmp.name) / "home")
        self.home.ensure()

    def tearDown(self):
        self.tmp.cleanup()

    # ------------------------------------------------------------- prepare

    def test_prepare_reads_latest_past_day_without_deleting(self):
        write_events(self.home, YESTERDAY, ["问题一", "问题二"])
        report = prepare(self.home, NOW)
        self.assertEqual(report["analysis_date"], YESTERDAY)
        self.assertEqual(report["event_count"], 2)
        self.assertEqual(report["snapshot"]["files"], {f"{YESTERDAY}.jsonl": 2})
        self.assertTrue((self.home.events_dir / f"{YESTERDAY}.jsonl").exists())
        raw = (self.home.events_dir / f"{YESTERDAY}.jsonl").read_text(encoding="utf-8")
        self.assertNotIn("processed", raw)
        self.assertNotIn("analyzed", raw)

    def test_yesterday_absent_selects_latest_older_day(self):
        write_events(self.home, OLDER, ["更早的问题"])
        report = prepare(self.home, NOW)
        self.assertEqual(report["analysis_date"], OLDER)
        self.assertEqual(report["event_count"], 1)
        self.assertEqual(report["snapshot"]["files"], {f"{OLDER}.jsonl": 1})

    def test_no_past_events_returns_empty_but_still_snapshots_history(self):
        write_events(self.home, TODAY, ["今天的问题"])  # today is never analyzed
        report = prepare(self.home, NOW)
        self.assertIsNone(report["analysis_date"])
        self.assertEqual(report["events"], [])
        self.assertEqual(report["snapshot"]["files"], {})
        # An empty analysis still records success via finish.
        result = finish(self.home, report["snapshot"], NOW)
        self.assertEqual(result, {"deleted": [], "truncated": []})
        self.assertTrue((self.home.events_dir / f"{TODAY}.jsonl").exists())

    def test_only_latest_past_day_analyzed_older_days_cleaned_after_finish(self):
        write_events(self.home, OLDER, ["三天前 A", "三天前 B"])
        write_events(self.home, YESTERDAY, ["昨天的问题"])
        write_events(self.home, TODAY, ["今天 A", "今天 B"])
        write_events(self.home, TOMORROW, ["未来"], session="future")  # clock skew
        report = prepare(self.home, NOW)
        self.assertEqual(report["analysis_date"], YESTERDAY)
        self.assertEqual(report["event_count"], 1)
        self.assertEqual(
            report["snapshot"]["files"],
            {f"{OLDER}.jsonl": 2, f"{YESTERDAY}.jsonl": 1},
        )
        result = finish(self.home, report["snapshot"], NOW)
        self.assertEqual(result["deleted"], [f"{OLDER}.jsonl", f"{YESTERDAY}.jsonl"])
        self.assertEqual(result["truncated"], [])
        remaining = {path.name for path in self.home.events_dir.glob("*.jsonl")}
        self.assertEqual(remaining, {f"{TODAY}.jsonl", f"{TOMORROW}.jsonl"})
        self.assertEqual(
            sorted(event["user_message"] for event in survivors(self.home)),
            sorted(["今天 A", "今天 B", "未来"]),
        )  # order-independent: glob order differs across platforms

    def test_non_day_files_are_never_snapshotted(self):
        notes = self.home.events_dir / "notes.jsonl"
        notes.write_text('{"event_id":"n1","user_message":"杂项"}\n', encoding="utf-8")
        write_events(self.home, YESTERDAY, ["正常问题"])
        report = prepare(self.home, NOW)
        self.assertEqual(report["snapshot"]["files"], {f"{YESTERDAY}.jsonl": 1})
        finish(self.home, report["snapshot"], NOW)
        self.assertTrue(notes.exists())  # not Fomor data: never touched

    def test_failed_analysis_keeps_events(self):
        write_events(self.home, YESTERDAY, ["问题一"])
        prepare(self.home, NOW)
        # Analysis failed: finish never called.
        self.assertEqual(len(list(self.home.events_dir.glob("*.jsonl"))), 1)
        report = prepare(self.home, NOW)  # next run still reads them
        self.assertEqual(report["analysis_date"], YESTERDAY)
        self.assertEqual(report["event_count"], 1)

    def test_local_day_uses_system_local_time(self):
        # No timezone config: the OS environment decides the day boundary.
        moment = datetime.now(timezone.utc)
        self.assertEqual(local_day(moment), moment.astimezone().strftime("%Y-%m-%d"))
        self.assertEqual(local_day(moment), datetime.now().strftime("%Y-%m-%d"))

    # -------------------------------------------------------------- finish

    def test_finish_deletes_all_snapshotted_history(self):
        write_events(self.home, OLDER, ["旧问题"])
        write_events(self.home, YESTERDAY, ["昨天的问题", "昨天的问题二"])
        report = prepare(self.home, NOW)
        result = finish(self.home, report["snapshot"], NOW)
        self.assertEqual(result["deleted"], [f"{OLDER}.jsonl", f"{YESTERDAY}.jsonl"])
        self.assertEqual(result["truncated"], [])
        self.assertEqual(list(self.home.events_dir.glob("*.jsonl")), [])
        state = self.home.state()
        self.assertEqual(state["last_successful_analysis_at"], NOW.isoformat())
        self.assertNotIn("pending", state)

    def test_finish_keeps_messages_added_during_analysis(self):
        write_events(self.home, YESTERDAY, ["已分析的消息"])
        report = prepare(self.home, NOW)
        # Hook appends while the agent is analyzing.
        write_events(self.home, YESTERDAY, ["分析期间新增"], session="s2")
        result = finish(self.home, report["snapshot"], NOW)
        self.assertEqual(result["truncated"], [f"{YESTERDAY}.jsonl"])
        remaining = list(self.home.events_dir.glob("*.jsonl"))
        self.assertEqual(len(remaining), 1)
        content = remaining[0].read_text(encoding="utf-8")
        self.assertNotIn("已分析的消息", content)
        self.assertIn("分析期间新增", content)
        next_report = prepare(self.home, NOW)
        self.assertEqual(next_report["analysis_date"], YESTERDAY)
        self.assertEqual(next_report["event_count"], 1)

    def test_finish_refuses_mismatched_snapshot(self):
        write_events(self.home, YESTERDAY, ["问题一", "问题二"])
        report = prepare(self.home, NOW)
        path = self.home.events_dir / f"{YESTERDAY}.jsonl"
        lines = path.read_text(encoding="utf-8").splitlines()
        path.write_text("\n".join(lines[:-1]) + "\n", encoding="utf-8")  # a line vanished
        with self.assertRaises(ValueError):
            finish(self.home, report["snapshot"], NOW)
        # Nothing was deleted.
        self.assertTrue(path.exists())

    def test_finish_refuses_missing_file_and_invalid_snapshot(self):
        write_events(self.home, YESTERDAY, ["问题一"])
        report = prepare(self.home, NOW)
        (self.home.events_dir / f"{YESTERDAY}.jsonl").unlink()
        with self.assertRaises(ValueError):
            finish(self.home, report["snapshot"], NOW)
        with self.assertRaises(ValueError):
            finish(self.home, {"version": 99, "cutoff": NOW.isoformat(), "files": {}}, NOW)
        with self.assertRaises(ValueError):
            finish(self.home, None, NOW)

    def test_finish_refuses_stale_snapshot(self):
        write_events(self.home, YESTERDAY, ["旧问题"])
        report = prepare(self.home, NOW)
        with self.assertRaises(ValueError):
            finish(self.home, report["snapshot"], NOW + timedelta(hours=25))

    def test_repeated_finish_is_refused(self):
        write_events(self.home, YESTERDAY, ["问题一"])
        report = prepare(self.home, NOW)
        finish(self.home, report["snapshot"], NOW)
        with self.assertRaises(ValueError):
            finish(self.home, report["snapshot"], NOW)

    # ------------------------------------------------- legacy / robustness

    def test_old_pending_state_does_not_break_new_flow(self):
        self.home.state_file.parent.mkdir(parents=True, exist_ok=True)
        self.home.state_file.write_text(
            json.dumps({"last_analyzed_at": "2026-11-25T03:00:00+00:00", "pending": [{"id": "x"}]}),
            encoding="utf-8",
        )
        write_events(self.home, YESTERDAY, ["新流程下的问题"])
        report = prepare(self.home, NOW)
        self.assertEqual(report["analysis_date"], YESTERDAY)
        self.assertEqual(report["event_count"], 1)
        finish(self.home, report["snapshot"], NOW)
        self.assertNotIn("pending", self.home.state())

    def test_concurrent_prepare_and_hook(self):
        write_events(self.home, YESTERDAY, ["初始消息"])
        errors = []

        def hook_during_prepare():
            try:
                for index in range(5):
                    write_events(self.home, YESTERDAY, [f"并发新增{index}"], session=f"c{index}")
            except Exception as error:  # pragma: no cover
                errors.append(error)

        thread = threading.Thread(target=hook_during_prepare)
        thread.start()
        report = prepare(self.home, NOW)
        thread.join()
        self.assertEqual(errors, [])
        self.assertGreaterEqual(report["event_count"], 1)
        # Invariant: everything prepare read is gone after finish; everything
        # it did not read survives for the next run.
        read_ids = {event["event_id"] for event in report["events"]}
        finish(self.home, report["snapshot"], NOW)
        for event in survivors(self.home):
            self.assertNotIn(event["event_id"], read_ids)
        self.assertLessEqual(len(survivors(self.home)), 5)


if __name__ == "__main__":
    unittest.main()
