# QuantLab verification

## Recorded study

At 07:38 UTC on 23 December 2026, the refresh recorded 20,960 bars across 12 US stocks, two ETFs and eight Coinbase USD pairs. The US feed lacked a completed close for December 22. The terminal used December 21 for US instruments and December 22 for crypto. All 12 companies supplied comparable annual SEC net income.

The 66 asset and horizon combinations produced 46,622 settled walk-forward forecasts. Only one combination had a lower Brier score than its training-frequency baseline. The risk policy withheld 65 views. The 20-observation BTC model scored 0.2571 against 0.2583. A gap of 0.0012 in one of 66 correlated comparisons can occur by chance. There is no demonstrated profitable trading strategy. Results are conditional on the historical snapshot and overlapping windows. A future refresh can change them.

## Model lab

The [comparison](COMPARISON.md) uses a common subset of 15,840 settled dates and asset-horizon combinations. Separate validation rows set the blend weights. All results use the same recorded market study as the original scorecard.

## Tests

All 24 Python tests passed. The model tests reconstruct historical labels, probabilities, features, bands and time boundaries. Review tests exercise local Qwen, missing weights, invalid evidence choices, filing dates and risk vetoes. Integration tests cover incomplete closes, invalid ranges, stale and unordered data, all band endpoints, correlation counts, a failed refresh and HTTP request restrictions.

The comparison tests check the shared dates and daily references, mature labels, held-out validation weights, fold scores, accuracy, log loss, Brier error, wins and stale request handling. Fitting all four competing models on Apple prices truncated to the first five-bar test origin reproduced those probabilities within 0.000001.

## In-app browser

- Chart mode, horizon and range changes worked. Keyboard navigation moved the inspected date from June 24 to June 25. Search found Ethereum and handled an empty result.
- Raising the absolute correlation threshold from 0.33 to 0.90 reduced visible links from 133 to five. Rotating the network, selecting Bitcoin, and comparing Apple below threshold all worked.
- Both Apple and Bitcoin ran local Qwen on their 20-observation forecasts. The former showed annual SEC evidence. The latter used no SEC filing. Both downloaded JSON records matched the refreshed study's forecast fields, historical rows, available filing and verdict. Adjacent snapshots can differ slightly after source revisions.
- The ledger paged forward and back. Selecting the BTC 20-bar score changed both asset and horizon. Refresh advanced the study timestamp while the previous study remained usable.
- The original four views had document widths equal to the viewport at 320, 390, 768, 1024 and 1440 CSS pixels. The phone view uses a horizontally scrolling watchlist. No console errors or warnings were recorded.
- **Model lab** retrained in 48.03 seconds. Its export matched the saved report. Switching from all horizons to 20 bars reduced the count from 15,840 to 5,280. Selecting Bitcoin showed 240 observations. Home, Right Arrow and End selected indices 0, 1 and 239. The training details showed the validation cutoff and latest fit. The mobile comparison and desktop views fit the same five widths. The browser logged no errors or warnings.

This verification did not measure whether Qwen's ranking improves research quality. It did not include a broker, live trading, a paid model or publication.
