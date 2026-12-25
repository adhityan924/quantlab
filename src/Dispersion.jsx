import {useState} from 'react'
import {models} from './Lab.jsx'
import {series,spread,widest,conditions} from './dispersion.mjs'
import './dispersion.css'

const percent=value=>(value*100).toFixed(1)+'%'
const points=value=>(value*100).toFixed(1)+' pp'
const x=(i,n)=>8+i*717/(n-1)
const y=(p,b)=>b-(p-.5)*148

function Ribbons({rows,index,select,focus}){
  const n=rows.length
  const hover=e=>{
    const r=e.currentTarget.getBoundingClientRect()
    const ratio=((e.clientX-r.left)/r.width*734-8)/717
    select(Math.max(0,Math.min(n-1,Math.round(ratio*(n-1)))))
  }
  return <svg className="ribbons" data-focus={focus||undefined} viewBox="0 0 734 338" preserveAspectRatio="none" aria-hidden="true"
    onPointerMove={e=>{if(e.pointerType==='mouse')hover(e)}} onClick={hover}>
    {series.map((key,j)=>{
      const b=78+j*54,color=models[key][1]
      const line=rows.map((row,i)=>x(i,n).toFixed(2)+' '+y(row[key],b).toFixed(2)).join('L')
      const at=rows[index]
      const offset=focus?(key===focus?159-b:j<series.indexOf(focus)?-60:60):0
      return <g key={key} opacity={!focus||key===focus?1:.13} className="layer" style={{transform:'translateY('+offset+'px)'}}>
        <defs><linearGradient id={key+'-fade'} x1="0" x2="0" y1={b-74} y2={b+74} gradientUnits="userSpaceOnUse">
          <stop stopColor={color} stopOpacity=".65"/><stop offset=".6" stopColor={color} stopOpacity=".36"/><stop offset="1" stopColor={color} stopOpacity="0"/>
        </linearGradient></defs>
        <path d={`M8 ${b}H725`} stroke={color} strokeDasharray="3 5" opacity=".59"/>
        <path d={`M${line}L725 ${b+74}H8Z`} fill={`url(#${key}-fade)`}/>
        <path d={rows.map((r,i)=>`M${x(i,n)} ${y(r[key],b)}V${b+74}`).join('')} stroke={color} strokeOpacity=".13" strokeWidth=".85"/>
        <path className="crest" style={{color}} d={'M'+line} fill="none" stroke={color} strokeWidth="1.8"/>
        {at&&<circle cx={x(index,n)} cy={y(at[key],b)} r="5" stroke={color} strokeWidth="3" fill="#fff"/>}
      </g>
    })}
    {rows[index]&&<path d={`M${x(index,n)} 0V322`} stroke="white" opacity=".6"/>}
    {rows.map((r,i)=><rect key={r.date} x={x(i,n)-1.1} width="2.25" y="322" height="11" fill={r.actual>0?'#56eaba':'#fb788c'}/>)}
  </svg>
}

export default function Dispersion({run,asset,open}){
  const {rows,latest}=run
  const [index,select]=useState(rows.length)
  const [focus,pin]=useState(null)
  const row=rows[index]||latest
  const settled=index<rows.length
  const regime=conditions(asset.bars)
  return <section className="dispersion">
    <div className="row">
      <div><h2>Model disagreement</h2><small>{rows.length} settled forecasts · {run.horizon} {run.horizon===1?'bar':'bars'} ahead</small></div>
      <div className="row push"><button aria-description={`Largest difference in ${rows.length} settled forecasts`} onClick={()=>select(widest(rows))}>Widest split</button>
        <button aria-pressed={!settled} onClick={()=>select(rows.length)}>Latest</button></div>
    </div>
    <div className="tape">
      <div className="canvas">
        <Ribbons rows={rows} index={index} select={select} focus={focus}/>
        <div className="row scale"><span>{rows[0].date}</span><span>Dashed lines · 50% rise probability</span><span>{rows.at(-1).date}</span></div>
        <input aria-label="Compare settled forecasts" aria-valuetext={settled?row.date:'Latest estimate'} type="range" min={0} max={rows.length} value={index} onChange={e=>select(+e.target.value)}/>
        <div className="row axis"><small>Outcome strip</small><span className="up">Rise</span><span className="down">Flat or down</span>
          <button className="link push" onClick={open}>Full model study</button>
        </div>
      </div>
      <div className="readout">
        <small>{settled?'Forecast':'Latest'} · {row.date}</small>
        <div className="spread">{points(spread(row))}</div>
        <small>Highest minus lowest rise probability</small>
        <div className="voices">{series.map(key=><button key={key} aria-pressed={focus===key} style={{'--voice':models[key][1]}}
          onClick={()=>pin(focus===key?null:key)}>
          <i/>{models[key][0]}<b>{percent(row[key])}</b>
        </button>)}</div>
        {settled?<p>Settled {row.end} <b className={row.actual>0?'up':'down'}>{row.actual>0?'+':''}{(100*row.actual).toFixed(2)}%</b></p>:
          <p>Unsettled estimate. Only completed outcomes appear in the chart.</p>}
      </div>
    </div>
    {regime&&<details><summary>Latest volatility · {regime.level} · {percent(regime.daily)} daily</summary>
      <p>Standard deviation of the latest 20 daily log returns. {percent(regime.percentile)} of 252 preceding rolling windows had lower volatility. Below 25% is low, 75% and above is elevated. This describes the latest close only.</p>
    </details>}
    <small>Select a model to center its trace. Dashed lines mark 50%. The spread in percentage points (pp) measures disagreement. It gives no confidence guarantee.</small>
  </section>
}
