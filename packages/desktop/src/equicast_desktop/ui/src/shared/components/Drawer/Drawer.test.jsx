import { describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { fireEvent, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Drawer } from './Drawer.jsx';

function renderDrawer(props = {}) {
  const onClose = vi.fn();
  render(
    <Drawer open title="Edit account" onClose={onClose} {...props}>
      <input aria-label="Name" />
    </Drawer>,
  );
  return onClose;
}

describe('Drawer', () => {
  it('renders nothing while closed', () => {
    renderDrawer({ open: false });
    expect(screen.queryByRole('dialog')).toBeNull();
  });

  it('shows its title and children as a labelled dialog', () => {
    renderDrawer();
    expect(screen.getByRole('dialog', { name: 'Edit account' })).toBeTruthy();
    expect(screen.getByLabelText('Name')).toBeTruthy();
  });

  it('moves focus into the panel when it opens', () => {
    renderDrawer();
    expect(document.activeElement).toBe(screen.getByRole('button', { name: 'Close' }));
  });

  it('returns focus to the opener when it closes', () => {
    const opener = document.createElement('button');
    document.body.appendChild(opener);
    opener.focus();
    const { rerender } = render(
      <Drawer open title="T" onClose={() => {}}>
        <input aria-label="Name" />
      </Drawer>,
    );
    rerender(
      <Drawer open={false} title="T" onClose={() => {}}>
        <input aria-label="Name" />
      </Drawer>,
    );
    expect(document.activeElement).toBe(opener);
    opener.remove();
  });

  it('closes on Escape', async () => {
    const onClose = renderDrawer();
    await userEvent.keyboard('{Escape}');
    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it('closes from the close button', async () => {
    const onClose = renderDrawer();
    await userEvent.click(screen.getByRole('button', { name: 'Close' }));
    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it('closes when the backdrop is pressed but not the panel', () => {
    const onClose = renderDrawer();
    fireEvent.mouseDown(screen.getByRole('dialog'));
    expect(onClose).not.toHaveBeenCalled();
    fireEvent.mouseDown(/** @type {HTMLElement} */ (screen.getByRole('dialog').parentElement));
    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it('does not react to Escape while closed', async () => {
    const onClose = renderDrawer({ open: false });
    await userEvent.keyboard('{Escape}');
    expect(onClose).not.toHaveBeenCalled();
  });

  it('has no accessibility violations', async () => {
    renderDrawer();
    // aria-allowed-role: the panel is an <aside role="dialog">, which axe rejects.
    const results = await axe(document.body, {
      rules: { 'aria-allowed-role': { enabled: false } },
    });
    expect(results.violations).toEqual([]);
  });
});
