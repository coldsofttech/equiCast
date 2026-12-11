import { StrictMode } from 'react';
import { describe, expect, it } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import { HoldingCompactBar } from './HoldingCompactBar.jsx';

const instrument = { symbol: 'VWRL.L', name: 'Vanguard FTSE All-World', exchange: 'LSE' };

/** @param {{ marketOpen: boolean | null, account?: { name: string } }} props */
function renderBar(props) {
  return render(
    <StrictMode>
      <HoldingCompactBar instrument={instrument} {...props} />
    </StrictMode>,
  );
}

describe('HoldingCompactBar', () => {
  it('shows the name, exchange, account and market status', async () => {
    const { container } = renderBar({ marketOpen: true, account: { name: 'ISA' } });
    expect(screen.getByText('Vanguard FTSE All-World')).toBeInTheDocument();
    expect(screen.getByText('LSE')).toBeInTheDocument();
    expect(screen.getByText('ISA')).toBeInTheDocument();
    expect(screen.getByTitle('Market open')).toBeInTheDocument();
    expect(await axe(container)).toHaveNoViolations();
  });

  it('says nothing about an unknown market', () => {
    renderBar({ marketOpen: null });
    expect(screen.queryByTitle(/Market/)).not.toBeInTheDocument();
  });
});
