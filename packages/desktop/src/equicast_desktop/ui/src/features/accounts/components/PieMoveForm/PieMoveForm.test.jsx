import { describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { PieMoveForm } from './PieMoveForm.jsx';

const options = [
  { symbol: 'AAPL', quantity: 4 },
  { symbol: 'MSFT', quantity: 10 },
];

function renderForm(props = {}) {
  const onSubmit = vi.fn(async () => {});
  const view = render(
    <PieMoveForm mode="import" options={options} onSubmit={onSubmit} {...props} />,
  );
  return { ...view, onSubmit };
}

const percentBox = () => screen.getByRole('textbox', { name: 'Percentage of the quantity held' });

describe('PieMoveForm', () => {
  it('starts on the first holding at 100% and has no accessibility violations', async () => {
    const { container } = renderForm();
    expect(screen.getByRole('combobox', { name: 'Holding' })).toHaveValue('AAPL');
    expect(percentBox()).toHaveValue('100');
    expect(screen.getByText('Moves about 4 of 4.')).toBeInTheDocument();
    expect(await axe(container)).toHaveNoViolations();
  });

  it('submits the chosen holding and percentage', async () => {
    const user = userEvent.setup();
    const { onSubmit } = renderForm();
    await user.selectOptions(screen.getByRole('combobox', { name: 'Holding' }), 'MSFT');
    await user.clear(percentBox());
    await user.type(percentBox(), '25.5');
    expect(screen.getByText('Moves about 2.55 of 10.')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Import into pie' }));
    expect(onSubmit).toHaveBeenCalledWith({ symbol: 'MSFT', percent: 25.5 });
  });

  it('labels the button for the mode', () => {
    renderForm({ mode: 'export' });
    expect(screen.getByRole('button', { name: 'Export to account' })).toBeInTheDocument();
  });

  it.each(['0', '100.5', '1.234', 'abc', ''])('disables the button for "%s"', async (text) => {
    const user = userEvent.setup();
    renderForm();
    await user.clear(percentBox());
    if (text) await user.type(percentBox(), text);
    expect(screen.getByRole('button', { name: 'Import into pie' })).toBeDisabled();
    expect(percentBox()).toHaveAttribute('aria-invalid', 'true');
  });

  it('shows the error when the move fails and lets the user retry', async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn().mockRejectedValue(new Error('there is no AAPL quantity to move'));
    renderForm({ onSubmit });
    await user.click(screen.getByRole('button', { name: 'Import into pie' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('there is no AAPL quantity to move');
    expect(screen.getByRole('button', { name: 'Import into pie' })).toBeEnabled();
  });

  it.each([
    ['import', /no holding with a quantity to move into the pie/],
    ['export', /no holding with a quantity to move into the account/],
  ])('explains when there is nothing to %s', (mode, message) => {
    renderForm({ mode, options: [] });
    expect(screen.getByText(message)).toBeInTheDocument();
    expect(screen.queryByRole('button')).not.toBeInTheDocument();
  });
});
