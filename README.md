# QuantLab

Compare time-ordered forecasts for equities and crypto with historical baselines and local review.

## Before you start

The commands use a sibling [Relay](https://github.com/adhityan924/relay) checkout named `relay`. Follow its Python environment setup first. Its Python environment is enough. GPT-2 weights are unnecessary here.

Place [Strata](https://github.com/adhityan924/strata) alongside this repository as `strata` and follow its model setup. Model files stay local.

The compiled browser UI is included. Set up the Python dependencies below and run `mkdir -p data`, then `../relay/.venv/bin/python -B refresh.py` and `../relay/.venv/bin/python -B compare.py` before testing. No market records, weights or financial accounts are included.

Local research terminal for US equities, ETFs and Coinbase USD pairs. Uses public data and the existing local Python environment. No broker, order API or automatic trading. Research estimates are uncertain. Do not use them as personalized advice.

Read [plan](PLAN.md) and [design](DESIGN.md) first. From this folder use the following commands. The UI and local study are independent.

- Fetch public data and record the study with `../relay/.venv/bin/python -B refresh.py`.
- Run local tests with `../relay/.venv/bin/python -B -m unittest discover -v`.
- Optional for UI edits only. Install the local dependencies with `npm install --ignore-scripts --no-audit --no-fund react@19 react-dom@19 motion@12 d3-shape@3 d3-scale@4 d3-array@3 clsx@2 tailwind-merge@2 esbuild@0.25`.
- Bundle the interface with `npm run build`.
- Start with `../relay/.venv/bin/python -B server.py` and open [QuantLab](http://127.0.0.1:3019/). Use Control-C to stop.

To refit the models from a previously collected market snapshot without fetching data, run `../relay/.venv/bin/python -B refresh.py --offline`. The UI uses the last successfully validated study. Refresh from the browser loads the original fixed symbols only and refits all horizons. A network failure does not clear the saved study.

## Demo

1. **Markets** shows price history and estimated direction. Select 1, 5 or 20 observations. Compare the rise probability with the historical baseline. Switch to candlesticks. Move the pointer or focus the graph and use the arrow keys.
2. **Network** shows correlations on the last 60 aligned return intervals. Adjust the link threshold, rotate the layout, select an asset and choose a comparison. A filtered pair still has a numerical readout. On a narrow screen, pan the network horizontally.
3. **Review** shows competing evidence, annual filing context where available, model contributions and a risk decision. Select **Run local Qwen** to rerank evidence. The review trace distinguishes rules, local model and fallback.
4. **Scorecard** opens the forecast ledger. Expand the comparison to see all 66 scores, then select a score. The download button exports the selected forecast, evidence, source date, risk result and historical forecasts as JSON.
5. **Model lab** compares eight forecasting methods. Select a model, horizon or instrument. Use the replay slider to inspect individual predictions and expand the cutoff table. Export the full comparison from the top bar. On mobile, scroll the table sideways for gains and intervals.

Read the [experiment and measured results](COMPARISON.md), [results](RESULTS.md), [forecast method](MODEL.md), [review policy](REVIEW.md), [Bklit attribution](BKLIT.md) and the [font license](web/geist.LICENSE.txt).

## Runtime and redistribution

The compiled interface is included. Generate your own study locally. The source archive omits raw market history, model files, environments and installed dependencies. It contains the built UI. On another machine, create an empty `data` folder if absent, provide Python with NumPy and run the data collection command above before starting the server. The tested setup uses Python 3.13, NumPy 2.5.5, Node 24 and React 19. The command examples use the existing sibling Relay environment. Change only that interpreter path when using a different environment.

Local review additionally uses PyTorch 2.10.0, Transformers 4.57.6 and the existing Qwen2.5-0.5B-Instruct checkpoint in `../strata/weights/generate`. Without the model, the rules still work and the real-model integration test requires that checkpoint. No paid or remote language model is called.

This is a personal local study. Check data-provider rights before publishing datasets, screenshots or a hosted product. The Bklit adaptation and JavaScript bundle include third-party code. Keep the notices in `vendor/` with distributions.

## Model lab

Select **Train comparison** in Model lab or run `../relay/.venv/bin/python -B compare.py` after recording the study. It uses the saved daily observations, with no external requests or paid calls. The main terminal stays on the existing reference model. Refit after a market refresh to align the comparison with the new snapshot.

The local dependency command is `uv pip install --python ../relay/.venv/bin/python --target .deps --no-deps xgboost==3.2.0 scipy==1.17.1`. The dependencies live in this project. PyTorch and NumPy come from the existing Relay interpreter.

The comparison requires the local dependencies above and at least 660 bars per instrument for the longest horizon. Use the browser or the command line for a run, one at a time. The included aggregate benchmark records the documented run. The app reads its own full report from `data/comparison.json`. The comparison tests skip when a matching local report is absent. Run the comparison before the full test suite.

## Compare the four models

On Markets, the ribbons show daily logistic, LSTM, Transformer and XGBoost rise probabilities in order. The chart covers 240 settled origins. Move across a date or use the slider and arrow keys. Select a model to emphasize its trace. **Widest split** selects the largest disagreement and shows the realized outcome. **Latest** returns to the unsettled snapshot. **Full model study** opens the selected asset and horizon in Model lab. The phone layout stacks the same controls. When the saved comparison does not match the study, retrain from Model lab.
