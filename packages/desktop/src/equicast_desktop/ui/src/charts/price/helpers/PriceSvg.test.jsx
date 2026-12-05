import { describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { PriceSvg } from './PriceSvg.jsx';
import { buildGeometry } from './priceGeometry.js';
import { DAY_MS, STRIP_HEIGHT } from './priceLayout.js';

/**
 * @param {number} day
 * @param {number} close
 */
const bar = (day, close) => ({
  date: new Date(day * DAY_MS).toISOString().slice(0, 10),
  time: day * DAY_MS,
  open: close - 1,
  high: close + 2,
  low: close - 2,
  close,
});

const visible = [bar(1, 100), bar(2, 110), bar(3, 105)];
const compareVisible = [bar(1, 50), bar(2, 55), bar(3, 60)];
const WIDTH = 400;
const PLOT_HEIGHT = 200;

/** @param {Record<string, any>} [overrides] */
function renderSvg(overrides = {}) {
  const props = {
    svgRef: { current: null },
    symbol: 'AAPL',
    compareSymbol: undefined,
    mode: 'Area',
    period: '1M',
    width: WIDTH,
    height: PLOT_HEIGHT + STRIP_HEIGHT,
    plotHeight: PLOT_HEIGHT,
    visible,
    compareVisible: [],
    comparing: false,
    candles: false,
    current: 105,
    hover: null,
    shown: visible[2],
    eventsOn: false,
    markers: [],
    openId: null,
    onOpen: () => {},
    onTrack: () => {},
    onLeave: () => {},
    ...overrides,
  };
  const geometry = buildGeometry({
    visible: props.visible,
    compareVisible: props.compareVisible,
    comparing: props.comparing,
    candles: props.candles,
    dayView: false,
    dayNow: 0,
    slotted: props.candles,
    width: props.width,
    plotHeight: props.plotHeight,
  });
  return render(<PriceSvg {...props} geometry={geometry} />);
}

describe('PriceSvg', () => {
  it('names the chart after the symbol, mode and period', () => {
    renderSvg();
    expect(screen.getByRole('img', { name: 'AAPL area chart, 1M' })).toBeInTheDocument();
  });

  it('draws a line with an area and the current price line', () => {
    const { container } = renderSvg();
    expect(container.querySelector('.chart-line')).not.toBeNull();
    expect(container.querySelector('.chart-area')).not.toBeNull();
    expect(container.querySelector('.chart-current-line')).not.toBeNull();
    expect(container.querySelector('.chart-candle-up, .chart-candle-down')).toBeNull();
  });

  it('leaves out the area for a line chart', () => {
    const { container } = renderSvg({ mode: 'Line' });
    expect(container.querySelector('.chart-area')).toBeNull();
  });

  it('draws one candle per bar instead of a line', () => {
    const { container } = renderSvg({ mode: 'Candles', candles: true });
    expect(container.querySelectorAll('.chart-candle-up, .chart-candle-down')).toHaveLength(3);
    expect(container.querySelector('.chart-line')).toBeNull();
    expect(container.querySelector('.chart-current-line')).toBeNull();
  });

  it('colours a candle by whether it closed above its open', () => {
    const down = { ...bar(4, 100), open: 105 };
    const { container } = renderSvg({ candles: true, visible: [bar(1, 100), down] });
    expect(container.querySelectorAll('.chart-candle-up')).toHaveLength(1);
    expect(container.querySelectorAll('.chart-candle-down')).toHaveLength(1);
  });

  it('draws the compared line and drops the area and current price when comparing', () => {
    const { container } = renderSvg({
      comparing: true,
      compareVisible,
      compareSymbol: 'MSFT',
    });
    expect(container.querySelector('.chart-line-compare')).not.toBeNull();
    expect(container.querySelector('.chart-area')).toBeNull();
    expect(container.querySelector('.chart-current-line')).toBeNull();
  });

  it('draws a zero line only when comparing', () => {
    const { container } = renderSvg({ comparing: true, compareVisible });
    expect(container.querySelector('.chart-zero')).not.toBeNull();
    const single = renderSvg();
    expect(single.container.querySelector('.chart-zero')).toBeNull();
  });

  it('labels five ticks along the time axis', () => {
    const { container } = renderSvg();
    const labels = container.querySelectorAll('text.chart-axis[text-anchor]');
    const bottom = [...labels].filter(
      (label) => label.getAttribute('y') === String(PLOT_HEIGHT - 8),
    );
    expect(bottom).toHaveLength(5);
    expect(bottom[0]).toHaveAttribute('text-anchor', 'start');
    expect(bottom[4]).toHaveAttribute('text-anchor', 'end');
  });

  it('shows the hover marker only while hovering', () => {
    const { container } = renderSvg();
    expect(container.querySelector('.chart-hover')).toBeNull();
    const hovering = renderSvg({ hover: 1, shown: visible[1] });
    expect(hovering.container.querySelector('.chart-hover circle')).not.toBeNull();
  });

  it('reports the pointer moving over and leaving the plot', async () => {
    const onTrack = vi.fn();
    const onLeave = vi.fn();
    renderSvg({ onTrack, onLeave });
    const svg = screen.getByRole('img');
    await userEvent.hover(svg);
    await userEvent.unhover(svg);
    expect(onTrack).toHaveBeenCalled();
    expect(onLeave).toHaveBeenCalled();
  });

  it('shows the key-event strip only when events are on', () => {
    const markers = [
      {
        id: '0-2024-01-02',
        x: 100,
        events: [{ type: 'earnings', date: '2024-01-02', reported_eps: 1.6, eps_estimate: 1.5 }],
      },
    ];
    renderSvg({ markers });
    expect(screen.queryByRole('button')).toBeNull();
    renderSvg({ markers, eventsOn: true });
    expect(screen.getByRole('button')).toBeInTheDocument();
  });

  it('has no accessibility violations', async () => {
    const { container } = renderSvg();
    expect(await axe(container)).toHaveNoViolations();
  });
});
