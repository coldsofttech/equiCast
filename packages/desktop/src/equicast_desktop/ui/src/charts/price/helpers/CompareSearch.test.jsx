import { beforeEach, describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { searchMarket } from '../../../api/instruments/index.js';
import { useBenchmark } from '../../../hooks/useBenchmark.js';
import { CompareSearch } from './CompareSearch.jsx';

vi.mock('../../../api/instruments/index.js', () => ({ searchMarket: vi.fn() }));
vi.mock('../../../hooks/useBenchmark.js', () => ({ useBenchmark: vi.fn() }));
vi.mock('../../../shared/components/InstrumentLabel/InstrumentLabel.jsx', () => ({
  InstrumentLabel: ({ instrument }) => <span>{instrument.symbol}</span>,
}));
vi.mock('../../../shared/components/ProBadge/ProBadge.jsx', () => ({
  ProBadge: ({ locked }) => <span>{locked ? 'locked' : 'pro'}</span>,
}));
vi.mock('./compareTypes.js', () => ({
  comparable: vi.fn((_type, results) => results),
  needsBenchmark: vi.fn((_subject, candidate) => candidate === 'Index'),
}));

const stock = { symbol: 'MSFT', exchange: 'NMS', instrument_type: 'Equity' };
const index = { symbol: '^GSPC', exchange: 'SNP', instrument_type: 'Index' };

beforeEach(() => {
  vi.mocked(searchMarket).mockReset();
  vi.mocked(useBenchmark).mockReturnValue(true);
});

/** @param {any[]} results */
async function search(results) {
  vi.mocked(searchMarket).mockResolvedValue(results);
  const onPick = vi.fn();
  render(<CompareSearch instrumentType="Equity" onPick={onPick} />);
  await userEvent.type(screen.getByRole('searchbox'), ' msft {Enter}');
  return onPick;
}

describe('CompareSearch', () => {
  it('searches the trimmed text and lists the matches', async () => {
    await search([stock]);
    expect(searchMarket).toHaveBeenCalledWith('msft');
    expect(await screen.findByRole('list', { name: 'Comparison results' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /MSFT/ })).toBeEnabled();
  });

  it('does not search an empty box', async () => {
    render(<CompareSearch instrumentType="Equity" onPick={vi.fn()} />);
    await userEvent.type(screen.getByRole('searchbox'), '   {Enter}');
    expect(searchMarket).not.toHaveBeenCalled();
  });

  it('says when nothing matches', async () => {
    await search([]);
    expect(await screen.findByText('No matches found.')).toBeInTheDocument();
  });

  it('shows the error of a failed search', async () => {
    vi.mocked(searchMarket).mockRejectedValue(new Error('offline'));
    render(<CompareSearch instrumentType="Equity" onPick={vi.fn()} />);
    await userEvent.type(screen.getByRole('searchbox'), 'x{Enter}');
    expect(await screen.findByRole('alert')).toHaveTextContent('offline');
  });

  it('hands over the picked instrument and clears the box', async () => {
    const onPick = await search([stock]);
    await userEvent.click(await screen.findByRole('button', { name: /MSFT/ }));
    expect(onPick).toHaveBeenCalledWith(stock);
    expect(screen.queryByRole('list')).not.toBeInTheDocument();
    expect(screen.getByRole('searchbox')).toHaveValue('');
  });

  it('locks an index that needs Pro without a benchmark license', async () => {
    vi.mocked(useBenchmark).mockReturnValue(false);
    await search([index]);
    expect(await screen.findByRole('button', { name: /GSPC/ })).toBeDisabled();
    expect(screen.getByText('locked')).toBeInTheDocument();
  });

  it('moves focus through the input and results with the arrow keys', async () => {
    await search([stock]);
    const button = await screen.findByRole('button', { name: /MSFT/ });
    screen.getByRole('searchbox').focus();
    await userEvent.keyboard('{ArrowDown}');
    expect(button).toHaveFocus();
    await userEvent.keyboard('{ArrowUp}');
    expect(screen.getByRole('searchbox')).toHaveFocus();
  });
});
