"""Recompute labels, scorecards, return bands and timing boundaries on real closes."""
import json
from math import exp
from pathlib import Path
from statistics import mean, pstdev, quantiles
import unittest

from model import fit

MARKET = Path(__file__).with_name("data") / "market.json"


class ForecastTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.assets = json.loads(MARKET.read_text())["assets"]
        cls.bars = next(a["bars"] for a in cls.assets if a["kind"] == "stock")
        cls.results = fit(cls.bars)
        cls.prices = [r["adj"] for r in cls.bars]
        cls.dates = [r["date"] for r in cls.bars]

    def test_returns_and_mature_baseline(self):
        self.assertEqual(set(self.results), {"1", "5", "20"})
        for key, result in self.results.items():
            h = int(key)
            outcomes = [b/a-1 for a, b in zip(self.prices[60:], self.prices[60+h:])]
            up = [0]
            for value in outcomes:
                up.append(up[-1] + int(value > 0))
            self.assertEqual(result["training"], len(outcomes))
            self.assertAlmostEqual(result["base"], up[-1]/len(outcomes))
            self.assertEqual(result["n"], len(result["history"]))
            self.assertEqual(result["n"], len(outcomes) - 170 - h + 1)
            self.assertGreaterEqual(result["n"], 91)
            for j, row in enumerate(result["history"]):
                origin = 170 + j + h - 1
                self.assertEqual(row["date"], self.dates[60 + origin])
                self.assertEqual(row["end"], self.dates[60 + origin + h])
                self.assertAlmostEqual(row["actual"], outcomes[origin])
                self.assertAlmostEqual(row["base"], up[170+j] / (170+j))
                self.assertTrue(0 < row["prob"] < 1)

    def test_historical_forecast_matches_a_truncated_live_run(self):
        cutoff = 360
        short = fit(self.bars[:cutoff])
        for key, result in short.items():
            recorded = self.results[key]["history"]
            self.assertEqual(recorded[:result["n"]], result["history"])
            past = next(r for r in recorded if r["date"] == self.dates[cutoff-1])
            self.assertAlmostEqual(result["prob"], past["prob"])
            self.assertAlmostEqual(result["base"], past["base"])

    def test_scores_and_bands(self):
        for result in self.results.values():
            rows = result["history"]
            for name, field in (("brier", "prob"), ("baseBrier", "base")):
                score = mean((r[field] - (r["actual"] > 0))**2 for r in rows)
                self.assertAlmostEqual(result[name], score)
            self.assertAlmostEqual(result["hit"], mean((r["prob"] >= .5) == (r["actual"] > 0)
                                                       for r in rows))
            nearest = sorted(rows, key=lambda r: abs(r["prob"]-result["prob"]))[:100]
            self.assertEqual(len(nearest), result["neighbors"])
            deciles = quantiles([r["actual"] for r in nearest], n=10, method="inclusive")
            for i, field in ((0, "low"), (4, "median"), (8, "high")):
                self.assertAlmostEqual(deciles[i], result[field])

    def test_feature_values_and_contribution_sum(self):
        p = self.prices
        values = [p[-1]/p[-k-1]-1 for k in (1, 5, 20, 60)]
        values += [pstdev(b/a-1 for a, b in zip(p[-21:], p[-20:])), p[-1]/max(p[-60:])-1]
        for result in self.results.values():
            for f, value in zip(result["features"], values, strict=True):
                self.assertAlmostEqual(f["value"], value)
            logit = result["intercept"] + sum(f["impact"] for f in result["features"])
            self.assertAlmostEqual(1 / (1 + exp(-logit)), result["prob"])
        json.dumps(self.results, allow_nan=False)

    def test_coinbase_minimum_history_and_calendar_days(self):
        bars = next(a["bars"] for a in self.assets if a["kind"] == "crypto")[-360:]
        result = fit(bars)["20"]
        self.assertEqual(result["n"], 91)
        self.assertEqual(result["neighbors"], 91)
        final = result["history"][-1]
        self.assertEqual(final["date"], bars[-21]["date"])
        self.assertEqual(final["end"], bars[-1]["date"])
        self.assertAlmostEqual(final["actual"], bars[-1]["close"]/bars[-21]["close"]-1)

    def test_short_etf_history_cannot_use_the_next_price(self):
        bars = next(a["bars"] for a in self.assets if a["kind"] == "etf")[-382:]
        initial = fit(bars[:360])
        later = fit(bars)
        for key, result in initial.items():
            row = next(r for r in later[key]["history"] if r["date"] == bars[359]["date"])
            self.assertAlmostEqual(result["prob"], row["prob"])
            self.assertAlmostEqual(result["base"], row["base"])

    def test_reject_short_invalid_or_unordered_history(self):
        for bars in (self.bars[:359], self.bars[::-1], self.bars + self.bars[-1:]):
            with self.assertRaises(ValueError):
                fit(bars)
        for bad in ({"date": "2024-02-30"}, {"adj": 0}, {"adj": None}, {"adj": float("inf")}):
            with self.assertRaises(ValueError):
                fit(self.bars[:-1] + [{**self.bars[-1], **bad}])
