"""Record paired out-of-sample predictions on a fixed QuantLab study."""
from concurrent.futures import ProcessPoolExecutor
import json
import os
from time import perf_counter

import numpy as np

from market import DATA, save
from model import LOOKBACK, MIN_TRAIN, _features

BLOCK, VALID, TEST = 60, 120, 240
ADVANCED = ('xgb','lstm','transformer')
OUTPUT = DATA/'comparison.json'


def origins(n, horizon):
    test = n-horizon-TEST
    valid = test-horizon-VALID
    for split,start,count in [('validation',valid,VALID), ('test',test,TEST), ('latest',n-1,1)]:
        for i in range(start,start+count,BLOCK):
            yield split,i,min(i+BLOCK,start+count)


def sequences(prices, width):
    windows = np.lib.stride_tricks.sliding_window_view(_features(prices),width,axis=0)
    return windows.swapaxes(1,2)


def shrinkage(rows):
    signal = np.array([sum(r[k] for k in ADVANCED)/3-r['base'] for r in rows])
    residual = np.array([int(r['actual']>0)-r['base'] for r in rows])
    norm = signal @ signal
    return float(np.clip((signal @ residual)/norm,0,1)) if norm else 0.


def experiment(asset, key):
    from challengers import STEPS, predict
    h = int(key)
    bars = asset['bars']
    dates = [b['date'] for b in bars]
    prices = np.array([b['adj'] for b in bars],dtype=float)
    series = sequences(prices,STEPS)
    first = LOOKBACK+STEPS-1
    returns = prices[first+h:] / prices[first:-h]-1
    labels = (returns>0).astype(float)
    ref = asset['forecasts'][key]
    daily = {r['date']:r for r in ref['history']}
    folds, valid, rows = [], [], []
    for split,start,stop in origins(len(prices),h):
        train_end = start-h
        count = train_end-first+1
        if count<MIN_TRAIN or stop<=start:
            raise ValueError('Insufficient mature rows for this benchmark')
        out = predict(series[:count],labels[:count],series[start-first:stop-first])
        folds.append(dict(split=split,train=count,lastOrigin=dates[train_end],
                          lastLabel=dates[train_end+h],start=dates[start],end=dates[stop-1]))
        for j,i in enumerate(range(start,stop)):
            current = split=='latest'
            reference = ref if current else daily[dates[i]]
            row = dict(date=dates[i],even=.5,base=reference['base'],daily=reference['prob'],
                       **{name:float(p[j]) for name,p in out.items()})
            if current:
                latest = row
                continue
            if reference['end']!=dates[i+h] or abs(returns[i-first]-reference['actual'])>1e-10:
                raise ValueError('Misaligned reference forecast')
            row.update(end=reference['end'],actual=reference['actual'])
            (valid if split=='validation' else rows).append(row)
    if valid[-1]['end'] >= rows[0]['date']:
        raise ValueError('Validation overlaps test outcomes')
    alpha = shrinkage(valid)
    for r in [*rows,latest]:
        r['blend'] = (1-alpha)*r['base'] + alpha*sum(r[k] for k in ADVANCED)/3
    return dict(symbol=asset['symbol'],horizon=h,folds=folds,alpha=alpha,
                validation=valid,rows=rows,latest=latest)


def run_asset(asset):
    import torch
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    started = perf_counter()
    experiments = [experiment(asset,key) for key in ('1','5','20')]
    print(asset['symbol'], round(perf_counter()-started,2), 'seconds',flush=True)
    return experiments


def run():
    from benchmark import summarize
    from challengers import SEEDS, STEPS, EPOCHS, torch, xgb
    start = perf_counter()
    study = json.loads((DATA/'study.json').read_text())
    runs = []
    with ProcessPoolExecutor(max_workers=2) as pool:
        for batch in pool.map(run_asset,study['assets']):
            runs.extend(batch)
    report = dict(recorded=study['recorded'],runs=runs,seeds=list(SEEDS),steps=STEPS,
                  epochs=EPOCHS,torch=torch.__version__,xgboost=xgb.__version__)
    report['summary'] = summarize(runs)
    report['seconds'] = round(perf_counter()-start,2)
    if json.loads((DATA/'study.json').read_text())['recorded']!=report['recorded']:
        raise ValueError('Market data changed during benchmark')
    save(OUTPUT,report)
    print('Saved',len(runs),'experiments in',report['seconds'],'seconds',flush=True)


if __name__=='__main__':
    os.environ['VECLIB_MAXIMUM_THREADS']='1'
    run()
