import { describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { createEvent, fireEvent, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ScreenerFilters } from './ScreenerFilters.jsx';
import { EMPTY_FILTERS, MARKET_CAPS, typeInfo } from '../../helpers/screenerFilters.js';

const EXCHANGES = [
  { code: 'NMS', count: 4321 },
  { code: 'NYQ', count: 2100 },
];
const SECTORS = [{ name: 'Technology' }, { name: 'Energy' }];
const INDUSTRIES = [{ name: 'Software' }, { name: 'Oil & Gas' }];

/** @param {Record<string, string>} [filters] @param {string} [type] */
function setup(filters = {}, type = 'EQUITY') {
  const onChange = vi.fn();
  const onReset = vi.fn();
  const view = render(
    <ScreenerFilters
      filters={{ ...EMPTY_FILTERS, ...filters }}
      info={typeInfo(type)}
      exchanges={EXCHANGES}
      sectors={SECTORS}
      industries={INDUSTRIES}
      families={[{ name: 'Vanguard' }]}
      onChange={onChange}
      onReset={onReset}
    />,
  );
  return { onChange, onReset, ...view };
}

describe('ScreenerFilters', () => {
  it('has no accessibility violations', async () => {
    const { container } = setup();
    expect(await axe(container)).toHaveNoViolations();
  });

  it('shows every filter a stock has', () => {
    setup();
    for (const name of [
      'Ticker or name',
      'Region',
      'Exchange',
      'Sector',
      'Industry',
      'Market cap',
      'Price from',
      'Price to',
      'Change from (%)',
      'Change to (%)',
      'P/E at most',
      'Dividend yield at least (%)',
      '1-year growth at least (%)',
    ]) {
      expect(screen.getByLabelText(name)).toBeInTheDocument();
    }
    expect(screen.getByRole('checkbox')).toBeInTheDocument();
  });

  it('leaves out the filters a type does not have', () => {
    setup({ type: 'CURRENCY' }, 'CURRENCY');
    expect(screen.getByLabelText('Ticker or name')).toBeInTheDocument();
    expect(screen.getByLabelText('Price from')).toBeInTheDocument();
    for (const name of ['Region', 'Exchange', 'Sector', 'Industry', 'Market cap', 'P/E at most']) {
      expect(screen.queryByLabelText(name)).not.toBeInTheDocument();
    }
    expect(screen.queryByRole('checkbox')).not.toBeInTheDocument();
  });

  it('names the size filter after the type', () => {
    setup({ type: 'ETF' }, 'ETF');
    expect(screen.getByLabelText('Fund size')).toBeInTheDocument();
  });

  it('offers P/E, yield and growth for ETFs but not sector', () => {
    setup({ type: 'ETF' }, 'ETF');
    expect(screen.getByLabelText('P/E at most')).toBeInTheDocument();
    expect(screen.getByLabelText('Dividend yield at least (%)')).toBeInTheDocument();
    expect(screen.getByLabelText('1-year growth at least (%)')).toBeInTheDocument();
    expect(screen.queryByLabelText('Sector')).not.toBeInTheDocument();
  });

  it('offers fund family, age and expense ratio for ETFs only', () => {
    const { unmount } = setup({ type: 'ETF' }, 'ETF');
    expect(screen.getByLabelText('Fund family')).toBeInTheDocument();
    expect(screen.getByLabelText('Fund age')).toBeInTheDocument();
    expect(screen.getByLabelText('Expense ratio at most (%)')).toBeInTheDocument();
    unmount();
    setup();
    expect(screen.queryByLabelText('Fund family')).not.toBeInTheDocument();
    expect(screen.queryByLabelText('Expense ratio at most (%)')).not.toBeInTheDocument();
  });

  it('lists the exchanges without their counts', () => {
    setup();
    expect(screen.getByRole('option', { name: 'Nasdaq Global Select (NMS)' })).toBeInTheDocument();
    expect(screen.getByRole('option', { name: 'NYSE (NYQ)' })).toBeInTheDocument();
  });

  it('shows the current filter values', () => {
    setup({ text: 'apple', sector: 'Energy', priceMax: '50' });
    expect(screen.getByLabelText('Ticker or name')).toHaveValue('apple');
    expect(screen.getByLabelText('Sector')).toHaveValue('Energy');
    expect(screen.getByLabelText('Price to')).toHaveValue(50);
  });

  it('reports a typed search with its field name', async () => {
    const { onChange } = setup();
    await userEvent.type(screen.getByLabelText('Ticker or name'), 'a');
    expect(onChange).toHaveBeenCalledWith('text', 'a');
  });

  it('reports a chosen region, exchange, sector, industry and market cap', async () => {
    const { onChange } = setup();
    await userEvent.selectOptions(screen.getByLabelText('Region'), 'gb');
    await userEvent.selectOptions(screen.getByLabelText('Exchange'), 'NYQ');
    await userEvent.selectOptions(screen.getByLabelText('Sector'), 'Energy');
    await userEvent.selectOptions(screen.getByLabelText('Industry'), 'Software');
    const cap = MARKET_CAPS.find((item) => item.value);
    await userEvent.selectOptions(screen.getByLabelText('Market cap'), cap.value);
    expect(onChange).toHaveBeenCalledWith('region', 'gb');
    expect(onChange).toHaveBeenCalledWith('exchange', 'NYQ');
    expect(onChange).toHaveBeenCalledWith('sector', 'Energy');
    expect(onChange).toHaveBeenCalledWith('industry', 'Software');
    expect(onChange).toHaveBeenCalledWith('marketCapMin', cap.value);
  });

  it('reports a number filter with its field name', async () => {
    const { onChange } = setup();
    await userEvent.type(screen.getByLabelText('P/E at most'), '9');
    expect(onChange).toHaveBeenCalledWith('peMax', '9');
  });

  it('turns the duplicate listings on and off', async () => {
    const { onChange, rerender } = setup();
    await userEvent.click(screen.getByRole('checkbox'));
    expect(onChange).toHaveBeenLastCalledWith('duplicates', 'true');

    rerender(
      <ScreenerFilters
        filters={{ ...EMPTY_FILTERS, duplicates: 'true' }}
        info={typeInfo('EQUITY')}
        exchanges={EXCHANGES}
        sectors={SECTORS}
        industries={INDUSTRIES}
        onChange={onChange}
        onReset={vi.fn()}
      />,
    );
    expect(screen.getByRole('checkbox')).toBeChecked();
    await userEvent.click(screen.getByRole('checkbox'));
    expect(onChange).toHaveBeenLastCalledWith('duplicates', '');
  });

  it('resets the filters', async () => {
    const { onReset } = setup();
    await userEvent.click(screen.getByRole('button', { name: 'Reset' }));
    expect(onReset).toHaveBeenCalledTimes(1);
  });

  it('does not submit the page', () => {
    const { container } = setup();
    const submit = createEvent.submit(container.querySelector('form'));
    fireEvent(container.querySelector('form'), submit);
    expect(submit.defaultPrevented).toBe(true);
  });
});
