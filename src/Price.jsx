import { useLayoutEffect, useRef, useState } from "react"
import { scaleLinear } from "d3-scale"
import { Area, Candlestick } from "../vendor/bklit.jsx"

const up = "#38d9ad"
const down = "#ff7384"
const blue = "#659aff"
const ink = "#10141d"
const grid = "#242b39"
const muted = "#929eb2"
const dateOptions = { month: "short", day: "numeric", timeZone: "UTC" }
const shortDate = new Intl.DateTimeFormat("en-US", dateOptions)
const fullDate = new Intl.DateTimeFormat("en-US", { ...dateOptions, year: "numeric" })
const clamp = (n, min, max) => Math.max(min, Math.min(n, max))

export default function Price({ bars, mode, onHover }) {
  const host = useRef(null)
  const [size, setSize] = useState({ width: 0, height: 0 })
  const [cursor, setCursor] = useState(null)

  useLayoutEffect(() => {
    const observer = new ResizeObserver(([entry]) => setSize(entry.contentRect))
    observer.observe(host.current)
    return () => observer.disconnect()
  }, [])

  if (!bars.length) return <div ref={host} style={{ width: '100%', height: '100%' }}>No price history available.</div>

  const { width, height } = size
  const last = bars.length - 1
  const active = cursor !== null && cursor < bars.length
  const index = active ? cursor : last
  const bar = bars[index]
  const candles = mode === "candles"
  const low = Math.min(...bars.map(p => candles ? p.low : p.close))
  const high = Math.max(...bars.map(p => candles ? p.high : p.close))
  const span = high - low || Math.abs(high) * 0.02 || 1
  const digits = clamp(Math.ceil(-Math.log10(span / 7)), high < 1 ? 4 : 2, 8)
  const usd = new Intl.NumberFormat("en-US", {
    style: "currency", currency: "USD",
    minimumFractionDigits: 2, maximumFractionDigits: digits,
  })
  const rightWidth = Math.max(68, usd.format(high).length * 7 + 14)
  const left = 8, right = Math.max(left + 1, width - rightWidth - 6)
  const top = 12, bottom = Math.max(top + 1, height - 36)
  const x = scaleLinear().domain([-0.5, last + 0.5]).range([left, right])
  const y = scaleLinear().domain([low - span * 0.09, high + span * 0.09]).range([bottom, top])
  const count = clamp(Math.floor((right - left) / 92), 2, 9)
  const dates = Array.from({ length: Math.min(count, bars.length) }, (_, i) =>
    Math.round(i * last / Math.max(1, Math.min(count, bars.length) - 1)))
  const color = candles ? (bar.close >= bar.open ? up : down) : blue
  const px = x(index), py = y(bar.close)
  const labelX = clamp(px, left + 49, right - 49)

  function select(i) {
    if (cursor === i) return
    setCursor(i)
    onHover(i === null ? null : bars[i])
  }

  function point(event) {
    const localX = event.clientX - event.currentTarget.getBoundingClientRect().left
    select(clamp(Math.round(x.invert(localX)), 0, last))
  }

  function navigate(event) {
    const keys = { ArrowLeft: index - 1, ArrowRight: index + 1, Home: 0, End: last }
    if (event.key === "Escape") select(null)
    if (!Object.hasOwn(keys, event.key)) return
    event.preventDefault()
    select(clamp(keys[event.key], 0, last))
  }

  return (
    <div ref={host} style={{ width: "100%", height: "100%", minWidth: 0 }}>
      {width > 0 && height > 0 && (
        <svg width="100%" height="100%" tabIndex={0} role="slider"
          aria-label="Daily price history" aria-orientation="horizontal"
          aria-valuemin={1} aria-valuemax={bars.length} aria-valuenow={index + 1}
          aria-valuetext={bar.date + ", close " + usd.format(bar.close)}
          onKeyDown={navigate} onBlur={() => select(null)}
          onPointerDown={point} onPointerMove={point} onPointerLeave={() => select(null)}
          onPointerCancel={() => select(null)}
          style={{ display: "block", cursor: "crosshair", touchAction: "pan-y",
            fontSize: 11, fontVariantNumeric: "tabular-nums", userSelect: "none" }}>
          {y.ticks(5).map(tick => (
            <g key={tick} transform={"translate(0," + y(tick) + ")"}>
              <line x1={left} x2={right} stroke={grid} />
              {Math.abs(y(tick) - py) > 17 &&
                <text fill={muted} x={width - 6} y={4} textAnchor="end">{usd.format(tick)}</text>}
            </g>
          ))}
          {dates.map((i, j) => {
            const tx = clamp(x(i), left + 22, right - 22)
            return (
              <g key={bars[i].date}>
                {j > 0 && j < dates.length - 1 &&
                  <line x1={x(i)} x2={x(i)} y1={top} y2={bottom} stroke={grid} opacity={0.5} />}
                {(!active || Math.abs(tx - labelX) > 75) &&
                  <text x={tx} y={height - 9} textAnchor="middle" fill={muted}>
                    {shortDate.format(new Date(bars[i].date))}
                  </text>}
              </g>
            )
          })}
          {candles ?
            <Candlestick data={bars} xScale={x} yScale={y} positiveFill={up} negativeFill={down}
              widthRatio={0.68} hoveredCandleIndex={cursor} fadedOpacity={0.64} /> :
            <Area data={bars} xScale={x} yScale={y} dataKey="close" fill={blue} fillOpacity={0.32} />}
          <line x1={left} x2={right} y1={py} y2={py} stroke={color}
            strokeDasharray="3 4" opacity={active ? 0.8 : 0.45} />
          {active && (
            <g>
              <line x1={px} x2={px} y1={top} y2={bottom} stroke="#c0ccde" strokeDasharray="3 4" />
              <rect x={labelX - 49} y={height - 24} width={98} height={22} fill="#303a4c" rx={4} />
              <text x={labelX} y={height - 9} textAnchor="middle" fill="#f7f9ff">
                {fullDate.format(new Date(bar.date))}
              </text>
            </g>
          )}
          {(!candles || active) &&
            <circle cx={px} cy={py} r={4.5} fill={color} stroke={ink} strokeWidth={2} />}
          <rect x={width - rightWidth} y={py - 11} width={rightWidth} height={22} rx={4} fill={color} />
          <text x={width - rightWidth / 2} y={py + 4} textAnchor="middle" fontWeight={650} fill={ink}>
            {usd.format(bar.close)}
          </text>
        </svg>
      )}
    </div>
  )
}
