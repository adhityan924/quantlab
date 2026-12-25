# Does a more complex model improve QuantLab?

**The blend improved on daily logistic regression by 0.77% in mean squared probability error. The historical rise frequency beat the blend. A constant 50% probability had the lowest error overall.** Keep the advanced models in the lab. Collect new outcomes before changing the main forecast.

Dashboard · Bitcoin replay and training dates · Mobile · Recorded metrics

## Measured results

Study recorded 23 December 2026 at 07:38 UTC. The last US close available was December 21. The last Coinbase close was December 22. Every method faced the same 15,840 settled observations across 22 instruments and three horizons. Each pair contributes its last 240 settled forecasts. The [main scorecard](RESULTS.md) covers a longer period.

Brier score is the mean squared difference between the probability of a rise and the outcome, coded 1 or 0. Log loss penalizes confident mistakes more heavily. Lower values are better for both. Accuracy counts a predicted probability of 50% or more as a rise. For the fixed control, that convention always calls a rise. Its accuracy is just the observed share of rises.

| Method | Brier | Log loss | Accuracy | Pairs beating daily logistic |
| --- | ---: | ---: | ---: | ---: |
| Fixed 50% | 0.25000 | 0.69315 | 47.92% | 49/66 |
| Historical rise frequency | 0.25575 | 0.70551 | 52.48% | 51/66 |
| Validation blend | 0.25885 | 0.71284 | 52.24% | 43/66 |
| Daily logistic | 0.26085 | 0.71857 | 51.08% | Reference |
| LSTM | 0.26169 | 0.71966 | 51.50% | 27/66 |
| Transformer | 0.26617 | 0.73217 | 50.74% | 19/66 |
| Window logistic | 0.27116 | 0.75304 | 50.20% | 10/66 |
| XGBoost | 0.27394 | 0.74991 | 49.85% | 9/66 |

The original daily model is a useful reference because it is fast to refit and exposes each feature's contribution. The window model isolates the effect of architecture by giving logistic regression the same history and refit schedule as the three advanced models. LSTM beat that matched reference. It still had slightly more error than daily logistic overall.

| Forecast horizon | Daily logistic | XGBoost | LSTM | Transformer | Blend | Rise frequency |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 bar | 0.25231 | 0.25626 | 0.25245 | 0.25361 | 0.25139 | 0.25110 |
| 5 bars | 0.25692 | 0.26964 | 0.26021 | 0.26418 | 0.25590 | 0.25302 |
| 20 bars | 0.27331 | 0.29592 | 0.27241 | 0.28072 | 0.26925 | 0.26313 |

Each horizon contains 5,280 rows. At 20 bars, LSTM reduced Brier by 0.00090 against daily logistic. The descriptive 95% interval ran from -0.00595 to +0.00803. The direction of that advantage is uncertain. At the individual asset level, XGBoost scored 0.22538 on 20-bar Bitcoin but lost to daily logistic on 20 of the 22 assets at that horizon. Selecting just the best individual result would give a misleading impression.

## Experiment

1. Predict whether the adjusted close will rise over the next 1, 5 or 20 observations. Use the [same six price features](MODEL.md) for every architecture. The window models receive 12 consecutive feature rows. Standardize each of the 72 columns using the training prefix and clip to ±4 standard deviations.
2. For each asset and horizon, use two earlier blocks of 60 forecasts for validation. Leave a gap of one horizon so that the final validation result settles one observation before testing starts. Score four more blocks of 60. Refit from scratch at every block start. Each fit uses all eligible labels that have settled by that close. Features for later forecasts in the block advance with time. Refit once more at the latest close and keep that estimate out of the scores.
3. Train the four window models on identical rows. Keep the original daily model and its expanding historical frequency on their daily update schedule. Evaluate them at exactly the same forecast dates. The fixed 50% check was added after the first run.
4. Average the three advanced model probabilities. For each pair, choose the weight on this mean that minimizes squared error on the 120 validation outcomes, constrained to 0 through 1. Put the remaining weight on the historical frequency. Freeze the weight before testing. No test results set weights or select models for the main screen.
5. Store every date, realized return, estimate, training boundary and blend weight. The calibration chart groups predictions in 10 percentage point bands and compares each band's average forecast with its observed rise frequency.

| Model | Local training configuration |
| --- | --- |
| Window logistic | Flattened window, ridge penalty 0.05, unpenalized intercept |
| XGBoost 3.2.0 | 40 histogram trees, maximum depth 3, learning rate 0.06, minimum child weight 10, L2 penalty 6, seed 17 |
| LSTM | One recurrent layer with 16 units and a linear output on the last state |
| Transformer | One 16-dimensional encoder layer, four heads, learned positions, 32-unit feed-forward layer, GELU, no dropout, last-step output |

Both neural models use PyTorch 2.10.0 on CPU, binary cross entropy, AdamW at 0.003, weight decay 0.02, gradient norm limit 1, batch size 128 and six epochs. Average predictions from seeds 17 and 41. Mean absolute differences between the two seeds were 2.78 percentage points for LSTM and 4.14 for the Transformer.

## What the evidence supports

Gain equals daily logistic Brier minus candidate Brier. To keep shared market moves together, resample 40-calendar-day blocks of settlement dates jointly across assets and horizons, wrapping at the end. Report the 2.5th and 97.5th percentiles of 1,000 paired resamples. The blend's overall gain interval was +0.00002 to +0.00444. Its advantage shrank across the four blocks and reversed in the last one. The intervals are descriptive and have no adjustment for multiple comparisons.

These are retrospective tests on a fixed watchlist. Outcomes overlap. Sources can revise historical prices. The previous scorecard already covered these dates. No future market period has independently confirmed an advantage. A fresh evaluation should freeze these settings and record forecasts before their outcomes arrive. No trades, costs or portfolio returns were simulated.

## Reproduce and audit

Follow the [local commands](README.md#model-lab). The browser run took 48.03 seconds with two worker processes. A repeat on the same snapshot reproduced the original values in 7,920 validation records, 15,840 scored records and 66 latest estimates. The downloaded JSON matched the saved report. The included aggregate JSON documents this specific run. Refreshing data can produce different results.
