import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { ProBadge } from './ProBadge.jsx';

describe('ProBadge', () => {
  it('says Pro', () => {
    render(<ProBadge />);
    expect(screen.getByText('Pro')).toBeTruthy();
  });
});
