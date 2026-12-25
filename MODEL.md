# Directional forecast

The model asks whether the adjusted closing price will be higher after 1, 5 or 20 more observations. It learns a separate logistic regression for each asset and horizon. Each probability is a research estimate drawn from a historical sample. It does not specify a position, trade or expected profit.

## Time boundary

An observation is a completed source bar. These intervals may span several calendar days, especially for exchange holidays or missing data. The model requires at least 360 distinct dates in increasing order and finite positive adjusted closes. The data layer checks the source and completeness of each series. The classifier does not fill gaps. Its features first become available after 60 bars of history.

For horizon h and origin t, the realized return is adjusted close at t+h divided by adjusted close at t, minus one. A strictly positive return is class 1. A flat or negative return is class 0. At the end of t, training may use only feature origins through t−h, since those are the labels that have matured. An outcome that ends at t is available for a forecast made **after** that close. No same-close execution is assumed.

```mermaid
flowchart LR
  A[Completed bars through t] --> B[Trailing features]
  B --> C[Mature labels ending by t]
  C --> D[Normalize on training rows]
  D --> E[Regularized logistic fit]
  E --> F[Probability at t]
  C --> G[Historical up frequency]
  F --> H[Compare when t plus h arrives]
  G --> H
  H --> I[Out-of-sample scorecard]
```

## Fit and audit

The features are fractional returns over 1, 5, 20 and 60 observations, population standard deviation of the last 20 one-bar returns, and the relative distance from the highest close in the most recent 60 bars. Drawdown is zero at the window high and negative below it. Every raw feature value is in fraction units. Price is the only model input. News, filings, other assets and language model output have no influence on the fit.

At least 170 mature labels and both classes are required. The expanding training prefix supplies every mean and population standard deviation. A constant training column gets zero weight. Standardized inputs are clipped at ±4. The objective is average binary log loss plus 0.05 times half the sum of squared slope coefficients. The intercept is unpenalized. A Newton solve estimates the coefficients. An invalid input or failed fit raises an error rather than producing a default probability.

Each feature impact is the standardized value multiplied by its coefficient in the latest fit. Add all impacts to the intercept and apply the logistic function to recover the estimate. An impact describes a model contribution on the log-odds scale. It does not measure causation or a percentage change in price.

## Historical scorecard

Each past forecast uses a fresh fit at that close. The latest forecast uses all eligible outcomes through the last observed close. Its own future return is unknown and excluded from every score. For N input observations and horizon h, the history contains N − 60 − 170 − 2h + 1 scored forecasts. At the minimum sample size the longest horizon therefore supplies 91 forecasts.

- **Probability error.** The Brier score averages the squared distance between each probability and the eventual binary outcome. Lower is better. The benchmark repeats the calculation using the fraction of positive returns in each forecast's own mature training window. Every row has equal weight.
- **Directional accuracy.** A forecast of at least 50% counts as a positive prediction. The hit rate is the fraction of correct classifications. A model can guess the direction more often while assigning worse probabilities.
- **Return bands.** Select up to 100 scored forecasts for this asset and horizon closest to today's probability. Break ties by earlier date. The displayed low, midpoint and high summarize the 10th, 50th and 90th percentiles of their actual fractional returns, using linear interpolation. These describe historical analogues. They provide no guaranteed future coverage. The classifier estimates direction only.

Five- and twenty-bar outcomes overlap. Consecutive forecasts therefore share market moves. The row count overstates independent evidence. The instrument list is fixed and historical adjusted prices can be revised. This analysis uses a dated snapshot and cannot reconstruct exactly what a data vendor displayed on every prior date. Neither prediction error nor hit rate measures profitability. No transaction fees, slippage, position sizing, tax costs or execution latency enter this experiment.

## Verification

The seven model tests use the local market snapshot. They rebuild opening and ending dates, outcome eligibility, benchmark frequencies, scores, quantiles and current features. A truncated stock history and a truncated ETF history reproduce the corresponding historical forecast without future bars. The digital asset check uses the minimum 360 observations. Invalid prices, insufficient history, impossible dates, duplicate dates and reversed series must fail. Use the test command in the [README](README.md).
