import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { AccountSectionsSkeleton } from './AccountSectionsSkeleton.jsx';

describe('AccountSectionsSkeleton', () => {
  it('announces the loading once and shows a shape for each section', () => {
    const { container } = render(<AccountSectionsSkeleton />);
    expect(screen.getAllByText('Loading holdings…')).toHaveLength(1);
    expect(container.querySelectorAll('.holding-item')).toHaveLength(6);
    expect(container.querySelectorAll('.holdings-heatmap-card')).toHaveLength(1);
    expect(container.querySelectorAll('.account-sections-skeleton__card')).toHaveLength(4);
  });
});
