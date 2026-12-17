import { render } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { SkeletonBlock } from './SkeletonBlock.jsx';

describe('SkeletonBlock', () => {
  it('is hidden from assistive technology and sized as asked', () => {
    const { container } = render(<SkeletonBlock width="40%" height="2rem" radius="50%" />);
    const bar = container.querySelector('.skeleton-block');
    expect(bar).toHaveAttribute('aria-hidden', 'true');
    expect(bar.style.width).toBe('40%');
    expect(bar.style.height).toBe('2rem');
    expect(bar.style.borderRadius).toBe('50%');
  });
});
