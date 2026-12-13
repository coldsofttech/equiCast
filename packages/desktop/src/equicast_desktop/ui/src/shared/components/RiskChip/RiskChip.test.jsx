import { StrictMode } from 'react';
import { describe, expect, it } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { RiskChip } from './RiskChip.jsx';

const risk = {
  level: 6,
  name: 'High',
  description: 'Individual shares.',
  volatility: 22.4,
  drawdown: 31.2,
  beta: 1.08,
  window: { start: '2021-12-06', end: '2026-12-07' },
  reason: 'volatility',
  limited_data: false,
  type_label: 'Individual shares',
  lowest_level: 4,
  highest_level: 7,
};

/** Renders the chip and opens its details. @param {object} body */
async function open(body) {
  const view = render(
    <StrictMode>
      <RiskChip risk={body} />
    </StrictMode>,
  );
  await userEvent.click(screen.getByRole('button', { name: /^Risk:/ }));
  return view;
}

describe('RiskChip', () => {
  it.each([
    [1, 'Minimal', 'low'],
    [4, 'Moderate', 'medium'],
    [6, 'High', 'high'],
  ])('marks level %i (%s) as %s', async (level, name, group) => {
    const { container } = await open({ ...risk, level, name });
    expect(screen.getByRole('button')).toHaveAccessibleName(`Risk: ${name}, level ${level} of 7`);
    expect(container.querySelector('.risk')).toHaveAttribute('data-group', group);
  });

  it('shows the figures, type range and disclaimer', async () => {
    const { container } = await open(risk);
    expect(screen.getByText('22.4% a year')).toBeInTheDocument();
    expect(screen.getByText('31.2%')).toBeInTheDocument();
    expect(screen.getByText('Individual shares: levels 4 to 7.')).toBeInTheDocument();
    expect(screen.getByText(/not a regulated risk indicator/)).toBeInTheDocument();
    expect(await axe(container)).toHaveNoViolations();
  });

  it('explains a fixed level', async () => {
    await open({
      ...risk,
      level: 7,
      name: 'Very high',
      reason: 'fixed',
      type_label: 'Crypto, futures, leveraged or inverse',
      lowest_level: 7,
    });
    expect(screen.getByText(/always has the same level/)).toBeInTheDocument();
    expect(screen.getByText(/: always level 7\./)).toBeInTheDocument();
  });

  it('says why an instrument is not rated', async () => {
    await open({
      level: null,
      name: 'Not rated',
      reason: 'no_history',
      limited_data: true,
    });
    expect(screen.getByRole('button')).toHaveAccessibleName('Risk: Not rated');
    expect(screen.getByText('Why not rated')).toBeInTheDocument();
    expect(screen.getByText('There is no price history to measure.')).toBeInTheDocument();
  });

  it('flags limited data', async () => {
    await open({ ...risk, reason: 'typical', limited_data: true });
    expect(screen.getByText('Limited data')).toBeInTheDocument();
  });

  it('closes on Escape and returns focus to the chip', async () => {
    await open(risk);
    await userEvent.keyboard('{Escape}');
    expect(screen.queryByRole('group', { name: 'Risk details' })).not.toBeInTheDocument();
    expect(screen.getByRole('button')).toHaveFocus();
  });
});
