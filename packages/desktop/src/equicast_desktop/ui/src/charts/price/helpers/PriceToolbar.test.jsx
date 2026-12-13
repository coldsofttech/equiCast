import { describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import config from '../../../config/config.json';
import { PriceToolbar } from './PriceToolbar.jsx';

const { modes: MODES } = config.charts.price;
const PERIODS = ['1W', '1M', 'MAX'];

/** @param {Record<string, any>} [overrides] */
function renderToolbar(overrides = {}) {
  const props = {
    comparing: false,
    compare: null,
    mode: MODES[0],
    instrumentType: 'Equity',
    hourlyPeriod: false,
    periods: PERIODS,
    period: '1M',
    onMode: vi.fn(),
    onPeriod: vi.fn(),
    onPick: vi.fn(),
    onClear: vi.fn(),
    ...overrides,
  };
  return { props, ...render(<PriceToolbar {...props} />) };
}

describe('PriceToolbar', () => {
  it('offers every chart type and marks the selected one', () => {
    renderToolbar();
    const group = screen.getByRole('group', { name: 'Chart type' });
    expect(group.querySelectorAll('button')).toHaveLength(MODES.length);
    expect(screen.getByRole('button', { name: MODES[0] })).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByRole('button', { name: MODES[1] })).toHaveAttribute('aria-pressed', 'false');
  });

  it('reports the chosen chart type', async () => {
    const { props } = renderToolbar();
    await userEvent.click(screen.getByRole('button', { name: MODES[1] }));
    expect(props.onMode).toHaveBeenCalledWith(MODES[1]);
  });

  it('offers every period and marks the selected one', () => {
    renderToolbar();
    const group = screen.getByRole('group', { name: 'Time period' });
    expect(group.querySelectorAll('button')).toHaveLength(PERIODS.length);
    expect(screen.getByRole('button', { name: '1M' })).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByRole('button', { name: '1W' })).toHaveAttribute('aria-pressed', 'false');
  });

  it('reports the chosen period', async () => {
    const { props } = renderToolbar();
    await userEvent.click(screen.getByRole('button', { name: 'MAX' }));
    expect(props.onPeriod).toHaveBeenCalledWith('MAX');
  });

  it('offers a comparison search', () => {
    renderToolbar();
    expect(screen.getByRole('searchbox')).toBeInTheDocument();
  });

  it('hides the comparison search for an intraday period', () => {
    renderToolbar({ hourlyPeriod: true });
    expect(screen.queryByRole('searchbox')).toBeNull();
    expect(screen.getByRole('group', { name: 'Chart type' })).toBeInTheDocument();
  });

  it('shows the compared instrument with a way to stop, in place of the chart types', async () => {
    const { props } = renderToolbar({
      comparing: true,
      compare: { name: 'Microsoft', symbol: 'MSFT' },
    });
    expect(screen.getByText('Microsoft')).toBeInTheDocument();
    expect(screen.queryByRole('group', { name: 'Chart type' })).toBeNull();
    expect(screen.queryByRole('searchbox')).toBeNull();
    await userEvent.click(screen.getByRole('button', { name: 'Stop comparing with MSFT' }));
    expect(props.onClear).toHaveBeenCalled();
  });

  it('names the compared instrument by symbol when it has no name', () => {
    renderToolbar({ comparing: true, compare: { symbol: 'MSFT' } });
    expect(screen.getByText('MSFT')).toBeInTheDocument();
  });

  it('has no accessibility violations', async () => {
    const { container } = renderToolbar();
    expect(await axe(container)).toHaveNoViolations();
  });
});
