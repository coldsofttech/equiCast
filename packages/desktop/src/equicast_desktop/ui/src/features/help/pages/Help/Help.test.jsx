import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { Help } from './Help.jsx';

const keysFor = (action) =>
  screen.getByText(action).closest('tr').querySelector('.help-keys').textContent;

describe('Help', () => {
  it('shows keys pressed together with a plus', () => {
    render(<Help />);

    expect(keysFor('Search tickers')).toBe('Ctrl + K');
  });

  it('shows alternative keys with a slash', () => {
    render(<Help />);

    expect(keysFor('Move through search results')).toBe('↑ / ↓');
  });
});
