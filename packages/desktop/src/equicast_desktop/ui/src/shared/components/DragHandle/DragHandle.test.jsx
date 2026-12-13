import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { DragHandle } from './DragHandle.jsx';

it('steps with the arrow keys', async () => {
  const onStep = vi.fn();
  const { container } = render(
    <DragHandle name="AAPL" onDragStart={vi.fn()} onDragEnd={vi.fn()} onStep={onStep} />,
  );
  expect(await axe(container)).toHaveNoViolations();
  screen.getByRole('button', { name: 'Move AAPL' }).focus();
  await userEvent.keyboard('{ArrowDown}{ArrowUp}');
  expect(onStep.mock.calls.map(([step]) => step)).toEqual([1, -1]);
});
