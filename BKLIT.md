# Chart source

QuantLab uses a local adaptation of [Bklit UI](https://github.com/bklit/bklit-ui) by uixmat. The [MIT notice](vendor/BKLIT-LICENSE.txt) applies to the adapted source and must travel with copies.

The local [renderer](vendor/bklit.jsx) keeps the SVG candlestick geometry, body and highlight layers from Bklit's Candlestick and the resting stroke, area and vertical gradient from Area. The registry sources below identify the exact inputs by SHA-256. The registry URLs can change.

| Registry | Components used | SHA-256 |
| --- | --- | --- |
| [Candlestick chart](https://bklit.com/r/candlestick-chart.json) | candlestick.tsx | d82442703dd1a71e9a7d15484ae7dddff21cbf86df858b32a6024c509dae63ae |
| [Area chart](https://bklit.com/r/area-chart.json) | area.tsx | 2d1fa6d3e39479e89b3941d6385def08a9ecc189c6a871bd7e54da94c4cf4fb1 |
| [Chart context](https://bklit.com/r/chart-context.json) | line-path.tsx | c5e0083fffc7be2a156d997961f4f5b6860a395492346eca9e4864d01746917e |
| [Chart series](https://bklit.com/r/chart-series.json) | area-gradient-defs.tsx | a2d8b2a407d31a36a89dd690442c0542a1576839064e6a29e7977e4078a0f83e |

## Local choices

- [Price.jsx](src/Price.jsx) supplies layout, D3 scales, axes, labels, colors and crosshair interaction. Passing explicit scales replaces the upstream chart shell. The local JSX omits animation, decimation, stacking and pattern options. No registry calls occur at runtime.
- Each available daily bar has one slot. Weekends and missing dates occupy no extra space. Times display in UTC. Candles show open, high, low and close. The blue area follows the close with a monotone curve between observations. The vertical range fits the selected series, so the bottom can be above zero.
- The right marker follows the selected close and defaults to the last close. Move the pointer over the plot, drag on touch, or focus the plot and use Left, Right, Home or End. Escape clears the selection. The parent receives the actual bar for its legend.
