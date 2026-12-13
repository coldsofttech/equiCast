import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { ProNote } from './ProNote.jsx';

describe('ProNote', () => {
  it('says what Pro adds', () => {
    render(<ProNote>the industry breakdown.</ProNote>);
    expect(screen.getByText(/Available with Pro: the industry breakdown/)).toBeTruthy();
  });
});
