import { describe, expect, it } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ScopeHelp } from './ScopeHelp.jsx';

describe('ScopeHelp', () => {
  it('starts closed and opens to explain that a security matches any rule', async () => {
    render(<ScopeHelp />);

    expect(screen.getByText('How do rules work?').closest('details')).not.toHaveAttribute('open');

    await userEvent.click(screen.getByText('How do rules work?'));

    expect(screen.getByText('How do rules work?').closest('details')).toHaveAttribute('open');
    expect(screen.getByRole('heading', { name: 'Rules add up' })).toBeVisible();
  });

  it('has no accessibility violations', async () => {
    const { container } = render(<ScopeHelp />);

    expect(await axe(container)).toHaveNoViolations();
  });
});
