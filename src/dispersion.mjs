export const series=['daily','lstm','transformer','xgb']

export function spread(row){
  const probs=series.map(key=>row[key])
  return Math.max(...probs)-Math.min(...probs)
}

export function widest(rows){
  return rows.reduce((best,row,i)=>spread(row)>spread(rows[best])?i:best,0)
}

export function conditions(bars){
  if(bars.length<273)return null
  const prices=bars.slice(-273).map(b=>b.adj??b.close)
  const returns=prices.slice(1).map((value,i)=>Math.log(value/prices[i]))
  const rolling=returns.slice(19).map((_,i)=>{
    const sample=returns.slice(i,i+20)
    const mean=sample.reduce((a,b)=>a+b,0)/20
    return Math.sqrt(sample.reduce((sum,v)=>sum+(v-mean)**2,0)/19)
  })
  const last=rolling.pop()
  const percentile=rolling.filter(value=>value<last).length/rolling.length
  return {daily:last,percentile,level:percentile>=.75?'Elevated':percentile<.25?'Low':'Typical'}
}
