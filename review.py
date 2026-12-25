"""Bounded local evidence selection. Only the risk policy can assign a view."""
from datetime import date
from functools import lru_cache
from math import isclose, isfinite
from pathlib import Path
from statistics import fmean
from threading import Lock
from time import perf_counter
from urllib.parse import urlsplit

from model import NAMES

WEIGHTS = Path(__file__).resolve().parents[1] / "strata/weights/generate"
MODEL_LOCK = Lock()


def number(value):
    if type(value) not in (int, float) or not isfinite(value):
        raise ValueError("Expected a finite observation.")
    return value


def probability(value):
    if not 0 <= number(value) <= 1:
        raise ValueError("Expected a probability.")
    return value


def filing(record, cutoff):
    if not record:
        return None
    location = urlsplit(record["url"])
    if (record["metric"] != "Net income" or record["unit"] != "USD" or record["form"] != "10-K"
            or not date.fromisoformat(record["period"]) <= date.fromisoformat(record["filed"]) <= cutoff
            or location.scheme != "https" or location.netloc not in ("www.sec.gov", "data.sec.gov", "sec.gov")):
        return None
    current, prior = number(record["value"]), number(record["prior"])
    return (current - prior, f"Annual net income changed from ${prior:,.0f} to ${current:,.0f}.",
            f"SEC 10-K · filed {record['filed']}")


def evidence(asset, horizon):
    bars = asset["bars"]
    count = int(horizon)
    if len(bars) <= count:
        raise ValueError("Insufficient price history.")
    tail = bars[-count-1:]
    dates = [date.fromisoformat(row["date"]) for row in tail]
    if any(a >= b for a, b in zip(dates, dates[1:])) or any(number(row["adj"]) <= 0 for row in tail):
        raise ValueError("Invalid price window.")
    latest = bars[-1]
    low, opening, close, high = [number(latest[key]) for key in ("low", "open", "close", "high")]
    if not 0 < low <= min(opening, close) <= max(opening, close) <= high:
        raise ValueError("Invalid OHLC range.")
    move = latest["adj"] / tail[0]["adj"] - 1
    facts = [(move, f"The {count}-bar adjusted return was {move:+.2%}.",
              f"Prices · {dates[0]} to {dates[-1]}")]
    if high > low:
        position = (close - low) / (high - low)
        facts.append((position - .5, f"The close was {position:.1%} of the way from low to high.",
                      f"Daily range · {dates[-1]}"))
    sec = filing(asset.get("sec"), dates[-1]) if asset["kind"] == "stock" else None
    if sec:
        facts.insert(1, sec)
    forecast = asset["forecasts"][horizon]
    for feature in sorted(forecast["features"], key=lambda f: -abs(number(f["impact"]))):
        name, impact = feature["name"], feature["impact"]
        if name not in NAMES:
            raise ValueError("Unknown classifier feature.")
        if abs(impact) >= .0005:
            facts.append((impact, f"{name.capitalize()} of {number(feature['value']):.2%} "
                          f"contributed {impact:+.3f} to up log-odds.", f"Classifier · {horizon}-bar horizon"))
    return facts


@lru_cache(maxsize=1)
def selector():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    torch.set_num_threads(min(4, torch.get_num_threads()))
    tokenizer = AutoTokenizer.from_pretrained(WEIGHTS, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        WEIGHTS, local_files_only=True, use_safetensors=True).eval()

    @torch.inference_mode()
    def choose(side, horizon, options):
        labels = "ABCDEFGHI"[:len(options)]
        if len(labels) != len(options):
            raise ValueError("Too many options.")
        menu = "\n".join(f"{label}. {item['text']}" for label, item in zip(labels, options))
        messages = [{"role": "user", "content": f"Which fact most directly supports the {side} "
                     f"case over the next {horizon} observations? Choose one letter.\n{menu}"}]
        ids = tokenizer.apply_chat_template(messages, add_generation_prompt=True, return_tensors="pt")
        if ids.shape[1] > 512:
            raise ValueError("Evidence exceeds the context budget.")
        logits = model(ids, logits_to_keep=1, use_cache=False).logits[0, -1]
        scores = logits[[tokenizer.convert_tokens_to_ids(label) for label in labels]]
        if not torch.isfinite(scores).all():
            raise ValueError("Nonfinite selector scores.")
        return int(scores.argmax())

    return choose


def risk(forecast, asof):
    rows = forecast["history"]
    if not rows or forecast["n"] != len(rows):
        raise ValueError("Missing evaluation records.")
    last = end = None
    windows = 0
    for row in rows:
        start, maturity = date.fromisoformat(row["date"]), date.fromisoformat(row["end"])
        if not start < maturity <= asof or (last and start <= last):
            raise ValueError("Unsettled or unordered evaluation.")
        last = start
        if end is None or start >= end:
            end = maturity
            windows += 1
    for field, metric in (("prob", "brier"), ("base", "baseBrier")):
        score = fmean((probability(row[field]) - (number(row["actual"]) > 0)) ** 2 for row in rows)
        if not isclose(score, number(forecast[metric]), abs_tol=1e-9):
            raise ValueError("Brier score disagrees with history.")
    p, base = probability(forecast["prob"]), probability(forecast["base"])
    comparison = f"Brier {forecast['brier']:.4f} vs {forecast['baseBrier']:.4f} baseline."
    if forecast["brier"] >= forecast["baseBrier"]:
        return "Withhold", f"{comparison} The model has no measured advantage."
    if windows < 20:
        return "Withhold", f"Only {windows} non-overlapping outcomes. The review requires 20."
    estimate = f"Up probability {p:.1%} vs {base:.1%} baseline."
    if abs(p - base) < .03:
        return "Withhold", f"{estimate} The gap is below three percentage points."
    if (p - .5) * (p - base) <= 0:
        return "Withhold", f"{estimate} The estimate must be above both 50% and baseline or below both."
    return ("Upward tilt" if p > .5 else "Downward tilt"), (
        f"{comparison} Current estimate {p:.1%} vs {base:.1%} baseline. "
        f"{windows} non-overlapping windows. Historical performance can change.")


def review(asset, horizon, use_model=True):
    if horizon not in ("1", "5", "20") or type(use_model) is not bool:
        raise ValueError("Unsupported review request.")
    trace = []
    start = perf_counter()

    def record(name, detail):
        nonlocal start
        now = perf_counter()
        trace.append(dict(name=name, detail=detail, ms=round((now - start) * 1000, 2)))
        start = now

    facts = evidence(asset, horizon)
    has_filing = any(source.startswith("SEC") for _, _, source in facts)
    scope = "Prices, model and SEC filing" if has_filing else "Prices and model"
    record("Evidence", f"{scope}. Checked {len(facts)} observations.")
    route = "Evidence rules"
    result = {}
    for side, sign in (("bull", 1), ("bear", -1)):
        options = [dict(text=text, source=source) for value, text, source in facts if value * sign > 0]
        mode = "Source order"
        if use_model and len(options) > 1 and route != "Rules fallback":
            try:
                with MODEL_LOCK:
                    index = selector()(side, horizon, options)
                if type(index) is not int or not 0 <= index < len(options):
                    raise ValueError("Invalid selection.")
                options.insert(0, options.pop(index))
                route = mode = "Local Qwen"
            except (OSError, ImportError, ValueError, RuntimeError, IndexError) as error:
                route = "Rules fallback"
                mode = f"Source order after selector failure ({type(error).__name__})"
        selected = []
        for fact in options:
            if not selected or fact["source"] != selected[0]["source"]:
                selected.append(fact)
            if len(selected) == 2:
                break
        result[side] = selected
        record(side.title(), f"{mode}. Selected {len(selected)} of {len(options)} matching facts.")
    verdict, reason = risk(asset["forecasts"][horizon], date.fromisoformat(asset["bars"][-1]["date"]))
    record("Risk review", reason)
    return dict(**result, verdict=verdict, reason=reason, route=route, trace=trace)
