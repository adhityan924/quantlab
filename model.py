"""Expanding-window direction estimates from completed adjusted closes."""

from datetime import date

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

HORIZONS = (1, 5, 20)
LOOKBACK, MIN_TRAIN, MIN_BARS = 60, 170, 360
RIDGE = .05
NAMES = ("1-bar return", "5-bar return", "20-bar return", "60-bar return",
         "20-bar volatility", "60-bar drawdown")


def _features(prices):
    changes = prices[1:] / prices[:-1] - 1
    returns = [prices[LOOKBACK:] / prices[LOOKBACK-k:-k] - 1 for k in (1, 5, 20, 60)]
    volatility = sliding_window_view(changes, 20)[LOOKBACK-20:].std(axis=1)
    peak = sliding_window_view(prices, LOOKBACK)[1:].max(axis=1)
    return np.column_stack([*returns, volatility, prices[LOOKBACK:] / peak - 1])


def _sigmoid(x):
    return 1 / (1 + np.exp(-x))


def _fit_weights(train, y):
    base = y.mean()
    if not 0 < base < 1:
        raise ValueError("Training requires both rising and non-rising outcomes")
    mean, scale = train.mean(axis=0), train.std(axis=0)
    scale[scale < 1e-12] = np.inf
    x = np.column_stack([np.ones(len(y)), np.clip((train - mean) / scale, -4, 4)])
    penalty = np.eye(x.shape[1]) * (len(y) * RIDGE)
    penalty[0, 0] = 0
    weights = np.zeros(x.shape[1])
    weights[0] = np.log(base / (1 - base))
    for _ in range(20):
        p = _sigmoid(x @ weights)
        gradient = x.T @ (p - y) + penalty @ weights
        hessian = x.T @ (x * (p * (1 - p))[:, None]) + penalty
        step = np.linalg.solve(hessian, gradient)
        weights -= step
        if np.max(np.abs(step)) < 1e-8:
            break
    else:
        raise ValueError("Direction fit did not converge")
    return weights, mean, scale


def _estimate(train, y, current):
    weights, mean, scale = _fit_weights(train, y)
    base = y.mean()
    impact = weights[1:] * np.clip((current - mean) / scale, -4, 4)
    return float(_sigmoid(weights[0] + impact.sum())), float(base), float(weights[0]), impact


def _horizon(dates, prices, x, h):
    actual = prices[h:] / prices[:-h] - 1
    labels = (actual > 0).astype(float)
    history = []
    for t in range(MIN_TRAIN + h - 1, len(actual)):
        # Only outcomes ending on or before the forecast close are observable.
        count = t - h + 1
        prob, base, _, _ = _estimate(x[:count], labels[:count], x[t])
        history.append(dict(date=dates[t], end=dates[t+h], prob=prob, base=base,
                            actual=float(actual[t])))
    prob, base, intercept, impact = _estimate(x[:len(labels)], labels, x[-1])
    scores = np.array([row["prob"] for row in history])
    bases = np.array([row["base"] for row in history])
    truth = labels[-len(history):]
    nearest = np.argsort(np.abs(scores - prob), kind="stable")[:100]
    low, median, high = np.quantile(actual[-len(history):][nearest], [.1, .5, .9])
    return dict(prob=prob, base=base, intercept=intercept, training=len(labels),
                brier=float(np.mean((scores - truth)**2)),
                baseBrier=float(np.mean((bases - truth)**2)),
                hit=float(np.mean((scores >= .5) == truth)), n=len(history), history=history,
                low=float(low), median=float(median), high=float(high), neighbors=len(nearest),
                features=[dict(name=name, value=float(v), impact=float(i))
                          for name, v, i in zip(NAMES, x[-1], impact, strict=True)])


def fit(bars):
    if len(bars) < MIN_BARS:
        raise ValueError(f"Need at least {MIN_BARS} completed bars")
    try:
        dates = [row["date"] for row in bars]
        prices = np.array([row["adj"] for row in bars], dtype=float)
        valid = all(date.fromisoformat(d).isoformat() == d for d in dates)
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("Expected ISO dates and adjusted closing prices") from exc
    if not valid or any(a >= b for a, b in zip(dates, dates[1:])):
        raise ValueError("Dates must be distinct and increasing")
    if prices.ndim != 1 or not np.isfinite(prices).all() or (prices <= 0).any():
        raise ValueError("Adjusted prices must be positive and finite")
    x = _features(prices)
    return {str(h): _horizon(dates[LOOKBACK:], prices[LOOKBACK:], x, h) for h in HORIZONS}
