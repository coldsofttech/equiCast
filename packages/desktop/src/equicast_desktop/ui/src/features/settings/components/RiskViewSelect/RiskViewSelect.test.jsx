import { describe, expect, it, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { RiskViewSelect } from './RiskViewSelect.jsx';

const api = vi.hoisted(() => ({ getLicense: vi.fn() }));
vi.mock('../../../../api/license/index.js', () => api);

const show = (unlocked) => {
  api.getLicense.mockResolvedValue({ features: [{ id: 'risk', unlocked }] });
  render(<RiskViewSelect value="single" onChange={() => {}} />);
};

describe('RiskViewSelect', () => {
  it('keeps Composition for Pro', () => {
    show(false);
    expect(screen.getByRole('option', { name: 'Composition (Pro)' })).toBeDisabled();
  });

  it('allows Composition with a license', async () => {
    show(true);
    await waitFor(() => expect(screen.getByRole('option', { name: 'Composition' })).toBeEnabled());
  });
});
