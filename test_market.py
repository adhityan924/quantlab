from datetime import date, datetime, timedelta, timezone
import gzip
from io import BytesIO
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from market import check, DATA, equities
from refresh import refresh, stale, links
from server import Handler, Snapshot, ADDRESS, writer


class MarketTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study = json.loads((DATA/'study.json').read_text())
        cls.assets = cls.study['assets']
        cls.snapshot = Snapshot(cls.study)

    def test_ranges_and_dates(self):
        a = self.assets[0]
        bars = a['bars']
        day = date.fromisoformat(bars[-1]['date'])
        self.assertTrue(stale(a,day + timedelta(days=5)))
        self.assertFalse(stale(a,day))
        with self.assertRaises(ValueError):
            check(bars[:-1]+[dict(bars[-1],low=bars[-1]['high']+1)],False)
        with self.assertRaises(ValueError):
            check(bars+[bars[-1]],False)
        coins = next(x['bars'] for x in self.assets if x['kind']=='crypto')
        with self.assertRaises(ValueError):
            check(coins[:100]+coins[101:],True)

    def test_partial_close_excluded(self):
        bars = self.assets[0]['bars'][-401:]
        stamps = [int(datetime.fromisoformat(b['date']+'T15:00:00+00:00').timestamp()) for b in bars]
        quote = {k:[b[k] for b in bars] for k in ('open','high','low','close','volume')}
        quote['close'][-1] = None
        obj = dict(meta=dict(symbol='AAPL',currency='USD'),timestamp=stamps,
                   indicators=dict(quote=[quote], adjclose=[dict(adjclose=[b['adj'] for b in bars])]))
        with patch('market.read',return_value=dict(chart=dict(result=[obj]))):
            clean = equities('AAPL',datetime.fromtimestamp(stamps[-1]+86400,timezone.utc))
        self.assertEqual(clean,bars[:-1])

    def test_band_endpoints_and_all_links(self):
        self.assertEqual(links(self.assets),self.study['links'])
        self.assertEqual(len(self.study['links']),len(self.assets)*(len(self.assets)-1)//2)
        for asset in self.assets:
            for h,f in asset['forecasts'].items():
                self.assertEqual(len(f['path']),int(h)+1)
                self.assertEqual(f['path'][0],[0,0,0])
                for value,k in zip(f['path'][-1],('low','median','high')):
                    self.assertAlmostEqual(value,f[k])
                for lo,mid,hi in f['path']:
                    self.assertLessEqual(lo,mid)
                    self.assertLessEqual(mid,hi)

    def test_failure_keeps_snapshot(self):
        with patch('refresh.collect',side_effect=OSError), patch('refresh.save') as save:
            with self.assertRaises(OSError):
                refresh()
            save.assert_not_called()

    def call(self,route,body=None,origin='http://'+ADDRESS):
        payload=json.dumps(body).encode() if body is not None else b''
        method='POST' if body is not None else 'GET'
        header=(f'{method} {route} HTTP/1.0\r\nHost: {ADDRESS}\r\nOrigin: {origin}\r\n'
                f'Content-Type: application/json\r\nContent-Length: {len(payload)}\r\n\r\n')
        response=bytearray()
        request=SimpleNamespace(makefile=lambda *_:BytesIO(header.encode()+payload),
                                settimeout=lambda _:None,sendall=response.extend)
        with patch.object(Handler,'log_message'):
            Handler(request,('127.0.0.1',0),SimpleNamespace(snapshot=self.snapshot))
        head,body=bytes(response).split(b'\r\n\r\n',1)
        return int(head.split()[1]),json.loads(gzip.decompress(body) if b'Content-Encoding: gzip' in head else body)

    def test_api_boundary(self):
        status,content=self.call('/api/study')
        self.assertEqual(status,200)
        self.assertEqual(self.study,content)
        self.assertEqual(self.call('/api/study',origin='https://example.invalid')[0],403)
        self.assertEqual(self.call('/api/order',{})[0],404)
        self.assertEqual(self.call('/api/refresh',{'url':'https://example.invalid'})[0],400)
        self.assertEqual(self.call('/api/review',{'recorded':'old','symbol':'BTC','horizon':'5'})[0],409)
        self.assertEqual(self.call('/api/review',{'recorded':self.study['recorded'],'symbol':'UNKNOWN','horizon':'5'})[0],400)
        with writer:
            self.assertEqual(self.call('/api/refresh',{})[0],429)

    def test_comparison_boundary(self):
        request = {'recorded':self.study['recorded']}
        self.assertEqual(self.call('/api/comparison', {'recorded':'old'})[0],409)
        self.assertEqual(self.call('/api/comparison', dict(request,command='other'))[0],409)
        with writer:
            self.assertEqual(self.call('/api/comparison',request)[0],429)
        mismatched = Snapshot({'recorded':'different'}).comparison()
        self.assertEqual(json.loads(gzip.decompress(mismatched)),{'recorded':'different','runs':[]})
