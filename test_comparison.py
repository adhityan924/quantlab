import json
import math
from statistics import fmean
import unittest

import numpy as np

from compare import OUTPUT, sequences, shrinkage
from market import DATA


class ComparisonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        study = json.loads((DATA/'study.json').read_text())
        if not OUTPUT.exists():
            raise unittest.SkipTest('Run compare.py to verify the saved benchmark')
        report = json.loads(OUTPUT.read_text())
        if report['recorded'] != study['recorded']:
            raise unittest.SkipTest('Refit the comparison for this study')
        cls.assets = {a['symbol']:a for a in study['assets']}
        cls.runs = report['runs']
        cls.summary = report['summary']

    def test_calendar_and_reference(self):
        expected = {(s,h) for s in self.assets for h in (1,5,20)}
        self.assertCountEqual([(r['symbol'],r['horizon']) for r in self.runs],expected)
        for run in self.runs:
            asset,h = self.assets[run['symbol']],run['horizon']
            dates = [b['date'] for b in asset['bars']]
            ref = asset['forecasts'][str(h)]
            rows,valid = run['rows'],run['validation']
            self.assertEqual([r['date'] for r in valid],dates[-360-2*h:-240-2*h])
            self.assertLess(valid[-1]['end'],rows[0]['date'])
            self.assertEqual(len(rows),240)
            for row,old in zip(rows,ref['history'][-240:],strict=True):
                for key in ('date','end','base','actual'):
                    self.assertEqual(row[key],old[key])
                self.assertEqual(row['daily'],old['prob'])
            self.assertEqual(run['latest']['date'],dates[-1])
            self.assertEqual(run['latest']['daily'],ref['prob'])
            self.assertNotIn('actual',run['latest'])
            self.assertEqual([f['split'] for f in run['folds']],['validation']*2+['test']*4+['latest'])
            for i,f in enumerate(run['folds']):
                self.assertEqual(dates[dates.index(f['lastOrigin'])+h],f['lastLabel'])
                self.assertEqual(f['lastLabel'],f['start'])
                batch = (valid+rows+[run['latest']])[60*i:60*(i+1)]
                self.assertEqual((f['start'],f['end']),(batch[0]['date'],batch[-1]['date']))

    def test_validation_weight(self):
        self.assertEqual(shrinkage([dict(base=.5,actual=1,xgb=.5,lstm=.5,transformer=.5)]),0)
        for run in self.runs:
            def mean_prediction(row):
                return fmean(row[k] for k in ('xgb','lstm','transformer'))
            changes = [mean_prediction(r)-r['base'] for r in run['validation']]
            errors = [(r['actual']>0)-r['base'] for r in run['validation']]
            alpha = sum(c*e for c,e in zip(changes,errors))/sum(c*c for c in changes)
            self.assertAlmostEqual(run['alpha'],max(0,min(1,alpha)))
            for r in run['rows']+[run['latest']]:
                self.assertAlmostEqual(r['blend'],r['base']+run['alpha']*(mean_prediction(r)-r['base']))

    def test_scores_from_outcomes(self):
        for scope,summary in self.summary.items():
            runs = [r for r in self.runs if scope=='all' or str(r['horizon'])==scope]
            rows = [r for run in runs for r in run['rows']]
            self.assertEqual(summary['n'],len(rows))
            self.assertEqual(summary['scores']['daily']['interval'],[0,0])
            for name,s in summary['scores'].items():
                probs = [r[name] for r in rows]
                self.assertTrue(all(0<=p<=1 for p in probs))
                pairs = [(r[name],r['actual']>0) for r in rows]
                self.assertAlmostEqual(s['hit'],fmean((p>=.5)==y for p,y in pairs))
                self.assertAlmostEqual(s['brier'],fmean((p-y)**2 for p,y in pairs))
                self.assertAlmostEqual(s['logLoss'],fmean(-math.log(max(1e-12,p if y else 1-p)) for p,y in pairs))
                self.assertEqual(sum(b['n'] for b in s['calibration']),len(rows))
                self.assertLessEqual(*s['interval'])
                gains = [(r['daily']-y)**2-(p-y)**2 for r,(p,y) in zip(rows,pairs)]
                for i,gain in enumerate(s['folds']):
                    self.assertAlmostEqual(gain,fmean(v for j,v in enumerate(gains) if j%240//60==i))
                self.assertEqual(s['wins'],sum(fmean(gains[i:i+240])>1e-12 for i in range(0,len(rows),240)))

    def test_first_forecast_without_any_future_prices(self):
        from challengers import predict, torch
        run = next(r for r in self.runs if r['symbol']=='AAPL' and r['horizon']==5)
        bars = self.assets['AAPL']['bars']
        row = run['rows'][0]
        prices = np.array([b['adj'] for b in bars if b['date']<=row['date']])
        windows = sequences(prices,12)
        self.assertEqual(windows.shape,(len(prices)-71,12,6))
        labels = (prices[76:]>prices[71:-5]).astype(float)
        threads = torch.get_num_threads()
        try:
            torch.set_num_threads(1)
            result = predict(windows[:-5],labels,windows[-1:])
        finally:
            torch.set_num_threads(threads)
        for name in ('matched','xgb','lstm','transformer'):
            self.assertAlmostEqual(row[name],float(result[name][0]),delta=1e-6)
