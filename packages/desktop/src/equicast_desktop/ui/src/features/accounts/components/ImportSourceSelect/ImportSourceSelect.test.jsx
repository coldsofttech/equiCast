import { describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ImportSourcePicker } from './ImportSourceSelect.jsx';

vi.mock('../../../../shared/components/Spotlight/Spotlight.jsx', () => ({
  Spotlight: ({ open, label, children }) =>
    open ? <div aria-label={label}>{children}</div> : null,
}));

describe('ImportSourcePicker', () => {
  it('offers each kind of file', () => {
    render(<ImportSourcePicker open onSelect={vi.fn()} onClose={vi.fn()} />);
    const items = screen.getAllByRole('button').map((button) => button.textContent);
    expect(items).toEqual([
      'Auto-detect Read the file type from its header',
      'Generic equiCast CSV template',
      'Trading 212 History export',
    ]);
  });

  it.each([
    ['Auto-detect', 'auto'],
    ['Generic', 'generic'],
    ['Trading 212', 'trading212'],
  ])('selects %s', async (name, value) => {
    const onSelect = vi.fn();
    render(<ImportSourcePicker open onSelect={onSelect} onClose={vi.fn()} />);
    await userEvent.click(screen.getByRole('button', { name: (text) => text.includes(name) }));
    expect(onSelect).toHaveBeenCalledWith(value);
  });

  it('focuses the first choice first', () => {
    render(<ImportSourcePicker open onSelect={vi.fn()} onClose={vi.fn()} />);
    expect(screen.getAllByRole('button')[0]).toHaveAttribute('data-autofocus');
  });

  it('shows nothing while closed', () => {
    render(<ImportSourcePicker open={false} onSelect={vi.fn()} onClose={vi.fn()} />);
    expect(screen.queryByRole('list')).not.toBeInTheDocument();
  });
});
