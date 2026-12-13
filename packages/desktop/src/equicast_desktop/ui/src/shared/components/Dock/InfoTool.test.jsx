import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { LicenseContext } from '../../../hooks/useLicenseType.js';
import { InfoTool } from './InfoTool.jsx';

async function open(license) {
  render(
    <LicenseContext.Provider value={license}>
      <InfoTool />
    </LicenseContext.Provider>,
  );
  await userEvent.click(screen.getByRole('button', { name: 'About equiCast data' }));
  return screen.getByRole('tooltip');
}

describe('InfoTool', () => {
  it('shows the data disclaimers without legal links or a license note', async () => {
    const popover = await open(null);
    expect(popover).toHaveTextContent('equiCast · V1');
    expect(popover).toHaveTextContent('reused for up to a day');
    expect(popover).not.toHaveTextContent('licence covers');
    expect(screen.queryByRole('link')).not.toBeInTheDocument();
  });

  it.each([
    ['trial', 'Your Trial licence'],
    ['pro', 'Your Pro licence'],
  ])('says what a %s license does not cover', async (license, start) => {
    const popover = await open(license);
    expect(popover).toHaveTextContent(start);
    expect(popover).toHaveTextContent('not affiliated with or endorsed by Yahoo');
  });
});
