import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { TableFilter } from './TableFilter.jsx';
import { TablePager } from './TablePager.jsx';

it('reports what is typed and the page asked for', async () => {
  const onChange = vi.fn();
  const onPage = vi.fn();
  const { container } = render(
    <>
      <TableFilter value="" onChange={onChange} />
      <TablePager page={0} pages={2} onPage={onPage} />
    </>,
  );
  expect(await axe(container)).toHaveNoViolations();
  await userEvent.type(screen.getByRole('searchbox'), 'a');
  await userEvent.click(screen.getByRole('button', { name: 'Next' }));
  expect(onChange).toHaveBeenCalledWith('a');
  expect(onPage).toHaveBeenCalledWith(1);
});
