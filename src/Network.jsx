import {useState} from 'react'

const ink = {stock:'#77a9ff',etf:'#67dfce',crypto:'#b994ff'}

function points(assets,angle) {
  const counts={stock:0,etf:0,crypto:0}
  const nodes={}
  for(const a of assets) {
    const i=counts[a.kind]++, coin=a.kind==='crypto', fund=a.kind==='etf'
    const count=coin?8:12
    const t=i*Math.PI*2/count + angle
    const r=coin ? (i%2 ? 119:167) : (i%2 ? 105:184)
    const z=fund ? 0 : Math.cos(t*2+(.6*i))
    const x=fund ? 427 : (coin?646:202)+r*.91*Math.cos(t)
    const y=fund ? 122+i*180 : 212+r*.96*Math.sin(t)+z*12
    nodes[a.symbol]={...a,x,y,z}
  }
  return nodes
}

export default function Network({data,asset,choose,mini=false}) {
  const [angle,rotate]=useState(0)
  const [threshold,limit]=useState(.33)
  const [hover,preview]=useState(null)
  const [pair,compare]=useState('')
  const nodes=points(data.assets,angle)
  const links=data.links.filter(l=>Math.abs(l.r)>=threshold)
  const key=hover||asset.symbol
  const incident=l=>l.a===key||l.b===key
  const other=l=>l.a===key?l.b:l.a
  const near=links.filter(incident).sort((a,b)=>Math.abs(b.r)-Math.abs(a.r))
  const selected=pair&&pair!==asset.symbol?pair:(asset.symbol==='BTC'?'ETH':'BTC')
  const comparison=data.links.find(l=>[l.a,l.b].includes(asset.symbol)&&[l.a,l.b].includes(selected))
  return <>
    {!mini&&<div className="row controls">
      <label>Minimum |r| <b>{threshold.toFixed(2)}</b>
        <input type="range" min="0" max="0.9" step="0.01" value={threshold} onChange={e=>limit(+e.target.value)}/></label>
      <label>Rotate <input type="range" min="0" max="6.28" step=".05" value={angle} onChange={e=>rotate(+e.target.value)}/></label>
      <small className="push">{links.length} of {data.links.length} links</small>
    </div>}
    <div className={'space '+(mini?'mini':'')}>
      <svg viewBox="0 0 840 445" role="group" aria-label="60-period correlation network">
        <defs>
          <radialGradient id="blueCloud"><stop stopColor="#3375ed" stopOpacity=".16"/><stop offset="1" stopColor="#357aff" stopOpacity="0"/></radialGradient>
          <radialGradient id="violetCloud"><stop stopColor="#9465ff" stopOpacity=".16"/><stop offset="1" stopColor="#955cff" stopOpacity="0"/></radialGradient>
          <pattern id="stars" width="21" height="21" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r=".8" fill="#8297c5" opacity=".23"/></pattern>
        </defs>
        <rect width="840" height="445" fill="url(#stars)"/>
        {[220,636].map((x,i)=><g key={x}><circle cx={x} cy="220" r="245" fill={i?'url(#violetCloud)':'url(#blueCloud)'}/>
          <ellipse cx={x} cy="220" rx={i?166:185} ry={i?158:186} stroke="#566988" opacity=".32" strokeDasharray="3 6" fill="none"/></g>)}
        {links.map(l=>{
          const a=nodes[l.a], b=nodes[l.b], focus=incident(l), strength=Math.abs(l.r)
          return <path key={l.a+l.b} d={`M${a.x} ${a.y} Q${(a.x+b.x)/2+(b.y-a.y)*.14} ${(a.y+b.y)/2+(a.x-b.x)*.14} ${b.x} ${b.y}`}
            fill="none" stroke={l.r<0?'#fa798b':focus?'#84ddff':ink[b.kind]} strokeOpacity={focus?.9:.15+strength*.3}
            strokeWidth={(focus?2.8:1.1)*strength+.4} strokeDasharray={l.r<0?'5 4':'none'}/>
        })}
        {Object.values(nodes).map(p=>{
          const active=p.symbol===key, color=ink[p.kind], r=active?16:9+p.z*2
          return <g key={p.symbol} transform={`translate(${p.x} ${p.y})`} onMouseEnter={()=>preview(p.symbol)} onMouseLeave={()=>preview(null)}
            role="button" tabIndex={mini?-1:0} aria-label={'Inspect '+p.symbol}
            onClick={()=>{preview(null);choose(p.symbol)}} onKeyDown={e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();choose(p.symbol)}}}>
            <circle r={r+12} fill={color} opacity={active?.25:.09}/>
            <circle r={r+5} fill="#0c1423" stroke={color} strokeOpacity={active?1:.48}/>
            <circle r={r} fill={color}/><circle r={r*.52} fill="white" opacity=".68"/>
            <text x="0" y={r+22} fill={active?'white':color} stroke="#0c111b" strokeWidth="5" paintOrder="stroke" fontSize={mini?21:15} fontWeight="600" textAnchor="middle">{p.symbol}</text>
          </g>
        })}
      </svg>
    </div>
    {!mini&&<>
      <div className="row key"><span className="blue">US stocks</span><span className="up">ETFs</span><span className="violet">Coinbase</span><small className="push">Solid positive · Dashed negative</small></div>
      <div className="connections">
        <div className="row pair">
          <b>{asset.symbol} vs</b>
          <select aria-label="Compare correlation" value={selected} onChange={e=>compare(e.target.value)}>
            {data.assets.filter(a=>a.symbol!==asset.symbol).map(a=><option key={a.symbol}>{a.symbol}</option>)}
          </select>
          <b className={comparison.r>=0?'up':'down'}>{comparison.r>0?'+':''}{comparison.r.toFixed(3)}</b>
          <small>{comparison.start} to {comparison.end}</small>
          {Math.abs(comparison.r)<threshold&&<small>Below visible threshold</small>}
        </div>
        <h3>{key} · strongest links</h3>
        <div className="row">{near.slice(0,5).map(l=><button key={other(l)} onClick={()=>choose(other(l))}>{other(l)} <b className={l.r>=0?'up':'down'}>{l.r>=0?'+':''}{l.r.toFixed(2)}</b></button>)}
          {!near.length&&<p>No links at this threshold. Lower the minimum to show more.</p>}</div>
        <p>Pearson correlation of adjusted returns over 60 shared intervals. Dates align by calendar day, but US and crypto close times differ. Position groups assets by market. Only links encode correlation.</p>
      </div>
    </>}
  </>
}
