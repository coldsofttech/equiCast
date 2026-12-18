import { describe, expect, it, vi } from 'vitest';
import { request } from '../core/api.js';
import { listAccountsWithToday } from './accountsToday.js';

vi.mock('../core/api.js', () => ({ request: vi.fn().mockResolvedValue([]) }));

describe('listAccountsWithToday', () => {
  it('asks for the accounts with their change since the previous close', async () => {
    await listAccountsWithToday();
    expect(request).toHaveBeenCalledWith('/users/me/accounts?include=today');
  });
});
