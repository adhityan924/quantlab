# Evidence review

A review answers two questions. Which observations support each direction? Does the classifier have enough measured evidence to show a directional estimate? The second decision stays independent of the language model.

```mermaid
flowchart LR
  Bars[Completed prices] --> Facts[Source checks]
  Filing[Available annual filing] --> Facts
  Terms[Classifier contributions] --> Facts
  Facts --> Positive[Bull evidence]
  Facts --> Negative[Bear evidence]
  Positive --> Rank[Source order or local Qwen]
  Negative --> Rank
  History[Settled forecasts] --> Policy[Recompute scores and apply vetoes]
  Rank --> UI[Review and trace]
  Policy --> UI
```

## Worker rules

1. Read the trailing adjusted return over the chosen horizon and the latest close's position inside the daily range. A flat range adds no position evidence. A close above the midpoint counts toward the bull case. A close below it counts toward the bear case.
2. For stocks, compare annual net income with the previous comparable year supplied by the SEC loader. Check USD, form 10-K, SEC origin and filing date against the last observation. Compare signed dollar amounts so narrowing losses count as improvement. These annual facts provide context only. They do not enter the historical classifier.
3. Read each known feature's signed contribution to the classifier's log-odds for a positive return. Omit contributions that round to zero at three decimals. The sign describes the fitted model. It does not establish cause.
4. Each worker sees evidence for its own side. A positive contribution supports the bull case. A negative contribution supports the bear case. Each returns at most two facts from distinct source labels. A side can be empty. Multiple facts can depend on the same price series.

## Optional local ranking

`review(asset, horizon, use_model=False)` uses source order. The default `use_model=True` loads Qwen2.5-0.5B-Instruct only when a side has multiple candidates. The existing Relay environment reads local safetensors and tokenizer files from `../strata/weights/generate`. Model access is serialized and CPU tensor work is capped at four threads.

Each worker gives Qwen up to nine labeled facts in at most 512 input tokens. A single forward pass scores the allowed letter tokens. The highest scoring letter selects the lead fact. A second fact can come from a different source in the original order. No model text, tool command or price target can be returned. Missing weights, invalid selections or failed inference fall back to source order for the affected and subsequent workers. The trace reports which path ran, elapsed milliseconds and any exception class. Cold start includes model loading. Relevance improvements have not been benchmarked.

## Risk policy

The reviewer checks the number and order of settled observations and independently recomputes both Brier scores from those rows. A score is the mean squared difference between a probability and the observed positive-return indicator. Lower is better. A score mismatch or immature outcome fails validation.

The review withholds a view when any of these conditions applies.

- The classifier's Brier score equals or exceeds the training-frequency baseline.
- Fewer than 20 non-overlapping forecast windows are available. Count the first window, then the next one that starts at or after the previous selected outcome, and repeat.
- Today's probability differs from baseline by less than three percentage points.
- The probability is between the baseline and 50%, or equals 50%.

An estimate above both reference points gives an upward tilt. One below both gives a downward tilt. The 20-window and three-point cutoffs are illustrative policy choices. They have no statistical confidence guarantee. Score calculations include overlapping horizons. Even disjoint windows can be dependent. The review cannot establish profitability or execute a trade.

## Verification

Run the [README test command](README.md) against the existing snapshot. Tests exercise a stock, an ETF and cryptocurrency across all three horizons. The real local model test checks that each returned fact belongs to the correct side and that selection cannot change the decision. Isolated numerical fixtures exercise cutoff dates, weak evidence, bad measurements, missing model files and invalid choices. They are confined to tests.
