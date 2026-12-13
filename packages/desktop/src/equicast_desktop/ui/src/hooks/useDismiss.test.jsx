import { describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen } from '@testing-library/react';
import { useRef } from 'react';
import { useDismiss } from './useDismiss.js';

/**
 * @param {object} props
 * @param {boolean} props.open
 * @param {() => void} props.close
 * @param {{ closeOnEscape?: boolean }} [props.options]
 */
function Popover({ open, close, options }) {
  const ref = useRef(null);
  useDismiss(open, ref, close, options);
  return (
    <div>
      <div ref={ref}>
        <button type="button">inside</button>
      </div>
      <button type="button">outside</button>
    </div>
  );
}

describe('useDismiss', () => {
  it('closes on Escape and on a press outside', () => {
    const close = vi.fn();
    render(<Popover open close={close} />);
    fireEvent.keyDown(document, { key: 'Escape' });
    fireEvent.mouseDown(screen.getByText('outside'));
    expect(close).toHaveBeenCalledTimes(2);
  });

  it('ignores a press inside and other keys', () => {
    const close = vi.fn();
    render(<Popover open close={close} />);
    fireEvent.mouseDown(screen.getByText('inside'));
    fireEvent.keyDown(document, { key: 'a' });
    expect(close).not.toHaveBeenCalled();
  });

  it('does nothing while closed', () => {
    const close = vi.fn();
    render(<Popover open={false} close={close} />);
    fireEvent.keyDown(document, { key: 'Escape' });
    fireEvent.mouseDown(screen.getByText('outside'));
    expect(close).not.toHaveBeenCalled();
  });

  it('can leave Escape alone', () => {
    const close = vi.fn();
    render(<Popover open close={close} options={{ closeOnEscape: false }} />);
    fireEvent.keyDown(document, { key: 'Escape' });
    expect(close).not.toHaveBeenCalled();
    fireEvent.mouseDown(screen.getByText('outside'));
    expect(close).toHaveBeenCalledTimes(1);
  });
});
