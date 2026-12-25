# Local research terminal

1. Collect completed daily bars from US exchanges via Yahoo Finance and Coinbase Exchange. Keep timestamps, explicit sources, gaps and a last known good study. Use filing dates for SEC evidence. Avoid paid services, order endpoints and personal data.
2. Predict positive close-to-close returns at 1, 5 and 20 observations using a regularized classifier. Fit with expanding historical windows. Preserve out-of-sample forecasts and compare probability error with a simple training-frequency baseline. Show uncertainty, model limitations and reasons to withhold a view.
3. Give bull and bear workers separate evidence, verify their sources and let a risk reviewer challenge weak predictions. Add local language model review where it improves evidence selection. No generated facts or free-form orders.
4. Build linked Bklit charts, a correlation network, a research desk and a historical scorecard. Verify chart interaction, market selection, review, refresh, stale data and narrow screens. Package local source, tests, diagrams and screenshots.

## Model comparison

The approved expansion compares XGBoost, LSTM and a Transformer with the existing logistic forecast on the same frozen data. Keep model research separate from the active forecast and risk policy.

1. Reuse all 22 assets and all three observation horizons. Use the last 240 settled forecasts per pair as the comparison sample. The original model has already been scored on this history, so this is a retrospective comparison.
2. Give all four competing architectures the same trailing 12 by 6 inputs. Refit at the start of four 60-origin test blocks using only outcomes already known. Compare to the original daily logistic and expanding up-frequency controls. Average two fixed neural seeds.
3. Freeze one extra challenger before inspecting test results. Fit a convex blend of the new architectures' mean and the historical frequency on an earlier 120 origins. Exclude any validation outcome that would settle on or after the first test origin. No test-based tuning or automatic promotion.
4. Score probabilities by Brier and log loss, direction at 50%, calibration, asset wins, and paired block uncertainty. Record every forecast and cutoff. Show a linked comparison view, export, stale-study handling and current experimental estimates.
5. Verify dates, model behavior, reproducibility and the real browser path. Refresh evidence, architecture and local source package.

6. Display four aligned rise probabilities with a date cursor, observed outcomes, largest disagreement and a volatility readout. Check the replay against the saved comparison and an independent calculation. Use the existing study and comparison APIs without additional training or provider calls.

## Studio pass

Use the existing market terminal and model ribbons as a single technical composition. Transition price, score and network changes within fixed reading edges. Keep the forecast caveats. Verify an action, compact layout and original offline checks.
