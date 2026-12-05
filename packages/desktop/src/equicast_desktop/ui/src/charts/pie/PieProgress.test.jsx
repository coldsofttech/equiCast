import { describe, expect, it } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import { PieProgress } from './PieProgress.jsx';

describe('PieProgress', () => {
  it('reports how far along it is', async () => {
    const { container } = render(
      <PieProgress value={20100} max={29577} label="Refresh progress" />,
    );
    const bar = screen.getByRole('progressbar', { name: 'Refresh progress' });
    expect(bar).toHaveAttribute('aria-valuenow', '68');
    expect(await axe(container)).toHaveNoViolations();
  });

  it('stays between empty and full, and copes with nothing to do', () => {
    const { rerender } = render(<PieProgress value={5} max={0} label="Progress" />);
    expect(screen.getByRole('progressbar')).toHaveAttribute('aria-valuenow', '0');

    rerender(<PieProgress value={50} max={10} label="Progress" />);
    expect(screen.getByRole('progressbar')).toHaveAttribute('aria-valuenow', '100');
  });
});
