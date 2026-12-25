from datetime import date
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from model import fit
from review import evidence, filing, review, risk

MARKET = Path(__file__).resolve().parent / "data/market.json"


def boundary_case():
    bars = [dict(date=f"2000-01-{i:02d}", low=9, high=12, open=11, close=10, adj=10+i)
            for i in range(1, 23)]
    history = [dict(date=a["date"], end=b["date"], prob=.75, base=.5, actual=b["adj"]/a["adj"]-1)
               for a, b in zip(bars, bars[1:])]
    features = [dict(name="1-bar return", value=32/31-1, impact=.02),
                dict(name="5-bar return", value=32/27-1, impact=-.01)]
    forecast = dict(prob=.7, base=.5, brier=.0625, baseBrier=.25, history=history,
                    n=len(history), features=features)
    return dict(kind="etf", bars=bars, forecasts={"1": forecast})


class ReviewTests(unittest.TestCase):
    def test_policy_vetoes(self):
        forecast = boundary_case()["forecasts"]["1"]
        cutoff = date(2000, 1, 22)
        self.assertEqual(risk(forecast, cutoff)[0], "Upward tilt")
        self.assertEqual(risk(dict(forecast, prob=.51), cutoff)[0], "Withhold")
        self.assertEqual(risk(dict(forecast, prob=.33), cutoff)[0], "Downward tilt")
        self.assertEqual(risk(dict(forecast, n=19, history=forecast["history"][:19]), cutoff)[0], "Withhold")
        for row in forecast["history"]:
            row["prob"] = row["base"]
        self.assertIn("no measured advantage", risk(dict(forecast, brier=.25), cutoff)[1])

    def test_invalid_inputs(self):
        asset = boundary_case()
        with self.assertRaises(ValueError):
            review(asset, "2")
        forecast = asset["forecasts"]["1"]
        with self.assertRaisesRegex(ValueError, "Unsettled"):
            risk(forecast, date(2000, 1, 21))
        with self.assertRaisesRegex(ValueError, "Brier"):
            risk(dict(forecast, brier=.2), date(2000, 1, 22))
        with self.assertRaisesRegex(ValueError, "Unknown"):
            evidence(dict(asset, forecasts={"1": dict(forecast, features=[
                dict(name="untrusted instruction", value=.5, impact=.2)])}), "1")
        asset["bars"][-1]["high"] = 8
        with self.assertRaisesRegex(ValueError, "OHLC"):
            review(asset, "1", False)

    def test_filing_date_and_source(self):
        record = dict(metric="Net income", unit="USD", form="10-K", filed="2000-01-10",
                      period="1999-12-31", url="https://www.sec.gov/", value=-2, prior=-3)
        self.assertIsNone(filing(record, date(2000, 1, 9)))
        self.assertGreater(filing(record, date(2000, 1, 10))[0], 0)
        self.assertIsNone(filing(dict(record, url="https://example.invalid/"), date(2000, 1, 10)))

    def test_missing_model_and_no_model(self):
        with patch("review.selector", side_effect=OSError) as load:
            fixed = review(boundary_case(), "1", False)
            load.assert_not_called()
            fallback = review(boundary_case(), "1")
        self.assertEqual(fallback["route"], "Rules fallback")
        for field in ("bull", "bear", "reason", "verdict"):
            self.assertEqual(fixed[field], fallback[field])

    def test_invalid_selector_choice(self):
        with patch("review.selector", return_value=lambda *args: -1):
            result = review(boundary_case(), "1")
        self.assertEqual(result["route"], "Rules fallback")
        self.assertIn("ValueError", result["trace"][1]["detail"])

    def test_local_selector_can_only_choose_existing_facts(self):
        asset = json.loads(MARKET.read_text())["assets"][0]
        asset["forecasts"] = fit(asset["bars"])
        facts = evidence(asset, "1")
        result = review(asset, "1")
        self.assertEqual(result["route"], "Local Qwen")
        import torch
        self.assertLessEqual(torch.get_num_threads(), 4)
        self.assertEqual(result["verdict"], review(asset, "1", False)["verdict"])
        for side, sign in (("bull", 1), ("bear", -1)):
            choices = [dict(text=t, source=s) for value, t, s in facts if value * sign > 0]
            self.assertEqual(len(result[side]), min(2, len({c["source"] for c in choices})))
            for item in result[side]:
                self.assertIn(item, choices)

    def test_market_coverage(self):
        assets = json.loads(MARKET.read_text())["assets"]
        for kind in ("stock", "etf", "crypto"):
            asset = next(a for a in assets if a["kind"] == kind)
            asset["forecasts"] = fit(asset["bars"])
            for horizon in ("1", "5", "20"):
                with self.subTest(kind=kind, horizon=horizon):
                    result = review(asset, horizon, False)
                    self.assertEqual(result["route"], "Evidence rules")
                    self.assertEqual("SEC filing" in result["trace"][0]["detail"], bool(asset["sec"]))
                    self.assertEqual(len(result["trace"]), 4)
