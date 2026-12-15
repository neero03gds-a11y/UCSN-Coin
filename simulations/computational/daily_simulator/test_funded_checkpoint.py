import sqlite3
import unittest
from contextlib import closing
from decimal import Decimal
from unittest.mock import patch

from economy import Config
from funded import Actors, Funded
from funded_checkpoint import Journal, snapshot
from funded_pilot import replay
from history import Flow
from simulate import encode
from test_simulator import day


class TestFundedCheckpoint(unittest.TestCase):
    def setUp(self):
        self.days = [day(i, int(i != 0), Decimal("0.03"), tx=25) for i in range(45)]
        self.market = Flow(self.days)
        self.model = Funded(Config("checkpoint", block_cycle=5),
                            Actors(discount_share_bps=6000, max_requests=8))
        self.settings = {"external": {self.days[30].time.isoformat(): {
            "food_reports": {"1": 10}, "price_per_atom": "1/100000000", "cost": "10"
        }}}

    def test_resume_matches_full_state_and_event_journal(self):
        with closing(sqlite3.connect(":memory:")) as first, closing(
            sqlite3.connect(":memory:")
        ) as second:
            full = Journal(first, "identity")
            partial = Journal(second, "identity")
            _, full_models = replay(self.days, [self.model], self.market, full, self.settings)
            self.assertEqual(full_models[0].food_reference, 10)
            other = Funded(self.model.config, self.model.actors)
            index, _ = replay(self.days, [other], self.market, partial, self.settings, 32)
            self.assertEqual(index, 32)
            _, resumed = replay(self.days, [other], self.market, partial, self.settings)
            self.assertEqual(encode(snapshot(full_models[0])), encode(snapshot(resumed[0])))
            self.assertEqual(list(full.rows()), list(partial.rows()))
            self.assertEqual(first.execute("SELECT * FROM events ORDER BY day, sequence").fetchall(),
                             second.execute("SELECT * FROM events ORDER BY day, sequence").fetchall())
            self.assertEqual(second.execute("SELECT COUNT(*) FROM saves").fetchone()[0], 2)
            with self.assertRaises(ValueError):
                Journal(second, "different")

    def test_uncommitted_events_are_rolled_back(self):
        with closing(sqlite3.connect(":memory:")) as db:
            journal = Journal(db, {"schema": 1})
            replay(self.days, [self.model], self.market, journal, self.settings, 7)
            expected = db.execute("SELECT COUNT(*) FROM events").fetchone()[0]
            original = journal.record_day

            def interrupt(index, scenario, record):
                original(index, scenario, record)
                if index == 9:
                    raise KeyboardInterrupt

            with patch.object(journal, "record_day", side_effect=interrupt):
                with self.assertRaises(KeyboardInterrupt):
                    replay(self.days, [self.model], self.market, journal, self.settings)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM days").fetchone()[0], 7)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM events").fetchone()[0], expected)
            checked, _ = journal.resume([self.model])
            self.assertEqual(checked, 7)
