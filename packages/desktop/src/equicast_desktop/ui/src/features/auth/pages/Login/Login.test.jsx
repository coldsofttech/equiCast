import { StrictMode } from 'react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render as rtlRender, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { authStatus, login, recoveryPrompt, verifyRecovery } from '../../../../api/auth/index.js';
import { Login } from './Login.jsx';

vi.mock('../../../../api/auth/index.js', () => ({
  authStatus: vi.fn(),
  login: vi.fn(),
  register: vi.fn(),
  recoveryPrompt: vi.fn(),
  verifyRecovery: vi.fn(),
  resetPassword: vi.fn(),
}));
vi.mock('../../../../hooks/useRecoveryQuestions.js', () => ({
  useRecoveryQuestions: () => ({ sets: [], error: '' }),
}));

/** @param {import('react').ReactElement} ui */
const render = (ui) => rtlRender(ui, { wrapper: StrictMode });

describe('Login', () => {
  beforeEach(() => {
    vi.mocked(authStatus)
      .mockReset()
      .mockResolvedValue({
        registered: true,
        usernames: ['ada'],
        profiles: [{ username: 'ada', picture: '' }],
      });
    vi.mocked(login).mockReset();
    vi.mocked(recoveryPrompt).mockReset();
    vi.mocked(verifyRecovery).mockReset();
  });

  it('renders nothing until the account status is known', () => {
    vi.mocked(authStatus).mockReturnValue(new Promise(() => {}));
    const { container } = render(<Login onSignedIn={() => {}} />);
    expect(container).toBeEmptyDOMElement();
  });

  it('offers the registered account as a tile', async () => {
    render(<Login onSignedIn={() => {}} />);
    expect(await screen.findByRole('heading', { name: 'Welcome back' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'ada' })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Continue' })).not.toBeInTheDocument();
  });

  it('opens on create account when nobody is registered', async () => {
    vi.mocked(authStatus).mockResolvedValue({ registered: false });
    render(<Login onSignedIn={() => {}} />);
    expect(await screen.findByRole('heading', { name: 'Create your account' })).toBeInTheDocument();
    expect(screen.getByRole('tab', { name: 'Create account' })).toHaveAttribute(
      'aria-selected',
      'true',
    );
  });

  it('signs in the picked account', async () => {
    const user = { name: 'ada' };
    vi.mocked(login).mockResolvedValue(user);
    const onSignedIn = vi.fn();
    render(<Login onSignedIn={onSignedIn} />);
    await userEvent.click(await screen.findByRole('button', { name: 'ada' }));
    await userEvent.type(screen.getByLabelText('Password'), 'secret');
    await userEvent.click(screen.getByRole('button', { name: 'Continue' }));
    expect(login).toHaveBeenCalledWith('ada', 'secret');
    expect(onSignedIn).toHaveBeenCalledWith(user);
  });

  it('shows a failed sign in', async () => {
    vi.mocked(login).mockRejectedValue(new Error('Wrong password'));
    render(<Login onSignedIn={() => {}} />);
    await userEvent.click(await screen.findByRole('button', { name: 'ada' }));
    await userEvent.type(screen.getByLabelText('Password'), 'nope');
    await userEvent.click(screen.getByRole('button', { name: 'Continue' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Wrong password');
  });

  it('shows a failed status call', async () => {
    vi.mocked(authStatus).mockRejectedValue(new Error('offline'));
    render(<Login onSignedIn={() => {}} />);
    expect(await screen.findByRole('alert')).toHaveTextContent('offline');
  });

  it('walks through password recovery and returns to sign in', async () => {
    vi.mocked(recoveryPrompt).mockResolvedValue({
      questions: ['First pet?', 'Street?', 'Teacher?'],
    });
    vi.mocked(verifyRecovery).mockResolvedValue({});
    render(<Login onSignedIn={() => {}} />);
    await userEvent.click(await screen.findByRole('button', { name: 'ada' }));
    await userEvent.click(screen.getByRole('button', { name: 'Forgot password?' }));
    expect(await screen.findByRole('heading', { name: 'Reset your password' })).toBeInTheDocument();
    for (const question of ['First pet?', 'Street?', 'Teacher?']) {
      await userEvent.type(screen.getByLabelText(question), 'answer');
    }
    await userEvent.click(screen.getByRole('button', { name: 'Verify answers' }));
    expect(await screen.findByLabelText('Confirm new password')).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Back to sign in' }));
    expect(screen.getByRole('heading', { name: 'Welcome back' })).toBeInTheDocument();
  });

  it('opens the app settings from the gear when given a handler', async () => {
    const onOpenSettings = vi.fn();
    render(<Login onSignedIn={() => {}} onOpenSettings={onOpenSettings} />);
    await userEvent.click(await screen.findByRole('button', { name: 'App settings' }));
    expect(onOpenSettings).toHaveBeenCalledOnce();
  });

  it('hides the gear without a handler', async () => {
    render(<Login onSignedIn={() => {}} />);
    await screen.findByRole('heading', { name: 'Welcome back' });
    expect(screen.queryByRole('button', { name: 'App settings' })).not.toBeInTheDocument();
  });

  it('has no accessibility violations', async () => {
    const { container } = render(<Login onSignedIn={() => {}} onOpenSettings={() => {}} />);
    await screen.findByRole('heading', { name: 'Welcome back' });
    expect(await axe(container)).toHaveNoViolations();
  });
});
