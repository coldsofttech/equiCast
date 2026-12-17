import { describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Import } from './Import.jsx';

vi.mock('../../../settings/components/ImportCard/ImportCard.jsx', () => ({
  ImportCard: () => <div>import card</div>,
}));
vi.mock('../../../settings/components/TickerMappingsCard/TickerMappingsCard.jsx', () => ({
  TickerMappingsCard: () => <div>mappings card</div>,
}));
vi.mock('../../components/ImportTransactions/ImportTransactions.jsx', () => ({
  ImportTransactions: ({ onImport }) => (
    <button type="button" onClick={onImport}>
      transactions list
    </button>
  ),
}));

describe('Import', () => {
  it('starts on the import tab with the import and mapping cards', () => {
    render(<Import user={{ id: 1 }} />);
    expect(screen.getByRole('heading', { name: 'Import your positions' })).toBeInTheDocument();
    expect(screen.getByRole('tab', { name: 'Import' })).toHaveAttribute('aria-selected', 'true');
    expect(screen.getByText('import card')).toBeInTheDocument();
    expect(screen.getByText('mappings card')).toBeInTheDocument();
  });

  it('switches to the transactions tab and back', async () => {
    render(<Import user={{ id: 1 }} />);
    await userEvent.click(screen.getByRole('tab', { name: 'Transactions' }));
    expect(screen.queryByText('import card')).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'transactions list' }));
    expect(screen.getByRole('tab', { name: 'Import' })).toHaveAttribute('aria-selected', 'true');
    expect(screen.getByText('import card')).toBeInTheDocument();
  });
});
