import { describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { AllocationEditor } from './AllocationEditor.jsx';

// The search fetches its own data and has its own tests; stand in a single result.
vi.mock('../../../../shared/components/HoldingSearch/HoldingSearch.jsx', () => ({
  /** @param {{ onSelect: (item: object) => void }} props */
  HoldingSearch: ({ onSelect }) => (
    <>
      <button type="button" onClick={() => onSelect({ symbol: 'nvda', name: 'Nvidia' })}>
        Pick NVDA
      </button>
      <button type="button" onClick={() => onSelect({ symbol: 'AAPL', name: 'Apple' })}>
        Pick AAPL
      </button>
    </>
  ),
}));

const holding = (symbol, target, extra = {}) => ({
  symbol,
  target_pct: target,
  quantity: 0,
  value: null,
  actual_pct: null,
  ...extra,
});
const two = [holding('AAPL', 60), holding('MSFT', 40)];

function renderEditor(holdings = two, props = {}) {
  const onSave = vi.fn(async () => {});
  const onCancel = vi.fn();
  const view = render(
    <AllocationEditor holdings={holdings} onSave={onSave} onCancel={onCancel} {...props} />,
  );
  return { ...view, onSave, onCancel };
}

const box = (/** @type {string} */ symbol) =>
  screen.getByRole('textbox', { name: `${symbol} allocation in percent` });
const save = () => screen.getByRole('button', { name: 'Save allocations' });

async function rebalance(/** @type {string} */ mode) {
  const user = userEvent.setup();
  await user.click(screen.getByRole('button', { name: /Auto-rebalance/ }));
  await user.click(screen.getByRole('menuitem', { name: mode }));
}

describe('AllocationEditor', () => {
  it('shows each holding with its target and a total of 100%, with no accessibility violations', async () => {
    const { container } = renderEditor();
    expect(box('AAPL')).toHaveValue('60.00');
    expect(box('MSFT')).toHaveValue('40.00');
    expect(screen.getByRole('status')).toHaveTextContent('Total 100.00%');
    expect(save()).toBeEnabled();
    expect(await axe(container)).toHaveNoViolations();
  });

  it('shows the gap and disables Save until the total is exactly 100%', async () => {
    const user = userEvent.setup();
    renderEditor();
    await user.clear(box('MSFT'));
    await user.type(box('MSFT'), '30');
    expect(screen.getByRole('status')).toHaveTextContent('Total 90.00%');
    expect(screen.getByRole('status')).toHaveAttribute('title', '10.00% left to allocate');
    expect(save()).toBeDisabled();
    await user.clear(box('MSFT'));
    await user.type(box('MSFT'), '50');
    expect(screen.getByRole('status')).toHaveAttribute('title', '10.00% over');
    expect(save()).toBeDisabled();
  });

  it('sums in hundredths, so 33.33 + 33.33 + 33.34 is exactly 100%', async () => {
    const user = userEvent.setup();
    renderEditor([holding('A', 33.33), holding('B', 33.33), holding('C', 33.33)]);
    expect(save()).toBeDisabled();
    await user.clear(box('C'));
    await user.type(box('C'), '33.34');
    expect(save()).toBeEnabled();
  });

  it.each(['0', 'abc', '10.123', ''])('marks "%s" invalid and blocks Save', async (text) => {
    const user = userEvent.setup();
    renderEditor();
    await user.clear(box('MSFT'));
    if (text) await user.type(box('MSFT'), text);
    expect(box('MSFT')).toHaveAttribute('aria-invalid', 'true');
    expect(save()).toBeDisabled();
  });

  it('saves the allocations as numbers', async () => {
    const user = userEvent.setup();
    const { onSave } = renderEditor();
    await user.click(save());
    expect(onSave).toHaveBeenCalledWith([
      { symbol: 'AAPL', target_pct: 60 },
      { symbol: 'MSFT', target_pct: 40 },
    ]);
  });

  it('shows the error when saving fails and keeps the editor usable', async () => {
    const user = userEvent.setup();
    const onSave = vi.fn().mockRejectedValue(new Error('pie not found'));
    renderEditor(two, { onSave });
    await user.click(save());
    expect(await screen.findByRole('alert')).toHaveTextContent('pie not found');
    expect(save()).toBeEnabled();
  });

  it('cancels', async () => {
    const user = userEvent.setup();
    const { onCancel } = renderEditor();
    await user.click(screen.getByRole('button', { name: 'Cancel' }));
    expect(onCancel).toHaveBeenCalled();
  });

  it('removes a holding without quantity and refuses to remove one that still has some', async () => {
    const user = userEvent.setup();
    renderEditor([holding('AAPL', 50, { quantity: 2 }), holding('MSFT', 50)]);
    expect(screen.getByRole('button', { name: 'Remove AAPL' })).toBeDisabled();
    await user.click(screen.getByRole('button', { name: 'Remove MSFT' }));
    expect(screen.queryByRole('textbox', { name: 'MSFT allocation in percent' })).toBeNull();
    expect(screen.getByRole('status')).toHaveTextContent('Total 50.00%');
  });

  it('adds a holding at 10%, upper-cased', async () => {
    const user = userEvent.setup();
    renderEditor();
    await user.click(screen.getByRole('button', { name: 'Add holding' }));
    await user.click(await screen.findByRole('button', { name: 'Pick NVDA' }));
    expect(box('NVDA')).toHaveValue('10');
    expect(screen.getByRole('status')).toHaveTextContent('Total 110.00%');
  });

  it('will not add a symbol twice', async () => {
    const user = userEvent.setup();
    renderEditor();
    await user.click(screen.getByRole('button', { name: 'Add holding' }));
    await user.click(await screen.findByRole('button', { name: 'Pick AAPL' }));
    expect(screen.getByRole('alert')).toHaveTextContent('AAPL is already in this pie');
  });

  it('lets an empty pie be saved and offers to add the first holding', async () => {
    const user = userEvent.setup();
    const { onSave } = renderEditor([]);
    expect(screen.getByText('No holdings in this pie')).toBeInTheDocument();
    await user.click(save());
    expect(onSave).toHaveBeenCalledWith([]);
  });

  describe('Auto-rebalance', () => {
    it('Proportional scales the numbers to 100% keeping their ratio', async () => {
      const user = userEvent.setup();
      renderEditor();
      await user.clear(box('AAPL'));
      await user.type(box('AAPL'), '10');
      await user.clear(box('MSFT'));
      await user.type(box('MSFT'), '30');
      await rebalance('Proportional');
      expect(
        [box('AAPL'), box('MSFT')].map((input) => /** @type {HTMLInputElement} */ (input).value),
      ).toEqual(['25.00', '75.00']);
      expect(save()).toBeEnabled();
    });

    it('Equal split gives the remainder to the last row', async () => {
      renderEditor([holding('A', 50), holding('B', 25), holding('C', 25)]);
      await rebalance('Equal split');
      expect(box('A')).toHaveValue('33.33');
      expect(box('B')).toHaveValue('33.33');
      expect(box('C')).toHaveValue('33.34');
    });

    it('Match actuals copies the actual weights', async () => {
      renderEditor([
        holding('A', 50, { value: 30, actual_pct: 30 }),
        holding('B', 50, { value: 70, actual_pct: 70 }),
      ]);
      await rebalance('Match actuals');
      expect(box('A')).toHaveValue('30.00');
      expect(box('B')).toHaveValue('70.00');
    });

    it('Match actuals is disabled when nothing has a value', async () => {
      const user = userEvent.setup();
      renderEditor();
      await user.click(screen.getByRole('button', { name: /Auto-rebalance/ }));
      expect(screen.getByRole('menuitem', { name: 'Match actuals' })).toBeDisabled();
    });

    it('leaves a zero actual at 0.00, which blocks Save', async () => {
      renderEditor([
        holding('A', 50, { value: 100, actual_pct: 100 }),
        holding('B', 50, { value: 0, actual_pct: 0 }),
      ]);
      await rebalance('Match actuals');
      expect(box('B')).toHaveValue('0.00');
      expect(box('B')).toHaveAttribute('aria-invalid', 'true');
      expect(save()).toBeDisabled();
    });

    it('says so when the numbers cannot be scaled', async () => {
      const user = userEvent.setup();
      renderEditor();
      await user.clear(box('AAPL'));
      await rebalance('Proportional');
      expect(screen.getByRole('alert')).toHaveTextContent('Nothing to rebalance');
    });

    it('closes the menu on Escape', async () => {
      const user = userEvent.setup();
      renderEditor();
      await user.click(screen.getByRole('button', { name: /Auto-rebalance/ }));
      await user.keyboard('{Escape}');
      expect(screen.queryByRole('menu')).toBeNull();
    });
  });
});
