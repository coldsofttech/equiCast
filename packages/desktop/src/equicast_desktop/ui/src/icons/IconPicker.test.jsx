import { describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { IconPicker } from './IconPicker.jsx';

const ICONS = [
  { key: 'bs:BsBank', label: 'Bank' },
  { key: 'bs:BsCoin', label: 'Coin' },
  { key: 'bs:BsGem', label: 'Gem' },
];

function setup(props = {}) {
  const onChange = vi.fn();
  const user = userEvent.setup();
  const view = render(
    <>
      <span id="label">Icon</span>
      <IconPicker icons={ICONS} value="" onChange={onChange} labelledBy="label" {...props} />
    </>,
  );
  return { onChange, user, ...view };
}

describe('IconPicker', () => {
  it('shows the selected icon name, or "No icon" when empty', () => {
    const { rerender } = setup();
    expect(screen.getByRole('combobox', { name: 'Icon' })).toHaveTextContent('No icon');
    rerender(<IconPicker icons={ICONS} value="bs:BsCoin" onChange={() => {}} labelledBy="label" />);
    expect(screen.getByRole('combobox')).toHaveTextContent('Coin');
  });

  it('is closed until opened, then lists "No icon" first and every icon', async () => {
    const { user } = setup();
    const trigger = screen.getByRole('combobox');
    expect(screen.queryByRole('listbox')).not.toBeInTheDocument();
    expect(trigger).toHaveAttribute('aria-expanded', 'false');

    await user.click(trigger);
    expect(trigger).toHaveAttribute('aria-expanded', 'true');
    const options = screen.getAllByRole('option');
    expect(options.map((option) => option.textContent)).toEqual(['No icon', 'Bank', 'Coin', 'Gem']);
  });

  it('marks the current value as selected', async () => {
    const { user } = setup({ value: 'bs:BsCoin' });
    await user.click(screen.getByRole('combobox'));
    expect(screen.getByRole('option', { name: 'Coin' })).toHaveAttribute('aria-selected', 'true');
    expect(screen.getByRole('option', { name: 'Bank' })).toHaveAttribute('aria-selected', 'false');
  });

  it('reports the clicked icon and closes', async () => {
    const { user, onChange } = setup();
    await user.click(screen.getByRole('combobox'));
    await user.click(screen.getByRole('option', { name: 'Gem' }));
    expect(onChange).toHaveBeenCalledWith('bs:BsGem');
    expect(screen.queryByRole('listbox')).not.toBeInTheDocument();
  });

  it('reports an empty key for "No icon"', async () => {
    const { user, onChange } = setup({ value: 'bs:BsCoin' });
    await user.click(screen.getByRole('combobox'));
    await user.click(screen.getByRole('option', { name: 'No icon' }));
    expect(onChange).toHaveBeenCalledWith('');
  });

  it('moves with the arrow keys and picks with Enter', async () => {
    const { user, onChange } = setup();
    screen.getByRole('combobox').focus();
    await user.keyboard('{ArrowDown}'); // opens on the selected option
    await user.keyboard('{ArrowDown}{ArrowDown}');
    expect(screen.getByRole('combobox')).toHaveAttribute(
      'aria-activedescendant',
      screen.getByRole('option', { name: 'Coin' }).id,
    );
    await user.keyboard('{Enter}');
    expect(onChange).toHaveBeenCalledWith('bs:BsCoin');
  });

  it('jumps with Home and End and stops at the ends', async () => {
    const { user } = setup({ value: 'bs:BsCoin' });
    screen.getByRole('combobox').focus();
    await user.keyboard('{ArrowDown}{End}{ArrowDown}');
    expect(screen.getByRole('combobox')).toHaveAttribute(
      'aria-activedescendant',
      screen.getByRole('option', { name: 'Gem' }).id,
    );
    await user.keyboard('{Home}{ArrowUp}');
    expect(screen.getByRole('combobox')).toHaveAttribute(
      'aria-activedescendant',
      screen.getByRole('option', { name: 'No icon' }).id,
    );
  });

  it('closes on Escape without letting it reach a parent', async () => {
    const onParentKeyDown = vi.fn();
    const user = userEvent.setup();
    render(
      // eslint-disable-next-line jsx-a11y/no-static-element-interactions -- stands in for a drawer
      <div onKeyDown={onParentKeyDown}>
        <IconPicker icons={ICONS} value="" onChange={() => {}} />
      </div>,
    );
    await user.click(screen.getByRole('combobox'));
    await user.keyboard('{Escape}');
    expect(screen.queryByRole('listbox')).not.toBeInTheDocument();
    expect(onParentKeyDown).not.toHaveBeenCalled();
  });

  it('closes when clicking outside', async () => {
    const { user } = setup();
    await user.click(screen.getByRole('combobox'));
    await user.click(document.body);
    expect(screen.queryByRole('listbox')).not.toBeInTheDocument();
  });

  it('has no accessibility violations, open or closed', async () => {
    const { container, user } = setup();
    expect(await axe(container)).toHaveNoViolations();
    await user.click(screen.getByRole('combobox'));
    expect(await axe(container)).toHaveNoViolations();
  });
});
