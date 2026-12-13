import { describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { fireEvent, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import config from '../../../config/config.json';
import { RecoveryQuestions, emptyChoices } from './RecoveryQuestions.jsx';

const SETS = [
  ['First pet?', 'First car?'],
  ['Birth city?', 'School?'],
  ['Favourite food?', 'Favourite book?'],
];

describe('emptyChoices', () => {
  it('returns one blank choice per question set, on the first question', () => {
    expect(emptyChoices()).toEqual([
      { question: 0, answer: '' },
      { question: 0, answer: '' },
      { question: 0, answer: '' },
    ]);
  });

  it('returns a fresh array each time', () => {
    expect(emptyChoices()).not.toBe(emptyChoices());
  });
});

describe('RecoveryQuestions', () => {
  it('renders a question select and an answer field for every set', () => {
    render(<RecoveryQuestions sets={SETS} value={emptyChoices()} onChange={() => {}} />);
    expect(screen.getAllByRole('combobox')).toHaveLength(3);
    expect(screen.getAllByRole('textbox')).toHaveLength(3);
    expect(screen.getByLabelText('Question 2')).toBeInTheDocument();
    expect(screen.getByLabelText('Answer 3')).toBeInTheDocument();
  });

  it('lists the questions of each set and shows the selected one', () => {
    const value = [
      { question: 1, answer: '' },
      { question: 0, answer: '' },
      { question: 0, answer: '' },
    ];
    render(<RecoveryQuestions sets={SETS} value={value} onChange={() => {}} />);
    const first = screen.getByLabelText('Question 1');
    expect(first).toHaveValue('1');
    expect(screen.getByRole('option', { name: 'First car?' })).toBeInTheDocument();
    expect(screen.getByRole('option', { name: 'School?' })).toBeInTheDocument();
  });

  it('shows the current answers', () => {
    const value = [
      { question: 0, answer: 'Rex' },
      { question: 0, answer: '' },
      { question: 0, answer: '' },
    ];
    render(<RecoveryQuestions sets={SETS} value={value} onChange={() => {}} />);
    expect(screen.getByLabelText('Answer 1')).toHaveValue('Rex');
  });

  it('reports a changed question as a number and leaves the other choices alone', async () => {
    const onChange = vi.fn();
    const value = emptyChoices();
    render(<RecoveryQuestions sets={SETS} value={value} onChange={onChange} />);
    await userEvent.selectOptions(screen.getByLabelText('Question 2'), 'School?');
    expect(onChange).toHaveBeenCalledWith([
      { question: 0, answer: '' },
      { question: 1, answer: '' },
      { question: 0, answer: '' },
    ]);
    expect(value[1].question).toBe(0);
  });

  it('reports a changed answer and keeps the chosen question', () => {
    const onChange = vi.fn();
    const value = [
      { question: 0, answer: '' },
      { question: 0, answer: '' },
      { question: 1, answer: '' },
    ];
    render(<RecoveryQuestions sets={SETS} value={value} onChange={onChange} />);
    fireEvent.change(screen.getByLabelText('Answer 3'), { target: { value: 'Dune' } });
    expect(onChange).toHaveBeenCalledWith([
      { question: 0, answer: '' },
      { question: 0, answer: '' },
      { question: 1, answer: 'Dune' },
    ]);
  });

  it('requires every answer and caps its length from the config', () => {
    render(<RecoveryQuestions sets={SETS} value={emptyChoices()} onChange={() => {}} />);
    for (const answer of screen.getAllByRole('textbox')) {
      expect(answer).toBeRequired();
      expect(answer).toHaveAttribute('maxlength', String(config.recovery.answerMaxLength));
      expect(answer).toHaveAttribute('autocomplete', 'off');
    }
  });

  it('has no accessibility violations', async () => {
    const { container } = render(
      <RecoveryQuestions sets={SETS} value={emptyChoices()} onChange={() => {}} />,
    );
    expect(await axe(container)).toHaveNoViolations();
  });
});
