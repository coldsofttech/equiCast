import { beforeEach, describe, expect, it, vi } from 'vitest';
import { act, renderHook, waitFor } from '@testing-library/react';
import { authStatus, login, recoveryPrompt, verifyRecovery } from '../../../api/auth/index.js';
import { useLogin } from './useLogin.js';

vi.mock('../../../api/auth/index.js', () => ({
  authStatus: vi.fn(),
  login: vi.fn(),
  register: vi.fn(),
  recoveryPrompt: vi.fn(),
  verifyRecovery: vi.fn(),
  resetPassword: vi.fn(),
}));
vi.mock('../../../hooks/useRecoveryQuestions.js', () => ({
  useRecoveryQuestions: () => ({ sets: [['a'], ['b'], ['c']], error: '' }),
}));

const event = { preventDefault: () => {} };

describe('useLogin', () => {
  beforeEach(() => {
    vi.mocked(authStatus)
      .mockReset()
      .mockResolvedValue({
        registered: true,
        usernames: ['ada'],
        profiles: [{ username: 'ada', picture: 'p.png' }],
      });
  });

  it('starts in sign in mode for a registered install', async () => {
    const { result } = renderHook(() => useLogin(vi.fn()));
    expect(result.current.mode).toBeNull();
    await waitFor(() => expect(result.current.mode).toBe('signin'));
    expect(result.current.picking).toBe(true);
    expect(result.current.awaitingPick).toBe(true);
    expect(result.current.pictures).toEqual({ ada: 'p.png' });
  });

  it('starts in create mode when nobody is registered', async () => {
    vi.mocked(authStatus).mockResolvedValue({ registered: false });
    const { result } = renderHook(() => useLogin(vi.fn()));
    await waitFor(() => expect(result.current.creating).toBe(true));
  });

  it('reports a failed status call', async () => {
    vi.mocked(authStatus).mockRejectedValue(new Error('offline'));
    const { result } = renderHook(() => useLogin(vi.fn()));
    await waitFor(() => expect(result.current.error).toBe('offline'));
  });

  it('signs in the picked account', async () => {
    const user = { name: 'ada' };
    vi.mocked(login).mockResolvedValue(user);
    const onSignedIn = vi.fn();
    const { result } = renderHook(() => useLogin(onSignedIn));
    await waitFor(() => expect(result.current.mode).toBe('signin'));
    act(() => result.current.pick('ada'));
    act(() => result.current.setPassword('secret'));
    await act(() => result.current.submit(event));
    expect(login).toHaveBeenCalledWith('ada', 'secret');
    expect(onSignedIn).toHaveBeenCalledWith(user);
  });

  it('shows a failed sign in', async () => {
    vi.mocked(login).mockRejectedValue(new Error('Wrong password'));
    const { result } = renderHook(() => useLogin(vi.fn()));
    await waitFor(() => expect(result.current.mode).toBe('signin'));
    await act(() => result.current.submit(event));
    expect(result.current.error).toBe('Wrong password');
    expect(result.current.busy).toBe(false);
  });

  it('walks through recovery and rejects mismatched passwords', async () => {
    vi.mocked(recoveryPrompt).mockResolvedValue({ questions: ['q1', 'q2', 'q3'] });
    vi.mocked(verifyRecovery).mockResolvedValue({});
    const { result } = renderHook(() => useLogin(vi.fn()));
    await waitFor(() => expect(result.current.mode).toBe('signin'));
    act(() => result.current.pick('ada'));
    await act(() => result.current.forgot());
    expect(result.current.recovering).toBe(true);
    expect(result.current.prompt).toEqual(['q1', 'q2', 'q3']);
    await act(() => result.current.submit(event));
    expect(result.current.verified).toBe(true);
    act(() => result.current.setPassword('one-password'));
    act(() => result.current.setConfirm('another-password'));
    await act(() => result.current.submit(event));
    expect(result.current.error).toBe('The new passwords do not match');
    act(() => result.current.backToSignIn());
    expect(result.current.mode).toBe('signin');
    expect(result.current.verified).toBe(false);
  });
});
