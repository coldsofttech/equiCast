import { describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { RecoveryAnswers } from './RecoveryAnswers.jsx';

const prompt = ['First pet?', 'Birth town?'];

describe('RecoveryAnswers', () => {
  it('shows an input per question', () => {
    render(<RecoveryAnswers prompt={prompt} answers={['rex', '']} onChange={() => {}} />);
    expect(screen.getByLabelText('First pet?')).toHaveValue('rex');
    expect(screen.getByLabelText('Birth town?')).toHaveValue('');
  });

  it('changes only the edited answer', async () => {
    const onChange = vi.fn();
    render(<RecoveryAnswers prompt={prompt} answers={['rex', '']} onChange={onChange} />);
    await userEvent.type(screen.getByLabelText('Birth town?'), 'x');
    expect(onChange).toHaveBeenCalledWith(['rex', 'x']);
  });

  it('has no accessibility violations', async () => {
    const { container } = render(
      <RecoveryAnswers prompt={prompt} answers={['', '']} onChange={() => {}} />,
    );
    expect(await axe(container)).toHaveNoViolations();
  });
});
