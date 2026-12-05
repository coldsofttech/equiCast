import { StrictMode } from 'react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render as rtlRender, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { setRecovery } from '../../../../api/users/index.js';
import { useRecoveryQuestions } from '../../../../hooks/useRecoveryQuestions.js';
import { emptyChoices } from '../../../../shared/components/RecoveryQuestions/RecoveryQuestions.jsx';
import { RecoverySetup } from './RecoverySetup.jsx';

vi.mock('../../../../api/users/index.js', () => ({ setRecovery: vi.fn() }));
vi.mock('../../../../hooks/useRecoveryQuestions.js', () => ({ useRecoveryQuestions: vi.fn() }));

const sets = emptyChoices().map((_, i) => [`Set ${i + 1} first`, `Set ${i + 1} second`]);
const user = { id: 7 };

/** @param {import('react').ReactElement} ui */
const render = (ui) => rtlRender(ui, { wrapper: StrictMode });

async function answerAll() {
  for (let i = 1; i <= sets.length; i += 1) {
    await userEvent.type(screen.getByLabelText(`Answer ${i}`), `answer ${i}`);
  }
}

describe('RecoverySetup', () => {
  beforeEach(() => {
    vi.mocked(useRecoveryQuestions).mockReturnValue({ sets, error: '' });
    vi.mocked(setRecovery).mockReset().mockResolvedValue({});
  });

  it('asks for the security questions', () => {
    render(<RecoverySetup user={user} onDone={() => {}} />);
    expect(
      screen.getByRole('heading', { name: 'Set your security questions' }),
    ).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Save and continue' })).toBeEnabled();
  });

  it('saves the choices for the account and finishes', async () => {
    const onDone = vi.fn();
    render(<RecoverySetup user={user} onDone={onDone} />);
    await userEvent.selectOptions(screen.getByLabelText('Question 2'), 'Set 2 second');
    await answerAll();
    await userEvent.click(screen.getByRole('button', { name: 'Save and continue' }));
    expect(setRecovery).toHaveBeenCalledWith(7, [
      { question: 0, answer: 'answer 1' },
      { question: 1, answer: 'answer 2' },
      { question: 0, answer: 'answer 3' },
    ]);
    expect(onDone).toHaveBeenCalledOnce();
  });

  it('shows a failed save and lets the user retry', async () => {
    vi.mocked(setRecovery).mockRejectedValue(new Error('Could not save'));
    const onDone = vi.fn();
    render(<RecoverySetup user={user} onDone={onDone} />);
    await answerAll();
    await userEvent.click(screen.getByRole('button', { name: 'Save and continue' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Could not save');
    expect(screen.getByRole('button', { name: 'Save and continue' })).toBeEnabled();
    expect(onDone).not.toHaveBeenCalled();
  });

  it('shows a failure to load the questions and blocks saving', () => {
    vi.mocked(useRecoveryQuestions).mockReturnValue({ sets: [], error: 'Questions unavailable' });
    render(<RecoverySetup user={user} onDone={() => {}} />);
    expect(screen.getByRole('alert')).toHaveTextContent('Questions unavailable');
    expect(screen.getByRole('button', { name: 'Save and continue' })).toBeDisabled();
  });

  it('has no accessibility violations', async () => {
    const { container } = render(<RecoverySetup user={user} onDone={() => {}} />);
    expect(await axe(container)).toHaveNoViolations();
  });
});
