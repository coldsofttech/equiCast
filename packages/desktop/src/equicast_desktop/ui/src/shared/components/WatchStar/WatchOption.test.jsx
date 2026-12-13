import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { WatchOption } from './WatchOption.jsx';

it('names the list, marks the default and reports a tick', async () => {
  const onChange = vi.fn();
  const list = { id: 1, name: 'Tech', is_default: true, item_count: 3 };
  const { container } = render(
    <ul>
      <WatchOption list={list} checked={false} disabled={false} onChange={onChange} />
    </ul>,
  );
  expect(await axe(container)).toHaveNoViolations();
  expect(screen.getByRole('img', { name: 'Default' })).toBeInTheDocument();
  await userEvent.click(screen.getByRole('checkbox', { name: 'Tech (default)' }));
  expect(onChange).toHaveBeenCalledWith(true);
});
