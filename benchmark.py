"""Descriptive comparisons. Resample dates jointly to preserve common market moves."""
import numpy as np

MODELS = ('base','daily','matched','xgb','lstm','transformer','blend','even')
DAYS = 40


def intervals(dates, improvements):
    dates = np.asarray(dates,dtype='datetime64[D]').astype(int)
    idx = dates-dates.min()
    length = idx.max()+1
    day = np.zeros((length,improvements.shape[1]+1))
    np.add.at(day,idx,np.column_stack((improvements,np.ones(len(dates)))))
    rng = np.random.default_rng(748)
    chunks = rng.integers(length,size=(1000,(length+DAYS-1)//DAYS))
    sample = (chunks[...,None]+np.arange(DAYS)).reshape(len(chunks),-1)[:,:length]%length
    sums = day[sample].sum(1)
    return np.quantile(sums[:,:-1]/sums[:,[-1]],[.025,.975],axis=0).T


def scores(runs):
    rows = [row for run in runs for row in run['rows']]
    probabilities = np.array([[row[k] for k in MODELS] for row in rows])
    y = np.array([int(row['actual']>0) for row in rows])[:,None]
    losses = (probabilities-y)**2
    gap = losses[:,[MODELS.index('daily')]]-losses
    bounds = intervals([row['end'] for row in rows],gap)
    brier = losses.mean(0)
    logloss = -np.log(np.clip(np.where(y, probabilities, 1-probabilities),1e-12,1)).mean(0)
    accuracy = ((probabilities>=.5)==y).mean(0)
    wins = (gap.reshape(len(runs),-1,len(MODELS)).mean(1)>1e-12).sum(0)
    by_fold = gap.reshape(len(runs),4,-1,len(MODELS)).mean((0,2)).T
    result = {}
    for i,name in enumerate(MODELS):
        p = probabilities[:,i]
        bins = np.minimum((p*10).astype(int),9)
        calibration = []
        for group in np.unique(bins):
            mask = bins==group
            calibration.append(dict(n=int(mask.sum()),pred=float(p[mask].mean()),actual=float(y[mask].mean())))
        result[name] = dict(brier=float(brier[i]), logLoss=float(logloss[i]),hit=float(accuracy[i]),
                            wins=int(wins[i]),gain=float(gap[:,i].mean()),interval=bounds[i].tolist(),
                            folds=by_fold[i].tolist(),calibration=calibration)
        if name in ('lstm','transformer'):
            result[name]['seedGap'] = float(np.mean([r[name+'Gap'] for r in rows]))
    return dict(n=len(rows),markets=len(runs),scores=result)


def summarize(runs):
    for run in runs:
        run['summary'] = scores([run])
    return {'all':scores(runs),**{str(h):scores([r for r in runs if r['horizon']==h]) for h in (1,5,20)}}
