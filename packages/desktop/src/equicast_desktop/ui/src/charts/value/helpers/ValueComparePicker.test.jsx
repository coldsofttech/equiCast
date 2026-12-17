import { beforeEach, describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { searchMarket } from '../../../api/instruments/index.js';
import { useBenchmark } from '../../../hooks/useBenchmark.js';
import { ValueComparePicker } from './ValueComparePicker.jsx';

vi.mock('../../../api/instruments/index.js', () => ({ searchMarket: vi.fn() }));
vi.mock('../../../hooks/useBenchmark.js', () => ({ useBenchmark: vi.fn() }));
vi.mock('../../../icons/Icon.jsx', () => ({ Icon: () => null }));
vi.mock('../../../shared/components/ProBadge/ProBadge.jsx', () => ({
  ProBadge: ({ locked }) => <span>{locked ? 'locked' : 'pro'}</span>,
}));

const items = [
  { id: 'pie:1', label: 'Tech', group: 'Pie' },
  { id: 'pie:2', label: 'Bonds', group: 'Pie' },
];
const sp500 = { symbol: '^GSPC', name: 'S&P 500', instrument_type: 'Index' };

beforeEach(() => {
  vi.mocked(searchMarket).mockReset().mockResolvedValue([]);
  vi.mocked(useBenchmark).mockReturnValue(true);
});

/** @param {string} text */
async function search(text) {
  const onPick = vi.fn();
  render(<ValueComparePicker items={items} noun="pie" onPick={onPick} />);
  await userEvent.type(screen.getByRole('searchbox'), `${text}{Enter}`);
  return onPick;
}

describe('ValueComparePicker', () => {
  it('lists own items that match, ignoring case, and the indexes found', async () => {
    vi.mocked(searchMarket).mockResolvedValue([sp500]);
    await search('TECH');
    expect(searchMarket).toHaveBeenCalledWith('TECH');
    expect(await screen.findByRole('button', { name: /S&P 500/ })).toBeEnabled();
    expect(screen.getByRole('button', { name: /Tech/ })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /Bonds/ })).not.toBeInTheDocument();
  });

  it('does not search an empty box', async () => {
    await search('  ');
    expect(searchMarket).not.toHaveBeenCalled();
  });

  it('says when nothing matches', async () => {
    await search('zzz');
    expect(await screen.findByText('No matching pies or indexes found.')).toBeInTheDocument();
  });

  it('shows the error of a failed index search', async () => {
    vi.mocked(searchMarket).mockRejectedValue(new Error('offline'));
    await search('tech');
    expect(await screen.findByRole('alert')).toHaveTextContent('offline');
  });

  it('hands over the picked item and clears the box', async () => {
    const onPick = await search('tech');
    await userEvent.click(await screen.findByRole('button', { name: /Tech/ }));
    expect(onPick).toHaveBeenCalledWith(items[0]);
    expect(screen.queryByRole('list')).not.toBeInTheDocument();
    expect(screen.getByRole('searchbox')).toHaveValue('');
  });

  it('locks an index without a benchmark license', async () => {
    vi.mocked(useBenchmark).mockReturnValue(false);
    vi.mocked(searchMarket).mockResolvedValue([sp500]);
    await search('s&p');
    expect(await screen.findByRole('button', { name: /S&P 500/ })).toBeDisabled();
    expect(screen.getByText('locked')).toBeInTheDocument();
  });
});
