import { describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { PieActions } from './PieActions.jsx';

describe('PieActions', () => {
  it.each([
    ['Import', 'onImport'],
    ['Export', 'onExport'],
    ['Edit allocations', 'onEditAllocations'],
    ['Edit pie', 'onEditPie'],
  ])('%s calls its handler', async (label, handler) => {
    const handlers = {
      onImport: vi.fn(),
      onExport: vi.fn(),
      onEditAllocations: vi.fn(),
      onEditPie: vi.fn(),
    };
    render(<PieActions {...handlers} />);
    await userEvent.click(screen.getByRole('button', { name: label }));
    Object.entries(handlers).forEach(([name, fn]) => {
      if (name === handler) expect(fn).toHaveBeenCalledOnce();
      else expect(fn).not.toHaveBeenCalled();
    });
  });
});
