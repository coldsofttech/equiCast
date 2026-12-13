import { describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { SourcePicker } from './SourcePicker.jsx';

const ACCOUNTS = [{ id: 7, name: 'ISA', pies: [{ id: 3, name: 'Growth' }] }];

describe('SourcePicker', () => {
  it('ticks a whole account at 100 percent', async () => {
    const onChange = vi.fn();
    render(<SourcePicker accounts={ACCOUNTS} selection={{}} onChange={onChange} goals={[]} />);
    await userEvent.click(screen.getByRole('checkbox', { name: 'ISA' }));
    expect(onChange).toHaveBeenCalledWith({
      'account:7': { share_type: 'percent', share_value: '100' },
    });
  });

  it('rules out a pie of a ticked account and warns past the whole', () => {
    const share = { share_type: 'percent', share_value: '80' };
    const other = {
      id: 1,
      status: 'active',
      sources: [{ account_id: 7, pie_id: null, share_type: 'percent', share_value: 50 }],
    };
    render(
      <SourcePicker
        accounts={ACCOUNTS}
        selection={{ 'account:7': share }}
        onChange={() => {}}
        goals={[other]}
      />,
    );
    expect(screen.getByRole('checkbox', { name: 'Growth' })).toBeDisabled();
    expect(screen.getByRole('status')).toHaveTextContent('already claim 50% of ISA');
  });
});
