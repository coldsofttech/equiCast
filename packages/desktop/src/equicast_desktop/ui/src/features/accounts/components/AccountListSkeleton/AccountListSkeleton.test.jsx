import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { AccountListSkeleton } from './AccountListSkeleton.jsx';

describe('AccountListSkeleton', () => {
  it('announces loading and shows the requested number of cards', () => {
    render(<AccountListSkeleton count={2} />);
    expect(screen.getByRole('status', { name: 'Accounts' })).toHaveAttribute('aria-busy', 'true');
    expect(screen.getByText('Loading accounts…')).toBeInTheDocument();
    expect(document.querySelectorAll('.account-card')).toHaveLength(2);
  });
});
