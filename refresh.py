"""Build the study separately so the server can keep serving a coherent snapshot."""
from datetime import date, datetime, timezone
from itertools import combinations
import json
from statistics import correlation
import sys
import numpy as np
from market import DATA, check, collect, save
from model import fit
from review import review


def stale(asset, today):
    age = (today - date.fromisoformat(asset['bars'][-1]['date'])).days
    return age < 0 or age > (1 if asset['kind']=='crypto' else 4)


def links(assets):
    prices = {a['symbol']:{b['date']:b['adj'] for b in a['bars']} for a in assets}
    pairs = []
    for a,b in combinations(prices, 2):
        days = sorted(prices[a].keys() & prices[b].keys())[-61:]
        if len(days) < 61:
            raise ValueError('Insufficient aligned closing dates')
        def returns(key):
            values = [prices[key][d] for d in days]
            return [y/x-1 for x,y in zip(values,values[1:])]
        pairs.append(dict(a=a,b=b,r=round(correlation(returns(a),returns(b)),5),
                          start=days[0],end=days[-1]))
    return pairs


def paths(bars, f, horizon):
    positions = {b['date']:i for i,b in enumerate(bars)}
    values = np.array([b['adj'] for b in bars])
    nearby = sorted(f['history'], key=lambda x:abs(x['prob']-f['prob']))[:f['neighbors']]
    segments = [values[i:i+horizon+1]/values[i]-1 for row in nearby if (i:=positions[row['date']])>=0]
    return np.quantile(segments,[.1,.5,.9],axis=0).T.tolist()


def build(raw):
    result = dict(recorded=raw['recorded'],warnings=raw['warnings'],assets=[],links=links(raw['assets']))
    for item in raw['assets']:
        bars = check(item['bars'], item['kind']=='crypto')
        a = dict(item,forecasts=fit(bars))
        for key,f in a['forecasts'].items():
            f['path'] = paths(bars,f,int(key))
            f['review'] = review(a,key,False)
        result['assets'].append(a)
    return result


def refresh(offline=False):
    path = DATA/'market.json'
    raw = json.loads(path.read_text()) if offline else collect()
    if not offline:
        today = datetime.now(timezone.utc).date()
        if any(stale(a,today) for a in raw['assets']):
            raise ValueError('A source is stale. Previous study retained.')
        previous = DATA/'study.json'
        if previous.exists():
            old = {a['symbol']:a['bars'][-1]['date'] for a in json.loads(previous.read_text())['assets']}
            if any(a['bars'][-1]['date'] < old.get(a['symbol'],'') for a in raw['assets']):
                raise ValueError('A source returned older data. Previous study retained.')
    result = build(raw)
    if not offline:
        save(path, raw)
    save(DATA/'study.json',result)
    return result


if __name__ == '__main__':
    study = refresh('--offline' in sys.argv)
    print('Completed', len(study['assets']), 'assets and',len(study['links']),'pairs')
