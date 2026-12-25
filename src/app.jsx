import Dispersion from './Dispersion.jsx'
import {useEffect,useState} from 'react'
import {createRoot} from 'react-dom/client'
import {line,area,curveMonotoneX} from 'd3-shape'
import Price from './Price.jsx'
import Network from './Network.jsx'
import Lab from './Lab.jsx'
import './style.css'

const money=v=>v.toLocaleString('en-US',{style:'currency',currency:'USD',maximumFractionDigits:v<1?5:v<10?3:2})
const pct=(p,d=1)=>(100*p).toFixed(d)+'%'
const signed=p=>(p>0?'+':'')+pct(p,2)
const tone=n=>n>=0?'up':'down'
const date=s=>new Date(s+'T00:00:00Z').toLocaleDateString('en-US',{month:'short',day:'numeric',year:'numeric',timeZone:'UTC'})
const delta=a=>a.bars.at(-1).close/a.bars.at(-2).close-1
const kinds={stock:'US equity',etf:'US ETF',crypto:'Coinbase'}
const icons={
  'Model lab':'M9 3h6m-5 0v6L4 19q-1 2 2 2h12q3 0 2-2L14 9V3M7 14h10',
  Refresh:'M20 10a8 8 0 1 0-2 8M20 4v6h-6',
  Markets:'M3 18V6m0 12h18M7 13l4-4 3 2 6-7',
  Network:'M6 7l11 4M6 17l11-5M5 9v6M8 6a3 3 0 1 1-6 0 3 3 0 1 1 6 0M8 18a3 3 0 1 1-6 0 3 3 0 1 1 6 0M22 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
  Review:'M5 4h14v16H5zM9 9h6M9 13h6M9 17h3',
  Scorecard:'M4 20V9m5 11V4m6 16v-6m5 6V7',
  Search:'M17 17l5 5M18 10a8 8 0 1 1-16 0 8 8 0 1 1 16 0',
  Area:'M2 18C7 18 7 8 11 10S17 16 22 4',
  Candles:'M6 3v4m-2 0h4v9H4zM6 16v5m11-17v8m-2 0h4v6h-4zM17 18v3',
  Arrow:'M6 18 18 6M7 6h11v11',
  Export:'M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5'
}
function Icon({name}) {
  return <svg aria-hidden="true" viewBox="0 0 24 24" className="icon"><path d={icons[name]}/></svg>
}
function Switch({options,value,change}) {
  return <div className="switch row">{Object.entries(options).map(([key,name])=>
    <button key={key} aria-label={name} title={name} aria-pressed={key===value} onClick={()=>change(key)}>
      {['Area','Candles'].includes(name)?<Icon name={name}/>:name}</button>)}</div>
}
function Spark({asset}) {
  const values=asset.bars.slice(-26).map(b=>b.close)
  const min=Math.min(...values), max=Math.max(...values)
  const d=line().x((v,i)=>2+i*2.4).y(v=>25-22*(v-min)/(max-min||1)).curve(curveMonotoneX)(values)
  return <svg className={'spark '+tone(delta(asset))} viewBox="0 0 64 28" aria-hidden="true"><path d={d} fill="none" stroke="currentColor" strokeWidth="1.6"/></svg>
}

function ClosingRange({asset}) {
  const closes=asset.bars.slice(-26).map(b=>b.close)
  const low=Math.min(...closes), high=Math.max(...closes)
  const level=high===low?50:100*(closes.at(-1)-low)/(high-low)
  return <div className="closing-range">
    <small>{closes.length}-bar closing range</small>
    <div aria-hidden="true"><i style={{left:level+'%'}}/></div>
    <small>{money(low)} <span>{money(high)}</span></small>
  </div>
}

function Watchlist({data,symbol,choose}) {
  const [group,filter]=useState('all')
  const [input,search]=useState('')
  const results=data.assets.filter(a=>(group==='all'||(group==='crypto')===(a.kind==='crypto'))&&
    (a.symbol+' '+a.name).toLowerCase().includes(input.trim().toLowerCase()))
  return <aside>
    <div className="queue">
      <h2>Watchlist <small>{results.length}</small></h2>
      <label className="search"><Icon name="Search"/><input type="search" placeholder="Find an asset" aria-label="Find an asset" value={input} onChange={e=>search(e.target.value)} onKeyDown={e=>{if(e.key==='Enter'&&results.length)choose(results[0].symbol)}}/></label>
      <Switch options={{all:'All',us:'US markets',crypto:'Crypto'}} value={group} change={filter}/>
    </div>
    <div className="instruments">
      {results.map(a=><button key={a.symbol} className="ticker" onClick={()=>choose(a.symbol)} aria-pressed={symbol===a.symbol}>
        <span><b>{a.symbol}</b><small>{a.name}</small></span><Spark asset={a}/>
        <span><b>{money(a.bars.at(-1).close)}</b><small className={tone(delta(a))}>{signed(delta(a))}</small></span>
      </button>)}
      {!results.length&&<p>No matching assets in this market.</p>}
    </div>
  </aside>
}

function Market({asset}) {
  const [span,range]=useState('3M')
  const [mode,chart]=useState('area')
  const [hover,inspect]=useState(null)
  const days=asset.kind==='crypto'?30:21
  const bars=asset.bars.slice(-({'1M':days,'3M':days*3,'6M':days*6,'1Y':asset.kind==='crypto'?365:252})[span])
  const bar=hover||bars.at(-1)
  const move=bars.at(-1).close/bars[0].close-1
  return <section className="price">
    <div className="row tools"><h2>Price history</h2><b className={tone(move)}>{signed(move)}</b>
      <div className="row push">
        <Switch value={span} options={{'1M':'1M','3M':'3M','6M':'6M','1Y':'1Y'}} change={v=>{inspect(null);range(v)}}/>
        <Switch options={{area:'Area',candles:'Candles'}} value={mode} change={chart}/>
      </div>
    </div>
    <div className="row ohlc"><span>{date(bar.date)}</span>
      {['open','high','low','close'].map(k=><span key={k}>{k[0].toUpperCase()} <b>{money(bar[k])}</b></span>)}
      <span>Vol <b>{bar.volume.toLocaleString('en-US',{notation:'compact',maximumFractionDigits:1})}</b></span></div>
    <div className="chart"><Price key={span} bars={bars} mode={mode} onHover={inspect}/></div>
  </section>
}

function Band({f}) {
  const values=f.path.flat()
  const min=Math.min(...values),max=Math.max(...values)
  const x=(_,i)=>6+278*i/(f.path.length-1)
  const y=v=>114-(v-min)*100/(max-min||1)
  const curve=i=>line().x(x).y(d=>y(d[i])).curve(curveMonotoneX)(f.path)
  const fill=area().x(x).y0(d=>y(d[0])).y1(d=>y(d[2])).curve(curveMonotoneX)(f.path)
  return <svg className="band" viewBox="0 0 370 132" role="img" aria-label="10th, 50th and 90th percentile paths from similar historical forecasts">
    <defs><linearGradient id="band"><stop stopColor="#7664ed" stopOpacity=".06"/><stop offset="1" stopColor="#956aff" stopOpacity=".3"/></linearGradient></defs>
    <path d={fill} fill="url(#band)"/>
    <path d={`M6 ${y(0)}H284`} stroke="#737e98" strokeDasharray="3 6"/>
    {[0,1,2].map(i=><g key={i}>
      <path d={curve(i)} fill="none" stroke={i===1?'#c2a5ff':'#8b74f6'} strokeWidth={i===1?2.3:1.2} strokeDasharray={i===1?'':'4 4'}/>
      <circle cx={284} cy={y(f.path.at(-1)[i])} r={3} fill="#cebcff"/>
      <text x="366" y={i===1?Math.max(39,Math.min(96,y(f.median)+4)):y(f.path.at(-1)[i])+4} textAnchor="end" fontSize="12" fill={i===1?'white':'#b9aeec'}>{signed(f.path.at(-1)[i])}</text>
    </g>)}
    <circle cx="6" cy={y(0)} r="4" fill="#c0aeff"/>
  </svg>
}

function Forecast({f,h,go,verdict}) {
  return <section className="forecast">
    <div className="row"><h2>Direction forecast</h2><span className="pill push">{h} {h==='1'?'bar':'bars'}</span></div>
    <div className="row odds"><strong>{pct(f.prob)}</strong><div>Chance of a rise<small>Baseline {pct(f.base)}</small></div></div>
    <Band f={f}/>
    <small>Middle 80% and median of {f.neighbors} similar historical outcomes.</small>
    <div className="row rule"><span>{verdict==='Withhold'?'View withheld':verdict}</span>
      <button className="link push" onClick={()=>go('Review')}>Inspect evidence <Icon name="Arrow"/></button></div>
  </section>
}

function Review({asset,f,report,run,busy,stale}) {
  return <>
    <section>
      <div className="row"><h2>Research review</h2><span className="pill">{report.route}</span>
        <button className="primary push" onClick={run} disabled={!!busy||stale}>{busy==='review'?'Reviewing…':'Run local Qwen'}</button></div>
      <p>The two analysts select from checked facts. Qwen can rerank those facts locally. A separate risk rule decides whether the historical record supports a direction.</p>
      <div className="split">
        {['bull','bear'].map(side=><div key={side}>
          <h3 className={side==='bull'?'up':'down'}>{side==='bull'?'Bull':'Bear'} case</h3>
          {report[side].map(item=><div key={item.text} className="fact">{item.text}<small>{item.source}</small></div>)}
          {!report[side].length&&<p>No supporting observations.</p>}
        </div>)}
      </div>
      <div className="decision"><h3>Risk review · {stale?'Withhold':report.verdict}</h3><p>{stale?'Data is stale. Refresh the study first.':report.reason}</p></div>
      {asset.sec&&<div className="row filing"><span>SEC 10-K · Annual net income</span><b>{money(asset.sec.value)}</b>
        <small>Prior {money(asset.sec.prior)}</small><a className="push" href={asset.sec.url} target="_blank" rel="noreferrer">Filing · {date(asset.sec.filed)}</a></div>}
      {asset.kind==='stock'&&!asset.sec&&<p>Comparable annual filing unavailable.</p>}
    </section>
    <div className="split">
      <section><h2>Model contributions</h2>
        <p>Positive values raise the estimated log-odds of a rise.</p>
        {f.features.map(v=><div className="row impact" key={v.name}><span>{v.name}</span><small>{signed(v.value)}</small>
          <b className={'push '+tone(v.impact)}>{v.impact.toFixed(3)}</b></div>)}
        <small>Intercept {f.intercept.toFixed(3)} · {f.training} mature training outcomes</small>
      </section>
      <section><h2>Run trace</h2>
        {report.trace.map(t=><div key={t.name} className="trace"><div className="row"><b>{t.name}</b><small className="push">{t.ms} ms</small></div><p>{t.detail}</p></div>)}
      </section>
    </div>
  </>
}

function Scores({f,data,focus}) {
  const [page,set]=useState(0)
  const rows=f.history.slice().reverse().slice(page*10,page*10+10)
  const edge=f.baseBrier-f.brier
  const results=data.assets.flatMap(a=>Object.values(a.forecasts))
  const wins=results.filter(v=>v.brier<v.baseBrier).length
  return <>
    <section>
      <div className="row"><h2>Walk-forward validation</h2><span className="pill push">All markets · {wins} of {results.length} beat baseline</span></div>
      <div className="metrics">{[['Model Brier',f.brier.toFixed(4)],['Baseline Brier',f.baseBrier.toFixed(4)],['Direction accuracy',pct(f.hit)],['Settled forecasts',f.n]].map(([k,v])=>
        <div key={k}><small>{k}</small><strong>{v}</strong></div>)}</div>
      <p>{edge>0?'The model had lower probability error.':'The model did not beat the baseline.'} Lower Brier scores mean smaller squared probability errors. The baseline uses the fraction of past positive outcomes available at each forecast date. Outcomes can overlap.</p>
      <div className="row"><small>Earlier trials</small><small className="push">Latest settled</small></div>
      <div className="strip">{f.history.map(row=><i key={row.date} title={row.date} className={(row.prob>=.5)===(row.actual>0)?'good':'bad'}/>)}</div>
      <small>Direction at a 50% threshold · <span className="up">Correct</span> / <span className="down">Incorrect</span> · No trading returns assumed</small>
      <details className="matrix"><summary>Compare all asset and horizon scores</summary>
        <p>Baseline error minus model error. Positive values favor the model. Select a score to inspect it. These comparisons share observations and can favor a model by chance.</p>
        <div className="scroll"><table><thead><tr><th>Market</th><th>1 bar</th><th>5 bars</th><th>20 bars</th></tr></thead>
        <tbody>{data.assets.map(a=><tr key={a.symbol}><td>{a.symbol}</td>{['1','5','20'].map(k=>{
          const v=a.forecasts[k],diff=v.baseBrier-v.brier
          return <td key={k}><button className={tone(diff)} aria-label={a.symbol+' '+k+' bar score'} onClick={()=>focus(a.symbol,k)}>{diff>0?'+':''}{diff.toFixed(4)}</button></td>
        })}</tr>)}</tbody></table></div>
      </details>
    </section>
    <section><div className="row"><h2>Prediction ledger</h2>
      <button className="push" disabled={page===0} onClick={()=>set(page-1)}>Newer</button>
      <button disabled={(page+1)*10>=f.n} onClick={()=>set(page+1)}>Older</button></div>
      <div className="scroll"><table><thead><tr>{['Forecast date','Settled','Model up','Base up','Return','Direction'].map(x=><th key={x}>{x}</th>)}</tr></thead>
      <tbody>{rows.map(row=><tr key={row.date}>
        <td>{row.date}</td><td>{row.end}</td><td>{pct(row.prob)}</td><td>{pct(row.base)}</td><td className={tone(row.actual)}>{signed(row.actual)}</td><td>{(row.prob>=.5)===(row.actual>0)?'Correct':'Miss'}</td>
      </tr>)}</tbody></table></div>
    </section>
  </>
}

async function request(route,body) {
  const response=await fetch('/api/'+route,body&&{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})
  const result=await response.json()
  if(!response.ok)throw new Error(result.error||'Could not load the study')
  return result
}

function App(){
  const [data,store]=useState(null)
  const [symbol,choose]=useState('AAPL')
  const [view,go]=useState('Markets')
  const [h,horizon]=useState('5')
  const [reviews,save]=useState({})
  const [lab,reportLab]=useState(null)
  const [scope,setScope]=useState('all')
  const [busy,work]=useState('')
  const [error,warn]=useState('')
  const [now,time]=useState(Date.now)
  const key=symbol+h
  async function operate(route){
    work(route);warn('')
    try {
      if(route==='comparison'||route==='train'){
        const result=await request('comparison',route==='train'?{recorded:data.recorded}:undefined)
        if(result.recorded!==data.recorded)throw new Error('The market snapshot changed. Reload this page.')
        reportLab(result)
      } else if(route==='review'){
        const result=await request(route,{symbol,horizon:h,recorded:data.recorded})
        save(prev=>({...prev,[key]:result}))
      } else {
        const snapshot=await request(route,route==='refresh'?{}:undefined)
        store(snapshot);save({});reportLab(null);time(Date.now())
      }
    }catch(e){warn(e.message)}
    finally{work('')}
  }
  useEffect(()=>{
    operate('study')
    const id=setInterval(()=>time(Date.now()),60000)
    return ()=>clearInterval(id)
  },[])
  const isLab=view==='Model lab'
  useEffect(()=>{
    if((view==='Markets'||isLab)&&data&&!lab&&!busy&&!error)operate('comparison')
  },[view,data,lab,busy,error])
  if(!data)return <div className="loading">{error||'Reading the local study…'} {error&&<button onClick={()=>operate('study')}>Retry</button>}</div>
  const a=data.assets.find(item=>item.symbol===symbol)
  const bar=a.bars.at(-1),f=a.forecasts[h],report=reviews[key]||f.review
  const age=Math.floor(now/86400000)-Date.parse(bar.date)/86400000
  const stale=age<0||age>(a.kind==='crypto'?1:4)
  const verdict=stale?'Withhold':report.verdict
  const run=lab?.runs.find(r=>r.symbol===symbol&&r.horizon===+h)
  const crypto=a.kind==='crypto'
  function download(){
    const link=document.createElement('a')
    link.download=isLab?'QuantLab-comparison.json':symbol+'-'+h+'-'+bar.date+'.json'
    const payload=isLab?lab:{symbol,recorded:data.recorded,asOf:bar.date,horizon:+h,stale,
      researchOnly:true,source:crypto?'Coinbase Exchange':'Yahoo Finance',sec:a.sec,forecast:{...f,review:report},verdict}
    link.href=URL.createObjectURL(new Blob([JSON.stringify(payload)],{type:'application/json'}))
    link.click()
    setTimeout(()=>URL.revokeObjectURL(link.href),1000)
  }
  return <>
    <header><div className="row top">
      <div className="brand row"><img width="32" alt="" src="/icon.svg"/>QuantLab</div>
      <nav className="row">{['Markets','Network','Review','Scorecard','Model lab'].map(page=><button key={page} aria-pressed={page===view} onClick={()=>go(page)}><Icon name={page}/>{page}</button>)}</nav>
      <div className="push row"><button disabled={!!busy} title="Fetch fixed symbols and refit the local study" onClick={()=>operate('refresh')}><Icon name="Refresh"/>{busy==='refresh'?'Refreshing…':'Refresh'}</button>
        <button title={isLab?'Export comparison JSON':'Export research JSON'} aria-label={isLab?'Export comparison JSON':'Export research JSON'} disabled={isLab&&!lab?.runs.length} onClick={download}><Icon name="Export"/></button></div>
    </div></header>
    <div className="layout">
      <Watchlist data={data} symbol={symbol} choose={s=>{choose(s);if(isLab)setScope('asset')}}/>
      <main>
        {error&&<div role="alert">{error} {isLab&&!lab&&<button onClick={()=>operate('comparison')}>Reload comparison</button>}</div>}
        {busy==='train'&&<div role="status">Training all 66 comparisons locally. This takes about a minute. You can explore the previous results while it runs.</div>}
        {busy==='refresh'&&<div role="status">Retrieving daily bars and refitting 66 models. The previous study remains available.</div>}
        {stale&&<div role="alert">Stale close. Refresh before relying on this historical estimate.</div>}
        <div className="row title">
          <div><div className="row"><h1>{symbol}{crypto?'/USD':''}</h1><span>{a.name}</span><small className="pill">{kinds[a.kind]}</small></div>
            <div className="row quote"><strong>{money(bar.close)}</strong><b className={tone(delta(a))}>{signed(delta(a))}</b><small>1 day</small></div></div>
          <ClosingRange asset={a}/>
          <div className="push horizon"><small>Forecast horizon · {crypto?'UTC days':'US sessions'}</small><Switch options={{'1':'1 bar','5':'5 bars','20':'20 bars'}} value={h} change={k=>{horizon(k);if(isLab&&scope==='all')setScope('period')}}/></div>
        </div>
        <div className="row meta"><span>Daily close · {date(bar.date)}</span><span>{crypto?'Coinbase Exchange':'Yahoo Finance'} · USD</span><small className="push">Research only</small></div>
        {isLab&&<Lab report={lab} symbol={symbol} h={h} scope={scope} setScope={setScope} busy={busy} train={()=>operate('train')}/>}
        {view==='Markets'&&<>
          {run?<Dispersion key={symbol+h+data.recorded} run={run} asset={a} open={()=>{setScope('asset');go('Model lab')}}/>:
            lab&&<section>No model comparison matches this snapshot. <button onClick={()=>go('Model lab')}>Open model lab</button></section>}
          <Market key={symbol+data.recorded} asset={a}/>
          <div className="split panels">
            <Forecast f={f} h={h} go={go} verdict={verdict}/>
            <section><div className="row"><h2>Market network</h2>
              <button className="link push" onClick={()=>go('Network')}>Explore <Icon name="Arrow"/></button></div>
              <Network mini data={data} asset={a} choose={s=>{choose(s);go('Network')}}/>
              <small>{data.assets.length} assets · 60 aligned return periods · |r| ≥ 0.33</small>
            </section>
          </div>
        </>}
        {view==='Network'&&<section><div className="row"><h2>Market network</h2><span className="pill">Correlation</span></div><Network data={data} asset={a} choose={choose}/></section>}
        {view==='Review'&&<Review asset={a} f={f} report={report} busy={busy} stale={stale} run={()=>operate('review')}/>}
        {view==='Scorecard'&&<Scores key={key+data.recorded} f={f} data={data} focus={(s,k)=>{choose(s);horizon(k);window.scrollTo(0,0)}}/>}
        <footer>Updated {new Date(data.recorded).toLocaleString('en-US',{timeZone:'UTC'})} UTC · Daily snapshots · No order execution
          {data.warnings.map(w=><p key={w}>{w}</p>)}
          <details><summary>Data and model limits</summary><p>US charts show closing prices and use adjusted closes for return estimates. Crypto uses Coinbase daily closes. Market hours, weekends and calendars differ. A 1M chart uses 21 US or 30 crypto bars. The classifier learns from six price features. Bands describe historical outcomes with similar model scores. They are not calibrated price targets. The risk rule can withhold a view even when the model probability is high. Returns exclude trading costs and taxes.</p></details>
        </footer>
      </main>
    </div>
  </>
}
createRoot(document.getElementById('root')).render(<App/>)
