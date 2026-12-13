import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, expect, test, vi } from 'vitest';
import { getLicense, requestLicense, setLicense } from '../../../../api/license/index.js';
import { LicenseCard } from './LicenseCard.jsx';

vi.mock('../../../../api/license/index.js');

const none = {
  addons_installed: true,
  active: false,
  status: null,
  features: [],
  types: [
    { id: 'trial', name: 'Trial' },
    { id: 'pro', name: 'Pro' },
  ],
};

beforeEach(() => {
  vi.resetAllMocks();
  getLicense.mockResolvedValue(none);
});

test('offers a request and a key without add-ons, and reports the refusal', async () => {
  getLicense.mockResolvedValue({ ...none, addons_installed: false });
  setLicense.mockRejectedValue(new Error('No add-ons installed.'));
  render(<LicenseCard />);
  expect(await screen.findByRole('button', { name: 'Generate device ID' })).toBeInTheDocument();
  await userEvent.click(screen.getByRole('tab', { name: 'Activate' }));
  await userEvent.type(screen.getByLabelText('Or paste the key'), 'abc');
  await userEvent.click(screen.getByRole('button', { name: 'Activate' }));
  expect(await screen.findByRole('alert')).toHaveTextContent('No add-ons installed.');
});

test('activates a key and shows what it unlocks', async () => {
  setLicense.mockResolvedValue({
    ...none,
    active: true,
    type: 'pro',
    status: 'ok',
    features: [{ id: 'diversification', name: 'Diversification', unlocked: true }],
  });
  render(<LicenseCard />);
  await userEvent.type(await screen.findByLabelText('Or paste the key'), 'abc');
  await userEvent.click(screen.getByRole('button', { name: 'Activate' }));
  expect(setLicense).toHaveBeenCalledWith('abc');
  expect(await screen.findByRole('row', { name: 'Diversification Unlocked' })).toBeInTheDocument();
});

test('activates the key inside a chosen license file', async () => {
  setLicense.mockResolvedValue(none);
  render(<LicenseCard />);
  const file = new File(['ECLIC1.abc\n'], 'mine.eclic');
  await userEvent.upload(await screen.findByLabelText(/Choose license file/), file);
  await waitFor(() => expect(setLicense).toHaveBeenCalledWith('ECLIC1.abc'));
});

test('generates the device ID for a request', async () => {
  requestLicense.mockResolvedValue({
    email: 'a@example.com',
    subject: 'request',
    device_hash: 'abc123',
    message: 'm',
  });
  render(<LicenseCard />);
  await userEvent.click(await screen.findByRole('tab', { name: 'Request a license' }));
  await userEvent.click(screen.getByRole('button', { name: 'Generate device ID' }));
  expect(requestLicense).toHaveBeenCalledWith('trial');
  expect(await screen.findByText('abc123')).toBeInTheDocument();
});
