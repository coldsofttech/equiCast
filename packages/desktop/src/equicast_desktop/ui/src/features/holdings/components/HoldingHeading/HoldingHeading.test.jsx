import { StrictMode, createRef } from 'react';
import { describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import { HoldingHeading } from './HoldingHeading.jsx';

vi.mock('../../../../shared/components/WatchStar/WatchStar.jsx', () => ({
  WatchStar: () => <button type="button">Follow</button>,
}));

const instrument = {
  symbol: 'VWRL.L',
  name: 'Vanguard FTSE All-World',
  exchange: 'LSE',
  tax_domicile: 'Ireland',
};

describe('HoldingHeading', () => {
  it('shows the name, symbol and badges', async () => {
    const { container } = render(
      <StrictMode>
        <HoldingHeading
          headingRef={createRef()}
          instrument={instrument}
          marketOpen={false}
          showIsin={false}
          accounts={[]}
          onPick={() => {}}
        />
      </StrictMode>,
    );
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Vanguard FTSE All-World');
    for (const text of ['VWRL.L', 'LSE', 'Ireland', 'Market closed']) {
      expect(screen.getByText(text)).toBeInTheDocument();
    }
    expect(await axe(container)).toHaveNoViolations();
  });
});
