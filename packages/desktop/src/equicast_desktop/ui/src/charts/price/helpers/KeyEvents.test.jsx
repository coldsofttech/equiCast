import { describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { EventFilters, EventMarkers, EventPopover } from './KeyEvents.jsx';

const beat = {
  type: 'earnings',
  date: '2024-01-02',
  reported_eps: 1.6,
  eps_estimate: 1.5,
  surprise_pct: 6.29,
};
const upgrade = {
  type: 'rating',
  date: '2024-01-02',
  action: 'up',
  firm: 'Acme',
  from_grade: 'Hold',
  to_grade: 'Buy',
};

function markers(events) {
  return [{ id: '0-2024-01-02', x: 50, events }];
}

function renderMarkers(props) {
  return render(
    <svg>
      <EventMarkers strip={10} left={0} right={100} openId={null} onOpen={() => {}} {...props} />
    </svg>,
  );
}

describe('EventMarkers', () => {
  it('names a marker after its event and date', () => {
    renderMarkers({ markers: markers([beat]) });
    expect(screen.getByRole('button', { name: /^Earnings beat, .*2024/ })).toBeInTheDocument();
  });

  it('numbers a marker that merges several events', () => {
    renderMarkers({ markers: markers([beat, upgrade]) });
    expect(screen.getByRole('button', { name: /^2 key events around/ })).toBeInTheDocument();
    expect(screen.getByText('2')).toBeInTheDocument();
  });

  it('opens a marker on click, and closes it when already open', async () => {
    const onOpen = vi.fn();
    const { rerender } = renderMarkers({ markers: markers([beat]), onOpen });
    await userEvent.click(screen.getByRole('button'));
    expect(onOpen).toHaveBeenLastCalledWith('0-2024-01-02');
    rerender(
      <svg>
        <EventMarkers
          markers={markers([beat])}
          strip={10}
          left={0}
          right={100}
          openId="0-2024-01-02"
          onOpen={onOpen}
        />
      </svg>,
    );
    expect(screen.getByRole('button')).toHaveAttribute('aria-expanded', 'true');
    await userEvent.click(screen.getByRole('button'));
    expect(onOpen).toHaveBeenLastCalledWith(null);
  });

  it('opens a marker from the keyboard', async () => {
    const onOpen = vi.fn();
    renderMarkers({ markers: markers([beat]), onOpen });
    screen.getByRole('button').focus();
    await userEvent.keyboard('{Enter}');
    await userEvent.keyboard(' ');
    expect(onOpen).toHaveBeenCalledTimes(2);
  });

  it('has no accessibility violations', async () => {
    const { container } = renderMarkers({ markers: markers([beat]) });
    expect(await axe(container)).toHaveNoViolations();
  });
});

describe('EventFilters', () => {
  const counts = { earnings: 2, rating: 0 };

  it('shows a button per type with its count, disabled when there is none', () => {
    render(<EventFilters counts={counts} kinds={new Set(['earnings'])} onToggle={() => {}} />);
    expect(screen.getByRole('button', { name: /^Earnings/ })).toHaveAttribute(
      'aria-pressed',
      'true',
    );
    expect(screen.getByRole('button', { name: /^Earnings/ })).toHaveTextContent('2');
    expect(screen.getByRole('button', { name: /^Ratings/ })).toBeDisabled();
    expect(screen.getByRole('button', { name: /^Splits/ })).toBeDisabled();
  });

  it('toggles a type', async () => {
    const onToggle = vi.fn();
    render(<EventFilters counts={counts} kinds={new Set()} onToggle={onToggle} />);
    await userEvent.click(screen.getByRole('button', { name: /^Earnings/ }));
    expect(onToggle).toHaveBeenCalledWith('earnings');
  });

  it('has no accessibility violations', async () => {
    const { container } = render(
      <EventFilters counts={counts} kinds={new Set(['earnings'])} onToggle={() => {}} />,
    );
    expect(await axe(container)).toHaveNoViolations();
  });
});

describe('EventPopover', () => {
  it('lists each event with its title and details', () => {
    render(<EventPopover marker={{ events: [beat, upgrade] }} position={40} onClose={() => {}} />);
    expect(screen.getByRole('dialog', { name: 'Key event details' })).toBeInTheDocument();
    expect(screen.getByText('Earnings beat')).toBeInTheDocument();
    expect(screen.getByText('Upgrade · Acme')).toBeInTheDocument();
    expect(screen.getByText('EPS actual')).toBeInTheDocument();
    expect(screen.getByText('Hold → Buy')).toBeInTheDocument();
  });

  it('focuses the close button and closes from it or with Escape', async () => {
    const onClose = vi.fn();
    render(<EventPopover marker={{ events: [beat] }} position={40} onClose={onClose} />);
    const close = screen.getByRole('button', { name: 'Close key event details' });
    expect(close).toHaveFocus();
    await userEvent.click(close);
    await userEvent.keyboard('{Escape}');
    expect(onClose).toHaveBeenCalledTimes(2);
  });

  it('has no accessibility violations', async () => {
    const { container } = render(
      <EventPopover marker={{ events: [beat] }} position={40} onClose={() => {}} />,
    );
    expect(await axe(container)).toHaveNoViolations();
  });
});
