import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import {
  checkUser,
  endSession,
  expireSession,
  onSessionExpired,
  sessionToken,
  startSession,
} from './session.js';

const expired = vi.fn();

beforeEach(() => {
  expired.mockReset();
  onSessionExpired(expired);
  startSession('tok', 7);
});

afterEach(() => {
  endSession();
  onSessionExpired(null);
});

describe('session', () => {
  it('holds the token while signed in and drops it on sign-out', () => {
    expect(sessionToken()).toBe('tok');
    endSession();
    expect(sessionToken()).toBeNull();
  });

  it('ends the session and tells the listener when its own token expires', () => {
    expireSession('tok');
    expect(sessionToken()).toBeNull();
    expect(expired).toHaveBeenCalledOnce();
  });

  it.each([['stale'], [null]])('ignores an expiry for token %s', (sent) => {
    expireSession(sent);
    expect(sessionToken()).toBe('tok');
    expect(expired).not.toHaveBeenCalled();
  });

  it('does not fail when nobody is listening', () => {
    onSessionExpired(null);
    expect(() => expireSession('tok')).not.toThrow();
    expect(sessionToken()).toBeNull();
  });

  it('ends the session when the API answers for another user', () => {
    checkUser(8);
    expect(sessionToken()).toBeNull();
    expect(expired).toHaveBeenCalledOnce();
  });

  it.each([[7], [undefined]])('keeps the session for user %s', (id) => {
    checkUser(id);
    expect(sessionToken()).toBe('tok');
    expect(expired).not.toHaveBeenCalled();
  });

  it('ignores a user check when nobody is signed in', () => {
    endSession();
    checkUser(8);
    expect(expired).not.toHaveBeenCalled();
  });
});
