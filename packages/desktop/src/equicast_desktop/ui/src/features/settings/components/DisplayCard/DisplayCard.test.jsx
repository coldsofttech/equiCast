import { describe, expect, it, vi } from 'vitest';
import userEvent from '@testing-library/user-event';
import { render, screen } from '@testing-library/react';
import { DisplayCard } from './DisplayCard.jsx';

describe('DisplayCard', () => {
  it('offers Normal and Slim and reports the choice', async () => {
    const onChange = vi.fn();
    render(<DisplayCard holdingCardStyle="normal" onChange={onChange} />);
    await userEvent.selectOptions(screen.getByLabelText('Holding card style'), 'slim');
    expect(onChange).toHaveBeenCalled();
    expect(screen.getByRole('option', { name: 'Normal' })).toBeInTheDocument();
  });
});
