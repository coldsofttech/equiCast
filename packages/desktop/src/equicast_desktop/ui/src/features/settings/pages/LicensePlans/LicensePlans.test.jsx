import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { LicensePlans } from './LicensePlans.jsx';

describe('LicensePlans', () => {
  it('compares the three plans', () => {
    render(<LicensePlans onBack={() => {}} />);
    for (const name of ['Free', 'Trial', 'Pro']) {
      expect(screen.getByRole('columnheader', { name })).toBeTruthy();
    }
    expect(screen.getByRole('rowheader', { name: 'Industry allocation' })).toBeTruthy();
    expect(
      screen.getByRole('rowheader', { name: 'Risk composition by level and contributors' }),
    ).toBeTruthy();
  });

  it('goes back when Back is clicked', () => {
    const onBack = vi.fn();
    render(<LicensePlans onBack={onBack} />);
    fireEvent.click(screen.getByRole('button', { name: /Back/ }));
    expect(onBack).toHaveBeenCalled();
  });
});
