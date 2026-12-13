import { describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import config from '../../../../config/config.json';
import { PieForm } from './PieForm.jsx';

function renderForm(props = {}) {
  const onSubmit = vi.fn(async () => {});
  const view = render(<PieForm submitLabel="Add pie" onSubmit={onSubmit} {...props} />);
  return { ...view, onSubmit };
}

describe('PieForm', () => {
  it('starts empty and has no accessibility violations', async () => {
    const { container } = renderForm();
    expect(screen.getByRole('textbox', { name: /Name/ })).toHaveValue('');
    expect(screen.getByRole('textbox', { name: 'Description' })).toHaveValue('');
    expect(await axe(container)).toHaveNoViolations();
  });

  it('limits the text fields to the configured lengths', () => {
    renderForm();
    expect(screen.getByRole('textbox', { name: /Name/ })).toHaveAttribute(
      'maxlength',
      String(config.accounts.nameMaxLength),
    );
    expect(screen.getByRole('textbox', { name: 'Description' })).toHaveAttribute(
      'maxlength',
      String(config.accounts.descriptionMaxLength),
    );
  });

  it('submits what was entered', async () => {
    const user = userEvent.setup();
    const { onSubmit } = renderForm();
    await user.type(screen.getByRole('textbox', { name: /Name/ }), 'Growth');
    await user.type(screen.getByRole('textbox', { name: 'Description' }), 'Tech and AI');
    await user.click(screen.getByRole('button', { name: 'Add pie' }));
    expect(onSubmit).toHaveBeenCalledWith({
      name: 'Growth',
      description: 'Tech and AI',
      icon: null,
    });
  });

  it('does not submit without a name', async () => {
    const user = userEvent.setup();
    const { onSubmit } = renderForm();
    await user.click(screen.getByRole('button', { name: 'Add pie' }));
    expect(onSubmit).not.toHaveBeenCalled();
  });

  it('shows a failed save and lets the user try again', async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn().mockRejectedValueOnce(new Error('Name already used'));
    renderForm({ onSubmit });
    await user.type(screen.getByRole('textbox', { name: /Name/ }), 'Growth');
    await user.click(screen.getByRole('button', { name: 'Add pie' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Name already used');
    expect(screen.getByRole('button', { name: 'Add pie' })).toBeEnabled();
  });

  it('shows a non-Error rejection as text', async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn().mockRejectedValueOnce('offline');
    renderForm({ onSubmit });
    await user.type(screen.getByRole('textbox', { name: /Name/ }), 'Growth');
    await user.click(screen.getByRole('button', { name: 'Add pie' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('offline');
  });
});
