# Architecture

The main question is whether the asset's measured history justifies confidence in today's estimate. Lead with the asset, currency, observation date and a large interactive price chart. Pair it with model uncertainty, then let the reader inspect contradictory evidence, historical errors and connected assets. Use dark graphite, cool blue for observed price, violet for model estimates, mint and coral with text for direction. Provide an equivalent list for graph selection.

```mermaid
flowchart LR
  Prices[US and Coinbase daily bars] --> Validation
  Validation --> Model[Walk-forward classifier]
  Validation --> Graph[Aligned return correlations]
  Model --> Score[Historical scorecard]
  SEC[SEC facts] --> Evidence
  Model --> Evidence
  Evidence --> Bull
  Evidence --> Bear
  Bull --> Review[Risk review]
  Bear --> Review
  Score --> Review
  Graph --> UI[Research desk]
  Review --> UI
  Model --> UI
```

Python owns data validation and forecast construction. The browser uses React and selected Bklit UI components, with local assets. The server exposes only allowlisted research operations over loopback. No write path to a financial account exists.

## Research operations

| Local endpoint | Contract |
| --- | --- |
| GET /api/study | Returns the last validated snapshot, with daily bars, 231 links, 66 forecast histories and rules-based reviews. |
| POST /api/refresh | Submit an empty JSON object. The server pulls the fixed watchlist, checks recency and ordering, refits the 66 daily logistic models and swaps the current study only after success. |
| POST /api/review | Submit the symbol, horizon as a string and exact recorded timestamp from the study. The server checks that snapshot, reranks evidence locally and returns the risk decision and trace. |
| GET /api/comparison | Returns the compressed training report or an empty runs list if no result matches the study timestamp. |
| POST /api/comparison | Submit only the current recorded timestamp in the recorded field. Runs the fixed local experiment and returns its result. Stale or extra fields return 409. |

The service binds to loopback and checks host and origin. Only one refresh, comparison or review runs at a time. A concurrent write returns 429. Old snapshot reviews and stale closes return 409. Missing or invalid inputs return 400. A failed refresh leaves the prior in-memory study available. The server sends the full compressed study for a small fixed watchlist. Larger universes would need paging and background updates. There is no scheduling service or brokerage integration.

## Data contracts

- [Yahoo Finance](https://finance.yahoo.com/) provides the US daily chart history through its public-facing chart endpoint. It is an unofficial data dependency and may change, revise values or be rate limited. The loader keeps up to 1,000 observations per asset, excludes the current session before 17:00 New York time and skips an incomplete trailing close. It checks chronological order, positive prices, OHLC ranges and gaps over five calendar days. This is a coarse gap check, not a full exchange holiday calendar.
- [Coinbase Exchange](https://docs.cdp.coinbase.com/api-reference/exchange-api/rest-api/products/get-product-candles) provides USD daily candles in three 290-day windows. UTC day boundaries define the observations. Interior gaps fail validation. The current UTC day is excluded.
- [SEC Company Facts](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) supplies annual net income in USD from the most recent eligible 10-K and its prior fiscal year on the same filing. Missing comparable facts do not prevent price analysis. The filing date is checked at day precision. Filing text and news are not classifier features.
- The UI and server treat crypto observations over one calendar day old and US closes over four calendar days old as stale. A refresh with a stale or regressing price source is rejected. A stale saved snapshot remains available for historical inspection. A stale estimate cannot authorize a new review.
- The graph aligns each instrument pair on their last 61 shared dates before calculating 60 returns. A Friday-to-Monday movement includes the weekend for crypto. Closes are asynchronous. The visual layout groups assets by kind. The numerical measure is Pearson correlation, not causality or a neural network prediction.

## Model lab

```mermaid
flowchart LR
  S[Recorded study] --> F[12 observations by 6 features]
  S --> R[Daily logistic and frequency]
  F --> W[Expanding splits with mature labels]
  W --> L[Matched logistic]
  W --> X[XGBoost]
  W --> N[LSTM and Transformer]
  X --> B[Equal advanced mean]
  N --> B
  B --> V[Validation shrinkage toward frequency]
  R --> V
  V --> T[Paired test ledger]
  R --> T
  L --> T
  X --> T
  N --> T
  T --> M[Model lab and export]
```

The data snapshot identifies the comparison. A refresh invalidates the displayed benchmark. The optional training job writes a separate result only on success. No comparison can change the risk policy.

[Comparison methods and evidence](COMPARISON.md) describe the two separate evaluation windows. The server runs training in a child process. Two CPU workers fit different instruments. Failed training returns 503 and leaves the last successfully written report available. A reader can still fetch the current study during training.

## Dashboard interaction

Frame the watchlist in #090d14 and #10141d. Highlight selection in #80aaff and keep #38d9ad for positive changes. A closing range instrument beside the Geist quote locates the last price within the observed window. Honor reduced motion and retain direct keyboard access.

## Disagreement

Markets reads the local comparison only for the active study timestamp. Each trace uses its own dashed 50% line and the same vertical scale. The gap in percentage points is 100 times the largest probability minus the smallest, across daily logistic, LSTM, Transformer and XGBoost. The historical maximum uses the first matching origin. The latest prediction is kept separate because its outcome has yet to settle. The outcome strip uses the sign of realized returns. It supplies no model inputs.

Volatility uses the sample standard deviation of 20 log returns from adjusted closes or, where unavailable, closes. Compare the latest with 252 preceding overlapping windows on the same asset. Count the fraction strictly below it. The low band is below 25%, the elevated band starts at 75%. This latest descriptive statistic does not enter the replay, forecast or risk decision.

## Studio pass

Use the existing market terminal and model ribbons as a single technical composition. Transition price, score and network changes within fixed reading edges. Keep the forecast caveats. Use local assets and native browser motion. Keep the same action on compact screens and use the final frame for reduced motion.
