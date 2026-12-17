import { beforeEach, describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { updatePie } from '../../../../api/accounts/index.js';
import { EditPieModal } from './EditPieModal.jsx';

vi.mock('../../../../api/accounts/index.js', () => ({ updatePie: vi.fn() }));
vi.mock('../../../../shared/components/Spotlight/Spotlight.jsx', () => ({
  Spotlight: ({ open, label, children }) =>
    open ? <div aria-label={label}>{children}</div> : null,
}));
vi.mock('../PieForm/PieForm.jsx', () => ({
  PieForm: ({ initial, submitLabel, onSubmit }) => (
    <button type="button" onClick={() => onSubmit({ name: `${initial.name}!` }).catch(() => {})}>
      {submitLabel}
    </button>
  ),
}));

const pie = { id: 9, name: 'Tech', description: '', icon: null };

beforeEach(() => {
  vi.mocked(updatePie).mockReset();
});

describe('EditPieModal', () => {
  it('saves the pie, hands over the result and closes', async () => {
    vi.mocked(updatePie).mockResolvedValue(/** @type {any} */ ({ id: 9, name: 'Tech!' }));
    const onSaved = vi.fn();
    const onClose = vi.fn();
    render(<EditPieModal open accountId={4} pie={pie} onClose={onClose} onSaved={onSaved} />);
    await userEvent.click(screen.getByRole('button', { name: 'Save changes' }));
    expect(updatePie).toHaveBeenCalledWith(4, 9, { name: 'Tech!' });
    expect(onSaved).toHaveBeenCalledWith({ id: 9, name: 'Tech!' });
    expect(onClose).toHaveBeenCalledOnce();
  });

  it('stays open when saving fails', async () => {
    vi.mocked(updatePie).mockRejectedValue(new Error('nope'));
    const onSaved = vi.fn();
    const onClose = vi.fn();
    render(<EditPieModal open accountId={4} pie={pie} onClose={onClose} onSaved={onSaved} />);
    await userEvent.click(screen.getByRole('button', { name: 'Save changes' }));
    expect(onSaved).not.toHaveBeenCalled();
    expect(onClose).not.toHaveBeenCalled();
  });
});
