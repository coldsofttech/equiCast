import { describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { DataStatus } from './DataStatus.jsx';

const IDLE = { state: 'idle', done: 0, total: 0, ready: 29576, last_completed: null };
const RUNNING = { state: 'running', phase: 'prices', done: 1200, total: 30000, ready: 0 };

describe('DataStatus', () => {
  it('renders nothing before the first status arrives', () => {
    const { container } = render(<DataStatus status={null} onRefresh={vi.fn()} />);
    expect(container).toBeEmptyDOMElement();
  });

  it('shows the error when there is no status to fall back on', async () => {
    const { container } = render(
      <DataStatus status={null} error="Could not reach the API" onRefresh={vi.fn()} />,
    );
    expect(screen.getByRole('alert')).toHaveTextContent('Could not reach the API');
    expect(await axe(container)).toHaveNoViolations();
  });

  it('shows the progress of a running refresh', async () => {
    const { container } = render(<DataStatus status={RUNNING} onRefresh={vi.fn()} />);
    expect(screen.getByRole('status')).toHaveTextContent('Downloading prices… 1,200 of 30,000');
    expect(await axe(container)).toHaveNoViolations();
  });

  it('names the phase of a running refresh', () => {
    render(<DataStatus status={{ ...RUNNING, phase: 'profiles' }} onRefresh={vi.fn()} />);
    expect(screen.getByRole('status')).toHaveTextContent('Looking up websites and growth…');
  });

  it('falls back to the prices label for an unknown phase', () => {
    render(<DataStatus status={{ ...RUNNING, phase: 'mystery' }} onRefresh={vi.fn()} />);
    expect(screen.getByRole('status')).toHaveTextContent('Downloading prices…');
  });

  it('shows the time left while paused', () => {
    render(
      <DataStatus status={{ ...RUNNING, phase: 'waiting', resume_in: 75 }} onRefresh={vi.fn()} />,
    );
    expect(screen.getByRole('status')).toHaveTextContent('Paused, resuming in 1:15…');
  });

  it('explains a rate limit and offers to try again', async () => {
    const onRefresh = vi.fn();
    const { container } = render(
      <DataStatus
        status={{ ...IDLE, state: 'failed', rate_limited: true }}
        onRefresh={onRefresh}
      />,
    );
    expect(screen.getByRole('alert')).toHaveTextContent('Yahoo Finance is limiting requests');
    await userEvent.click(screen.getByRole('button', { name: 'Try again' }));
    expect(onRefresh).toHaveBeenCalledTimes(1);
    expect(await axe(container)).toHaveNoViolations();
  });

  it('shows the reason for any other failure', () => {
    render(
      <DataStatus status={{ ...IDLE, state: 'failed', error: 'Disk full' }} onRefresh={vi.fn()} />,
    );
    const alert = screen.getByRole('alert');
    expect(alert).toHaveTextContent('The data refresh stopped');
    expect(alert).toHaveTextContent('Disk full. The data downloaded so far is kept.');
  });

  it('offers the first download when nothing is stored yet', async () => {
    const onRefresh = vi.fn();
    render(<DataStatus status={{ ...IDLE, ready: 0 }} onRefresh={onRefresh} />);
    expect(screen.getByRole('status')).toHaveTextContent('The data has not been downloaded yet.');
    await userEvent.click(screen.getByRole('button', { name: 'Download now' }));
    expect(onRefresh).toHaveBeenCalledTimes(1);
  });

  it('summarises the stored data, with the update time when known', async () => {
    const { container, rerender } = render(<DataStatus status={IDLE} onRefresh={vi.fn()} />);
    expect(screen.getByRole('status')).toHaveTextContent(/^29,576 securities$/);
    expect(await axe(container)).toHaveNoViolations();

    rerender(
      <DataStatus
        status={{ ...IDLE, last_completed: '2026-11-29T17:39:41Z' }}
        onRefresh={vi.fn()}
      />,
    );
    expect(screen.getByRole('status')).toHaveTextContent(/^29,576 securities · updated /);

    rerender(<DataStatus status={{ ...IDLE, in_scope: 2596 }} hidingSome onRefresh={vi.fn()} />);
    expect(screen.getByRole('status')).toHaveTextContent(/^2,596 securities in your scope$/);
  });
});
