import { useState } from 'react';
import { money, niceScale } from './dividends.js';

/** @typedef {{ key: string, axis: string, value: number, title: string, detail: string }} Bar */

const WIDTH = 720;
const HEIGHT = 280;
const MARGIN = { top: 12, right: 12, bottom: 28, left: 64 };

/** Bars over a y-axis from zero; hovering or focusing one reads it out below the chart. */
export function DividendsBarChart(
  /** @type {{ bars: Bar[], currency: string, label: string }} */ { bars, currency, label },
) {
  const [active, setActive] = useState(/** @type {number | null} */ (null));
  const innerWidth = WIDTH - MARGIN.left - MARGIN.right;
  const innerHeight = HEIGHT - MARGIN.top - MARGIN.bottom;
  const { step, top } = niceScale(Math.max(...bars.map((bar) => bar.value), 0));
  const band = innerWidth / bars.length;
  const width = Math.max(Math.min(band * 0.7, 48), 2);
  const every = Math.ceil(bars.length / 8);
  /** @param {number} value */
  const y = (value) => MARGIN.top + innerHeight - (value / top) * innerHeight;
  const shown = bars[active ?? bars.length - 1];

  return (
    <figure className="dividends-chart">
      <svg
        viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
        role="img"
        aria-label={label}
        onMouseLeave={() => setActive(null)}
      >
        {[0, 1, 2, 3, 4].map((tick) => (
          <g key={tick}>
            <line
              className="dividends-grid"
              x1={MARGIN.left}
              x2={WIDTH - MARGIN.right}
              y1={y(tick * step)}
              y2={y(tick * step)}
            />
            <text
              className="dividends-tick"
              x={MARGIN.left - 8}
              y={y(tick * step) + 4}
              textAnchor="end"
            >
              {money(tick * step, currency)}
            </text>
          </g>
        ))}
        {bars.map((bar, index) => {
          const x = MARGIN.left + band * index + (band - width) / 2;
          return (
            <g key={bar.key}>
              <rect
                className="dividends-bar"
                data-active={index === (active ?? bars.length - 1)}
                x={x}
                y={y(bar.value)}
                width={width}
                height={MARGIN.top + innerHeight - y(bar.value)}
                rx={Math.min(width / 4, 4)}
                onMouseEnter={() => setActive(index)}
              />
              {index % every === 0 && (
                <text
                  className="dividends-tick"
                  x={x + width / 2}
                  y={HEIGHT - 8}
                  textAnchor="middle"
                >
                  {bar.axis}
                </text>
              )}
            </g>
          );
        })}
      </svg>
      <figcaption className="dividends-readout" aria-live="polite">
        <strong>{shown.title}</strong> {shown.detail}
      </figcaption>
    </figure>
  );
}
