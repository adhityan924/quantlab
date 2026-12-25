import {useState} from 'react'
import {line} from 'd3-shape'
import './lab.css'

export const models={
  daily:['Daily logistic','#83abff','The existing six-feature model refits after each close. All gains below use this forecast as the reference.'],
  matched:['Window logistic','#7397d6','Logistic regression with the same 12 × 6 input window and training schedule as the challengers.'],
  xgb:['XGBoost','#ffb467','40 boosted trees with a maximum depth of 3 look for nonlinear effects and interactions across 72 lagged measurements.'],
  lstm:['LSTM','#48ddb4','A 16-unit recurrent memory reads the window in order. The last state feeds a probability head. Two seeds are averaged.'],
  transformer:['Transformer','#c6d4ec','A four-head attention layer reads 12 historical time steps with learned positions. Two seeds are averaged.'],
  blend:['Validation blend','#56ceef','The mean of XGBoost, LSTM and Transformer is shrunk toward past up frequency. Each series has one weight learned on 120 earlier outcomes.'],
  base:['Up frequency','#9aaac1','A simple baseline. It counts rises among all settled training outcomes available at the forecast close.'],
  even:['Fixed 50%','#8c99ae','A constant forecast added as a sanity check after the first comparison. It makes no directional distinction.']
}
const fmt=n=>n.toFixed(5)
const signed=n=>(n>0?'+':'')+fmt(n)
const pct=n=>(n*100).toFixed(1)+'%'
const rankClass=n=>n>0?'up':n<0?'down':''
const bars=h=>h+' '+(+h===1?'bar':'bars')

function Calibration({score,color}){
  const [focus,set]=useState(null)
  const points=score.calibration
  const point=focus||points.reduce((a,b)=>a.n>b.n?a:b)
  const x=n=>32+n*264, y=n=>150-n*136
  return <div className="cal">
    <h3>Calibration</h3>
    <small>Predicted rise vs observed rise</small>
    <svg viewBox="0 0 320 178" role="img" aria-label="Observed rise rate in each probability range">
      {[0,.25,.5,.75,1].map(n=><g key={n}>
        <path d={`M32 ${y(n)}H296M${x(n)} 14V150`} stroke="#263043"/>
        <text x={x(n)} y="168" textAnchor="middle">{100*n}%</text>
        <text x="27" y={y(n)+3} textAnchor="end">{100*n}%</text>
      </g>)}
      <path d="M32 150L296 14" stroke="#94a6bf" strokeDasharray="4 4"/>
      <path d={line().x(p=>x(p.pred)).y(p=>y(p.actual))(points)} stroke={color} strokeWidth="2" fill="none"/>
      {points.map(p=><circle key={p.pred} cx={x(p.pred)} cy={y(p.actual)} r={3+Math.sqrt(p.n/score.calibration.reduce((s,d)=>s+d.n,0))*7}
        fill={color} stroke="#10141d" strokeWidth="1.4" onPointerEnter={()=>set(p)} onPointerLeave={()=>set(null)}>
        <title>{pct(p.pred)} predicted · {pct(p.actual)} observed · {p.n} outcomes</title>
      </circle>)}
    </svg>
    <small>{pct(point.pred)} predicted · {pct(point.actual)} observed · n = {point.n.toLocaleString()}</small>
  </div>
}

function Ledger({run,model}) {
  const rows=run.rows
  const [index,move]=useState(rows.length-1)
  const row=rows[index]
  const x=i=>8+i*704/(rows.length-1)
  const y=p=>168-p*156
  return <section className="ledger">
    <div className="row"><h2>{run.symbol} · {bars(run.horizon)} · Forecast replay</h2><small className="push">{rows.length} settled origins</small></div>
    <div className="row legend">
      <b>{row.date}</b><b style={{color:models[model][1]}}>{models[model][0]} {pct(row[model])}</b>
      <span>Daily logistic {pct(row.daily)}</span><span className="push">Settled {row.end} · <b className={rankClass(row.actual)}>{pct(row.actual)}</b></span>
    </div>
    <div className="replay">
      <svg viewBox="0 0 720 189" preserveAspectRatio="none" aria-hidden="true">
        {[0,60,120,180].map((i,j)=><rect key={i} x={x(i)} width="176" y="6" height="165" fill={j%2?'#121a28':'#0e1520'}/>)}
        <path d="M8 90H712" stroke="#59637d" strokeDasharray="3 5"/>
        {['daily',model].map((k,i)=><path key={i} d={line().x((_,n)=>x(n)).y(r=>y(r[k]))(rows)}
          stroke={i?models[k][1]:'#8499ba'} opacity={i?1:.6} fill="none" strokeWidth={i?1.7:1.2}/>)}
        {rows.map((r,i)=><rect key={r.date} x={x(i)-1.4} y="175" width="2.7" height="7" fill={r.actual>0?'#38d9ad':'#ff8192'}/>)}
        <path d={`M${x(index)} 6V184`} stroke="#ebf3ff"/>
        <circle cx={x(index)} cy={y(row[model])} r="4" fill="white"/>
      </svg>
      <input type="range" aria-label="Inspect forecast date" min="0" max={rows.length-1} value={index} onChange={e=>move(+e.target.value)} aria-valuetext={row.date}/>
    </div>
    <div className="row"><small>{rows[0].date}</small><small className="push">Midline 50% · Outcomes <span className="up">Rise</span> / <span className="down">Flat or down</span></small><small className="push">{rows.at(-1).date}</small></div>
    <details><summary>Inspect training cutoffs and validation weight</summary>
      <p>The advanced models receive {pct(run.alpha)} of this blend. Up frequency supplies the rest. The last validation outcome settled on {run.validation.at(-1).end}. Latest estimates have no settled outcome.</p>
      <div className="scroll"><table><thead><tr>{['Split','Rows fit','Latest label','First forecast','Last forecast'].map(t=><th key={t}>{t}</th>)}</tr></thead>
        <tbody>{run.folds.map(d=><tr key={d.start}><td>{d.split}</td><td>{d.train}</td><td>{d.lastLabel}</td><td>{d.start}</td><td>{d.end}</td></tr>)}</tbody>
      </table></div>
    </details>
  </section>
}

export default function Lab({report,symbol,h,scope,setScope,busy,train}){
  const [model,select]=useState('lstm')
  const run=report?.runs.find(r=>r.symbol===symbol&&r.horizon===+h)
  if(!run)return <section><h2>Model lab</h2><p>{!report?'Reading saved results…':'No comparison matches this market snapshot. Train locally to evaluate all 22 instruments.'}</p>
    {report&&<button disabled={!!busy} onClick={train}>Train comparison</button>}</section>
  const {scores,n,markets}=scope==='asset'?run.summary:report.summary[scope==='all'?'all':h]
  const order=Object.keys(scores).sort((a,b)=>scores[a].brier-scores[b].brier)
  const [name,color,description]=models[model]
  const score=scores[model]
  const max=Math.max(...Object.values(scores).flatMap(s=>s.interval.map(Math.abs)),.0001)
  const offset=d=>50+d/max*47
  return <div className="lab">
    <section className="board">
      <div className="row">
        <div><h2>Model comparison</h2><small>{n.toLocaleString()} paired forecasts · {markets} asset–horizon {markets===1?'pair':'pairs'}</small></div>
        <div className="switch push row">{Object.entries({all:'All horizons',period:'All markets · '+bars(h),asset:symbol+' · '+bars(h)}).map(([k,label])=>
          <button key={k} aria-pressed={scope===k} onClick={()=>setScope(k)}>{label}</button>)}</div>
      </div>
      <div className="scroll"><table><thead><tr>
        <th>Model</th><th>Brier ↓</th><th>Log loss ↓</th><th>Accuracy</th>
        <th>Gain vs daily</th><th className="forest">95% block interval</th><th>{scope==='asset'?'Latest up':'Wins'}</th>
      </tr></thead><tbody>{order.map(k=>{
        const s=scores[k], [lo,hi]=s.interval, c=models[k][1]
        return <tr key={k} className={model===k?'chosen':''} onClick={()=>select(k)}>
          <td><button aria-pressed={model===k} onClick={()=>select(k)}><i style={{background:c}}/>{models[k][0]}</button></td>
          <td>{fmt(s.brier)}</td><td>{fmt(s.logLoss)}</td><td>{pct(s.hit)}</td>
          <td className={rankClass(s.gain)}>{k==='daily'?'Reference':signed(s.gain)}</td>
          <td className="forest"><div className="whisker" title={signed(lo)+' to '+signed(hi)}>
            <i style={{left:offset(lo)+'%',width:(offset(hi)-offset(lo))+'%',background:c}}/>
            <b style={{left:offset(s.gain)+'%',background:c}}/>
          </div></td>
          <td>{scope==='asset'?pct(run.latest[k]):k==='daily'?'–':s.wins+'/'+markets}</td>
        </tr>
      })}</tbody></table></div>
      <div className="row caption"><small>Lower Brier is better. Positive gain means less error than daily logistic.</small><small className="push">Select a model to inspect</small></div>
    </section>
    <div className="split lab-detail">
      <section>
        <div className="row"><h2 style={{color}}>{name}</h2><span className="pill push">4 test blocks</span></div>
        <p>{description}</p>
        <div className="folds">{score.folds.map((v,i)=><div key={i}><small>Block {i+1}</small><b className={rankClass(v)}>{signed(v)}</b></div>)}</div>
        <p>95% interval for the gain <b>{signed(score.interval[0])} to {signed(score.interval[1])}</b>. {model==='daily'?'This is the reference.':score.interval[0]<=0&&score.interval[1]>=0?'No clear separation from daily logistic.':'Descriptive comparison only.'}</p>
        {score.seedGap!==undefined&&<small>Mean difference between seeds {pct(score.seedGap)} of probability scale</small>}
      </section>
      <section><Calibration key={model+scope+symbol+h} score={score} color={color}/></section>
    </div>
    <Ledger key={symbol+h} run={run} model={model}/>
    <section className="row rerun"><div><h3>Run record · {report.seconds.toFixed(1)} s</h3>
      <small>PyTorch {report.torch} · XGBoost {report.xgboost} · Seeds {report.seeds.join(' and ')} · {report.epochs} epochs</small></div>
      <button className="push" disabled={!!busy} onClick={train}>Train comparison</button>
      <details><summary>How to read this comparison</summary>
        <p>Four candidates use the same trailing 12 × 6 features, refitting every 60 origins. Daily logistic and historical frequency update at every close. The blend uses only earlier validation results. The fixed 50% control was added after the first run. Its accuracy treats a tie as a rise.</p>
        <p>Wins count asset and horizon pairs with lower Brier error than daily logistic. Intervals resample 40-day calendar blocks 1,000 times across assets together. Outcomes overlap. Results describe this snapshot and cannot establish future profit. Experimental estimates never change the active forecast.</p>
      </details>
    </section>
  </div>
}
