import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { expect, it, vi } from 'vitest';
import { NoteCell } from './NoteCell.jsx';

it('saves a note on pressing Enter', async () => {
  const onSave = vi.fn();
  render(<NoteCell symbol="AAPL" note="" onSave={onSave} />);
  await userEvent.type(screen.getByLabelText('Note for AAPL'), 'Wait{Enter}');
  expect(onSave).toHaveBeenCalledWith('Wait');
});
