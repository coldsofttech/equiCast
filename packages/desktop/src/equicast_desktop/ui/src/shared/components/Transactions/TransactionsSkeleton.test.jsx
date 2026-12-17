import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { TransactionsSkeleton } from './TransactionsSkeleton.jsx';

describe('TransactionsSkeleton', () => {
  it('announces the loading state without showing text', () => {
    render(<TransactionsSkeleton />);
    expect(screen.getByRole('status')).toHaveTextContent('Loading transactions…');
  });
});
