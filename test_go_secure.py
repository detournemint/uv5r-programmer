#!/usr/bin/env python3
"""Checks for the Go Secure plan. No radio and no CHIRP required.

    python3 test_go_secure.py
"""
import csv
import os
import tempfile
import unittest

import go_secure
from guides.secure_card import build

HERE = os.path.dirname(os.path.abspath(__file__))
CHANNELS = os.path.join(HERE, "channels.csv")

# Seed locked so a change in the draw shows up as a diff, not a shrug.
# Channel numbers assume one repeater sitting on channel 1.
GOLDEN_SEED = "cedar-lamp-north"
GOLDEN = (
    (2, "2m", 147585),
    (3, "70cm", 437355),
    (4, "70cm", 431515),
    (5, "70cm", 432780),
    (6, "70cm", 423840),
    (7, "70cm", 431205),
    (8, "70cm", 436830),
    (9, "70cm", 434265),
    (10, "70cm", 428030),
    (11, "70cm", 439805),
    (12, "70cm", 428050),
    (13, "70cm", 425045),
    (14, "70cm", 422980),
    (15, "70cm", 428905),
    (16, "70cm", 434770),
    (17, "70cm", 433665),
    (18, "70cm", 420000),
    (19, "70cm", 427280),
    (20, "70cm", 421475),
    (21, "70cm", 425730),
    (22, "70cm", 424195),
    (23, "70cm", 422310),
    (24, "70cm", 421130),
    (25, "70cm", 426440),
    (26, "70cm", 429575),
    (27, "70cm", 432320),
    (28, "70cm", 438560),
    (29, "70cm", 435550),
    (30, "70cm", 439150),
    (31, "70cm", 430100),
    (32, "70cm", 436035),
    (33, "2m", 144395),
)


def repeater_csv(rows):
    tmp = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False,
                                      newline="", encoding="utf-8")
    fields = go_secure.CHIRP_FIELDS
    writer = csv.DictWriter(tmp, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        full = {k: "" for k in fields}
        full.update(row)
        writer.writerow(full)
    tmp.close()
    return tmp.name


class BandPlanTests(unittest.TestCase):
    def test_pool_matches_the_narcc_segments(self):
        pools = go_secure.eligible_pools()
        self.assertEqual(len(pools["2m"]), 318)
        self.assertEqual(len(pools["70cm"]), 4003)
        self.assertEqual(pools["2m"], sorted(pools["2m"]))
        self.assertTrue(all(go_secure.eligible(k) for k in pools["2m"]))
        self.assertTrue(all(go_secure.eligible(k) for k in pools["70cm"]))

    def test_repeater_edges(self):
        # kHz, eligible?
        cases = (
            (144000, True),
            (144495, True),
            (144500, False),
            (144895, False),
            (144900, True),
            (145095, True),
            (145100, False),
            (145495, False),
            (145500, True),
            (145995, True),
            (146000, False),
            (146400, False),
            (146405, True),
            (146520, True),
            (146595, True),
            (146600, False),
            (147400, False),
            (147405, True),
            (147585, True),
            (147595, True),
            (147600, False),
            (147995, False),
            (148000, False),
            (419995, False),
            (420000, True),
            (439995, True),
            (440000, False),
            (440995, False),
            (441000, True),
            (441005, False),
            (441875, False),
            (446000, True),
            (446500, True),
            (446875, False),
            (449975, False),
            (449995, False),
            (450000, False),
            (432100, True),
            (435000, True),
        )
        for khz, ok in cases:
            self.assertEqual(go_secure.eligible(khz), ok, khz)

    def test_word_list_has_no_duplicates(self):
        self.assertEqual(len(go_secure.WORDS), 64)
        self.assertEqual(len(set(go_secure.WORDS)), 64)


class PlanTests(unittest.TestCase):
    def setUp(self):
        self.path = repeater_csv([{
            "Location": "1",
            "Name": "K6LI V",
            "Frequency": "145.310000",
            "Duplex": "-",
            "Offset": "0.600000",
            "Tone": "Tone",
            "rToneFreq": "88.5",
            "Mode": "FM",
            "Power": "4.0W",
            "Comment": "keep me",
        }, {
            "Location": "10",
            "Name": "CALL 2M",
            "Frequency": "146.520000",
            "Duplex": "",
            "Offset": "0.000000",
            "Mode": "FM",
            "Power": "4.0W",
            "Comment": "replace me",
        }, {
            "Location": "30",
            "Name": "WX 1",
            "Frequency": "162.550000",
            "Duplex": "off",
            "Mode": "FM",
            "Comment": "replace me too",
        }])

    def tearDown(self):
        os.unlink(self.path)

    def test_same_seed_is_the_same_plan(self):
        a = go_secure.build_plan(GOLDEN_SEED, self.path)
        b = go_secure.build_plan(GOLDEN_SEED, self.path)
        self.assertEqual([(c["n"], c["band"], c["khz"], c["name"])
                          for c in a.simplex],
                         [(c["n"], c["band"], c["khz"], c["name"])
                          for c in b.simplex])

    def test_other_seed_is_a_different_plan(self):
        a = go_secure.build_plan(GOLDEN_SEED, self.path)
        b = go_secure.build_plan("cedar-lamp-south", self.path)
        self.assertNotEqual([c["khz"] for c in a.simplex],
                            [c["khz"] for c in b.simplex])

    def test_golden_channels(self):
        plan = go_secure.build_plan(GOLDEN_SEED, self.path)
        got = tuple((c["n"], c["band"], c["khz"]) for c in plan.simplex)
        self.assertEqual(got, GOLDEN)
        self.assertEqual(plan.counts, {"2m": 2, "70cm": 30})
        self.assertEqual(len(plan.simplex), 32)

    def test_repeaters_stay_and_other_channels_go(self):
        plan = go_secure.build_plan(GOLDEN_SEED, self.path)
        self.assertEqual(len(plan.repeaters), 1)
        kept = plan.repeaters[0]
        self.assertEqual(kept["Name"], "K6LI V")
        self.assertEqual(kept["Frequency"], "145.310000")
        self.assertEqual(kept["Duplex"], "-")
        self.assertEqual(kept["Comment"], "keep me")
        names = [c["name"] for c in plan.simplex]
        self.assertNotIn("CALL 2M", names)
        self.assertNotIn("WX 1", names)
        self.assertEqual(plan.simplex[0]["n"], 2)
        self.assertNotIn(1, [c["n"] for c in plan.simplex])
        self.assertEqual(plan.cleared, 127 - 1 - 32)

    def test_simplex_rows_are_plain_fm(self):
        plan = go_secure.build_plan(GOLDEN_SEED, self.path)
        seen = set()
        for ch in plan.simplex:
            row = ch["row"]
            self.assertEqual(row["Duplex"], "")
            self.assertEqual(row["Tone"], "")
            self.assertEqual(row["Mode"], "FM")
            self.assertEqual(row["Power"], "4.0W")
            self.assertLessEqual(len(row["Name"]), 7)
            self.assertEqual(row["Frequency"], go_secure.format_mhz6(ch["khz"]))
            self.assertNotIn(ch["khz"], seen)
            seen.add(ch["khz"])
            self.assertFalse(go_secure.in_repeater_segment(ch["khz"]))
        self.assertEqual(len(seen), 32)

    def test_spread_covers_each_band(self):
        pools = go_secure.eligible_pools()
        rng = go_secure.rng_for("slice-check")
        for band, count in (("2m", 2), ("70cm", 30)):
            pool = pools[band]
            picks = go_secure.stratified(pool, count, rng)
            indexes = [pool.index(k) for k in picks]
            self.assertEqual(indexes, sorted(indexes))
            self.assertLess(indexes[0], len(pool) // count + 1)
            self.assertGreater(indexes[-1], len(pool) - (len(pool) // count + 2))

    def test_a_repeater_in_the_middle_is_skipped(self):
        path = repeater_csv([{
            "Location": "5",
            "Name": "MID",
            "Frequency": "146.640000",
            "Duplex": "+",
            "Offset": "0.600000",
        }])
        try:
            plan = go_secure.build_plan("middle", path)
        finally:
            os.unlink(path)
        numbers = [c["n"] for c in plan.simplex]
        self.assertNotIn(5, numbers)
        self.assertEqual(numbers[0], 1)
        self.assertIn(6, numbers)

    def test_card_lists_the_seed_and_the_repeater(self):
        plan = go_secure.build_plan(GOLDEN_SEED, self.path)
        doc = build(plan)
        self.assertIn("cedar-lamp-north", doc)
        self.assertIn("K6LI V", doc)
        self.assertIn("145.310", doc)
        self.assertIn("Listen before you transmit", doc)
        self.assertIn("2 m", doc)
        self.assertIn("70 cm", doc)
        self.assertNotIn("CALL 2M", doc)
        self.assertNotIn("162.550", doc)

    def test_real_list_keeps_only_its_repeaters(self):
        plan = go_secure.build_plan(GOLDEN_SEED, CHANNELS)
        with open(CHANNELS, newline="", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
        repeaters = [r for r in rows
                     if (r.get("Duplex") or "").strip() in ("+", "-")]
        others = [r for r in rows if r not in repeaters and (r.get("Name") or "").strip()]
        self.assertGreaterEqual(len(repeaters), 1)
        kept = {(r["Location"].strip(), r["Name"], r["Frequency"], r["Duplex"])
                for r in plan.repeaters}
        original = {(r["Location"].strip(), r["Name"], r["Frequency"], r["Duplex"])
                    for r in repeaters}
        self.assertEqual(kept, original)
        simplex_freqs = {go_secure.format_mhz(c["khz"]) for c in plan.simplex}
        for row in others:
            self.assertNotIn(row["Name"], [c["name"] for c in plan.simplex])
        for khz in (c["khz"] for c in plan.simplex):
            self.assertFalse(go_secure.in_repeater_segment(khz))
        fixture = go_secure.build_plan(GOLDEN_SEED, self.path)
        self.assertEqual([c["khz"] for c in plan.simplex],
                         [c["khz"] for c in fixture.simplex])
        self.assertNotEqual([c["n"] for c in plan.simplex],
                            [c["n"] for c in fixture.simplex])


if __name__ == "__main__":
    unittest.main()
