"""Fixed public sources only. Keep partial daily bars out of the training set."""
from datetime import date, datetime, timedelta, timezone
import json
import math
from pathlib import Path
from time import sleep
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'
NY = ZoneInfo('America/New_York')
STOCKS = {
    'AAPL': ('Apple', 320193), 'MSFT': ('Microsoft', 789019), 'NVDA': ('NVIDIA', 1045810),
    'AMZN': ('Amazon', 1018724), 'GOOGL': ('Alphabet', 1652044), 'META': ('Meta', 1326801),
    'TSLA': ('Tesla', 1318605), 'JPM': ('JPMorgan Chase', 19617), 'XOM': ('Exxon Mobil', 34088),
    'LLY': ('Eli Lilly', 59478), 'WMT': ('Walmart', 104169), 'V': ('Visa', 1403161),
    'SPY': ('SPDR S&P 500 ETF', None), 'QQQ': ('Invesco QQQ', None)
}
COINS = {'BTC':'Bitcoin', 'ETH':'Ethereum', 'SOL':'Solana', 'LINK':'Chainlink',
         'LTC':'Litecoin', 'ADA':'Cardano', 'AVAX':'Avalanche', 'DOGE':'Dogecoin'}
UTC = timezone.utc


def read(url):
    request = Request(url, headers={'User-Agent':'QuantLab/1.0 personal market research'})
    with urlopen(request, timeout=14) as response:
        return json.load(response)


def check(bars, crypto):
    if len(bars) < 360:
        raise ValueError('Insufficient history')
    last = None
    for bar in bars:
        day = date.fromisoformat(bar['date'])
        if last and not 1 <= (day-last).days <= (1 if crypto else 5):
            raise ValueError(f'Gap or duplicate between {last} and {day}')
        last = day
        prices = [bar[k] for k in ('open','high','low','close','adj')]
        if not all(math.isfinite(p) and p > 0 for p in prices):
            raise ValueError(f'Invalid price on {day}')
        if min(prices[:4]) != bar['low'] or max(prices[:4]) != bar['high']:
            raise ValueError(f'Invalid daily range on {day}')
        if not math.isfinite(bar['volume']) or bar['volume'] < 0:
            raise ValueError(f'Invalid volume on {day}')
    return bars


def equities(symbol, now):
    raw = read(f'https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?range=5y&interval=1d')
    obj = raw['chart']['result'][0]
    if obj['meta']['symbol'] != symbol or obj['meta']['currency'] != 'USD':
        raise ValueError('Mismatched instrument')
    quote = obj['indicators']['quote'][0]
    adj = obj['indicators']['adjclose'][0]['adjclose']
    local = now.astimezone(NY)
    bars = []
    for i, timestamp in enumerate(obj['timestamp']):
        day = datetime.fromtimestamp(timestamp, NY).date()
        if day > local.date() or (day == local.date() and local.hour < 17):
            continue
        bar = {k:quote[k][i] for k in ('open','high','low','close','volume')}
        if i == len(obj['timestamp']) - 1 and (bar['close'] is None or adj[i] is None):
            continue
        bars.append(dict(bar, date=day.isoformat(), adj=adj[i]))
    return check(bars[-1000:], False)


def coinbase(symbol, now):
    end = now.date()
    bars = {}
    for _ in range(3):
        start = end - timedelta(days=290)
        url = f'https://api.exchange.coinbase.com/products/{symbol}-USD/candles'
        raw = read(f'{url}?granularity=86400&start={start}&end={end}')
        for stamp, lo, hi, op, close, vol in raw:
            day = datetime.fromtimestamp(stamp, UTC).date()
            if start <= day < end:
                bars[day] = dict(date=day.isoformat(), low=lo, high=hi, open=op,
                                 close=close, adj=close, volume=vol)
        end = start
        sleep(.15)
    return check([bars[day] for day in sorted(bars)], True)


def filing(cik, asof):
    facts = read(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010}.json')
    if int(facts['cik']) != cik:
        raise ValueError('Mismatched company')
    incomes = facts['facts']['us-gaap']['NetIncomeLoss']['units']['USD']
    annual = [x for x in incomes if x['form']=='10-K' and x['filed']<=asof and
              350 <= (date.fromisoformat(x['end'])-date.fromisoformat(x['start'])).days <= 375]
    if not annual:
        return None
    current = max(annual, key=lambda x:(x['end'], x['filed']))
    for prev in annual:
        if (prev['accn']==current['accn'] and
            date.fromisoformat(current['start'])-date.fromisoformat(prev['end'])==timedelta(days=1)):
            acc = current['accn']
            return dict(filed=current['filed'],period=current['end'],form='10-K',metric='Net income',
                        value=current['val'],prior=prev['val'],unit='USD',
                        url=f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-','')}/{acc}-index.html")


def collect():
    now = datetime.now(UTC)
    assets, warnings = [], []
    for symbol in [*STOCKS, *COINS]:
        crypto = symbol in COINS
        name, cik = (COINS[symbol], None) if crypto else STOCKS[symbol]
        kind = 'crypto' if crypto else 'stock' if cik else 'etf'
        try:
            bars = (coinbase if crypto else equities)(symbol, now)
        except (OSError, ValueError, TypeError, KeyError, IndexError) as exc:
            warnings.append(f'{symbol} unavailable ({type(exc).__name__})')
            print(symbol, str(exc)[:115], flush=True)
            continue
        sec = None
        if cik:
            try:
                sec = filing(cik, bars[-1]['date'])
            except (OSError, ValueError, TypeError, KeyError, IndexError):
                pass
            if not sec:
                warnings.append(f'{symbol} has no comparable SEC annual facts')
        print(symbol, len(bars), bars[-1]['date'], sec and sec['period'], flush=True)
        assets.append(dict(symbol=symbol, name=name, kind=kind, bars=bars, sec=sec))
    if len(assets) != len(STOCKS)+len(COINS):
        raise ValueError('Incomplete refresh: '+', '.join(warnings))
    return dict(assets=assets, recorded=now.isoformat(), warnings=warnings)


def save(path,data):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,allow_nan=False,separators=(',',':')))
    tmp.replace(path)
