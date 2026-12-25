/*! Adapted from Bklit UI. Copyright (c) 2026 uixmat. MIT, see BKLIT-LICENSE.txt. */
import { useId } from "react"
import { area, curveMonotoneX, line } from "d3-shape"

function computeGeometries(renderData, xScale, yScale, candleWidth, positiveFill, negativeFill) {
  const wickWidth = Math.min(1.5, candleWidth)
  return renderData.map(({ date, open, high, low, close }, index) => {
    const centerX = xScale(index)
    const yHigh = yScale(high)
    const yLow = yScale(low)
    const yOpen = yScale(open)
    const yClose = yScale(close)
    const bodyTop = Math.min(yOpen, yClose)
    const bodyHeight = Math.abs(yClose - yOpen) || 1
    const bodyLeft = centerX - candleWidth / 2
    const wickTop = Math.min(yHigh, yLow)
    const wickHeight = Math.abs(yLow - yHigh) || 1
    const isPositive = close >= open
    const fill = isPositive ? positiveFill : negativeFill

    return {
      time: date,
      bodyTop,
      bodyHeight,
      bodyLeft,
      candleWidth,
      wickTop,
      wickHeight,
      wickWidth,
      wickLeft: centerX - wickWidth / 2,
      fill,
    }
  })
}

function CandlestickBody({ geometry }) {
  const { wickLeft, wickTop, wickHeight, wickWidth, bodyLeft, bodyTop, bodyHeight, candleWidth, fill } = geometry
  return (
    <g fill={fill}>
      <rect height={wickHeight} width={wickWidth} x={wickLeft} y={wickTop} />
      <rect height={bodyHeight} rx={candleWidth >= 4 ? 1 : 0} width={candleWidth} x={bodyLeft} y={bodyTop} />
    </g>
  )
}

export function Candlestick({
  data, xScale, yScale, positiveFill, negativeFill, hoveredCandleIndex,
  widthRatio = 0.6, fadedOpacity = 0.3,
}) {
  const columnWidth = xScale(1) - xScale(0)
  const candleWidth = Math.max(0.8, Math.min(18, columnWidth * widthRatio))
  const geometries = computeGeometries(data, xScale, yScale, candleWidth, positiveFill, negativeFill)
  const highlightGeometry = geometries[hoveredCandleIndex]
  return (
    <g className="chart-candlesticks">
      <g opacity={highlightGeometry ? fadedOpacity : 1}>
        {geometries.map(geometry => <CandlestickBody key={geometry.time} geometry={geometry} />)}
      </g>
      {highlightGeometry && <CandlestickBody geometry={highlightGeometry} />}
    </g>
  )
}

function areaClosedD(data, { x, y, yScale, curve }) {
  const path = area().x(x).curve(curve)
  path.y0(yScale.range()[0])
  path.y1(y)
  return path(data) ?? ""
}

function LinePath({ d, fill = "transparent", ...rest }) {
  return <path d={d} fill={fill} strokeLinecap="round" {...rest} />
}

function AreaGradientDefs({ gradientId, fill, fillOpacity, gradientToOpacity }) {
  const verticalStops = [{ offset: "0%", opacity: fillOpacity }, { offset: "100%", opacity: gradientToOpacity }]
  return (
    <defs>
      <linearGradient id={gradientId} x1="0%" x2="0%" y1="0%" y2="100%">
        {verticalStops.map(stop => (
          <stop key={stop.offset} offset={stop.offset}
            style={{ stopColor: fill, stopOpacity: stop.opacity }} />
        ))}
      </linearGradient>
    </defs>
  )
}

export function Area({
  data, xScale, yScale, dataKey, fill, fillOpacity = 0.4,
  stroke = fill, strokeWidth = 2, curve = curveMonotoneX, gradientToOpacity = 0,
}) {
  const gradientId = "area-gradient-" + dataKey + "-" + useId()
  const x = (_, i) => xScale(i)
  const y = d => yScale(d[dataKey])
  const areaPathD = areaClosedD(data, { x, y, yScale, curve })
  const strokePathD = line().x(x).y(y).curve(curve)(data)
  return (
    <g className="chart-area">
      <AreaGradientDefs {...{ gradientId, fill, fillOpacity, gradientToOpacity }} />
      <path d={areaPathD} fill={"url(#" + gradientId + ")"} />
      <LinePath d={strokePathD} stroke={stroke} strokeWidth={strokeWidth} />
    </g>
  )
}
