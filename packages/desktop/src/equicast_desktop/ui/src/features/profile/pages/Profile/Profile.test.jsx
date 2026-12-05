import { StrictMode } from 'react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import config from '../../../../config/config.json';
import {
  changePassword,
  getRecovery,
  setRecovery,
  updateProfile,
} from '../../../../api/users/index.js';
import { useRecoveryQuestions } from '../../../../hooks/useRecoveryQuestions.js';
import { Profile } from './Profile.jsx';

vi.mock('../../../../api/users/index.js', () => ({
  changePassword: vi.fn(),
  getRecovery: vi.fn(),
  setRecovery: vi.fn(),
  updateProfile: vi.fn(),
}));
vi.mock('../../../../hooks/useRecoveryQuestions.js', () => ({ useRecoveryQuestions: vi.fn() }));

const SETS = [
  ['First pet?', 'First car?'],
  ['Birth city?', 'School?'],
  ['Favourite food?', 'Favourite book?'],
];
/** @typedef {{ id: number, username: string, first_name?: string, last_name?: string, picture?: string | null }} User */

/** @type {User} */
const USER = { id: 7, username: 'ada', first_name: 'Ada', last_name: 'Lovelace', picture: null };
const PASSWORD = 'correct-horse';

/** @param {User} [user] */
function setup(user = USER) {
  const onSaved = vi.fn();
  const view = render(
    <StrictMode>
      <Profile user={user} onSaved={onSaved} />
    </StrictMode>,
  );
  return { ...view, onSaved };
}

const picture = (name = 'me.png', type = 'image/png') => new File(['x'], name, { type });

describe('Profile', () => {
  beforeEach(() => {
    vi.mocked(getRecovery).mockResolvedValue({ questions: [] });
    vi.mocked(useRecoveryQuestions).mockReturnValue({ sets: SETS, error: '' });
  });

  afterEach(() => {
    vi.clearAllMocks();
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
  });

  describe('details', () => {
    it('fills the form from the user', () => {
      setup();
      expect(screen.getByLabelText('First name')).toHaveValue('Ada');
      expect(screen.getByLabelText('Last name')).toHaveValue('Lovelace');
      expect(screen.getByLabelText('Username')).toHaveValue('ada');
    });

    it('falls back to blank names when the user has none', () => {
      setup({ id: 7, username: 'ada' });
      expect(screen.getByLabelText('First name')).toHaveValue('');
      expect(screen.getByLabelText('Last name')).toHaveValue('');
    });

    it('limits the photo input to the configured types', () => {
      setup();
      expect(screen.getByLabelText('Change photo')).toHaveAttribute(
        'accept',
        config.profile.pictureTypes.join(','),
      );
    });

    it('saves the edited details, reports them and confirms', async () => {
      const updated = { ...USER, username: 'ada2', first_name: 'Augusta' };
      vi.mocked(updateProfile).mockResolvedValue(updated);
      const { onSaved } = setup();

      await userEvent.clear(screen.getByLabelText('First name'));
      await userEvent.type(screen.getByLabelText('First name'), 'Augusta');
      await userEvent.type(screen.getByLabelText('Username'), '2');
      await userEvent.click(screen.getByRole('button', { name: 'Save changes' }));

      expect(updateProfile).toHaveBeenCalledWith(7, {
        username: 'ada2',
        first_name: 'Augusta',
        last_name: 'Lovelace',
        picture: null,
      });
      expect(onSaved).toHaveBeenCalledWith(updated);
      expect(await screen.findByRole('status')).toHaveTextContent('Saved');
    });

    it('hides the confirmation again once something is edited', async () => {
      vi.mocked(updateProfile).mockResolvedValue(USER);
      setup();
      await userEvent.click(screen.getByRole('button', { name: 'Save changes' }));
      expect(await screen.findByRole('status')).toHaveTextContent('Saved');

      await userEvent.type(screen.getByLabelText('Last name'), 'x');
      expect(screen.queryByRole('status')).not.toBeInTheDocument();
    });

    it('requires a username', () => {
      setup();
      expect(screen.getByLabelText('Username')).toBeRequired();
    });

    it('shows the error when saving fails and does not report a save', async () => {
      vi.mocked(updateProfile).mockRejectedValue(new Error('Username taken'));
      const { onSaved } = setup();
      await userEvent.click(screen.getByRole('button', { name: 'Save changes' }));

      expect(await screen.findByRole('alert')).toHaveTextContent('Username taken');
      expect(onSaved).not.toHaveBeenCalled();
      expect(screen.queryByText('Saved')).not.toBeInTheDocument();
    });

    it('shows a non-Error rejection as text', async () => {
      vi.mocked(updateProfile).mockRejectedValue('offline');
      setup();
      await userEvent.click(screen.getByRole('button', { name: 'Save changes' }));
      expect(await screen.findByRole('alert')).toHaveTextContent('offline');
    });

    it('disables the save button while saving', async () => {
      /** @type {(value: unknown) => void} */
      let finish = () => {};
      vi.mocked(updateProfile).mockReturnValue(new Promise((resolve) => (finish = resolve)));
      setup();
      const save = screen.getByRole('button', { name: 'Save changes' });
      await userEvent.click(save);
      expect(save).toBeDisabled();

      finish(USER);
      await waitFor(() => expect(save).toBeEnabled());
    });
  });

  describe('picture', () => {
    const close = vi.fn();
    const drawImage = vi.fn();
    const context = /** @type {CanvasRenderingContext2D} */ (
      /** @type {unknown} */ ({ drawImage })
    );

    /**
     * @param {number} width
     * @param {number} height
     */
    function stubImage(width, height) {
      vi.stubGlobal('createImageBitmap', vi.fn().mockResolvedValue({ width, height, close }));
      vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(context);
      vi.spyOn(HTMLCanvasElement.prototype, 'toDataURL').mockReturnValue(
        'data:image/png;base64,AAA',
      );
    }

    it('scales a large photo down to the configured size and offers to remove it', async () => {
      stubImage(512, 256);
      setup();
      expect(screen.queryByRole('button', { name: 'Remove' })).not.toBeInTheDocument();

      await userEvent.upload(screen.getByLabelText('Change photo'), picture());

      expect(await screen.findByRole('button', { name: 'Remove' })).toBeInTheDocument();
      expect(drawImage).toHaveBeenCalledWith(
        expect.anything(),
        0,
        0,
        config.profile.pictureSize,
        config.profile.pictureSize / 2,
      );
      expect(close).toHaveBeenCalled();
    });

    it('does not enlarge a small photo', async () => {
      stubImage(64, 32);
      setup();
      await userEvent.upload(screen.getByLabelText('Change photo'), picture());
      await screen.findByRole('button', { name: 'Remove' });
      expect(drawImage).toHaveBeenCalledWith(expect.anything(), 0, 0, 64, 32);
    });

    it('saves the new photo and can remove it again', async () => {
      stubImage(100, 100);
      vi.mocked(updateProfile).mockResolvedValue(USER);
      setup();
      await userEvent.upload(screen.getByLabelText('Change photo'), picture());
      await userEvent.click(await screen.findByRole('button', { name: 'Save changes' }));
      expect(updateProfile).toHaveBeenLastCalledWith(
        7,
        expect.objectContaining({ picture: 'data:image/png;base64,AAA' }),
      );

      await userEvent.click(screen.getByRole('button', { name: 'Remove' }));
      expect(screen.queryByRole('button', { name: 'Remove' })).not.toBeInTheDocument();
      await userEvent.click(screen.getByRole('button', { name: 'Save changes' }));
      expect(updateProfile).toHaveBeenLastCalledWith(7, expect.objectContaining({ picture: null }));
    });

    it('starts with the stored photo', () => {
      setup({ ...USER, picture: 'data:image/png;base64,OLD' });
      expect(screen.getByRole('button', { name: 'Remove' })).toBeInTheDocument();
    });

    it('says so when the file is not an image it can read', async () => {
      vi.stubGlobal('createImageBitmap', vi.fn().mockRejectedValue(new Error('bad')));
      setup();
      await userEvent.upload(screen.getByLabelText('Change photo'), picture());
      expect(await screen.findByRole('alert')).toHaveTextContent(
        'That file is not an image we can read',
      );
      expect(screen.queryByRole('button', { name: 'Remove' })).not.toBeInTheDocument();
    });

    it('says so when the canvas cannot be used', async () => {
      vi.stubGlobal(
        'createImageBitmap',
        vi.fn().mockResolvedValue({ width: 10, height: 10, close }),
      );
      vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(null);
      setup();
      await userEvent.upload(screen.getByLabelText('Change photo'), picture());
      expect(await screen.findByRole('alert')).toHaveTextContent(
        'That file is not an image we can read',
      );
    });
  });

  describe('password', () => {
    /**
     * @param {string} current
     * @param {string} next
     * @param {string} confirm
     */
    async function fill(current, next, confirm) {
      await userEvent.type(screen.getByLabelText(/current password/i), current);
      await userEvent.type(screen.getByLabelText(/^new password/i), next);
      await userEvent.type(screen.getByLabelText(/confirm new password/i), confirm);
    }

    it('requires all three fields and a minimum length for the new one', () => {
      setup();
      for (const name of [/current password/i, /^new password/i, /confirm new password/i]) {
        expect(screen.getByLabelText(name)).toBeRequired();
      }
      expect(screen.getByLabelText(/^new password/i)).toHaveAttribute(
        'minlength',
        String(config.profile.passwordMinLength),
      );
      expect(screen.getByLabelText(/confirm new password/i)).toHaveAttribute(
        'minlength',
        String(config.profile.passwordMinLength),
      );
    });

    it('changes the password and clears the fields', async () => {
      vi.mocked(changePassword).mockResolvedValue({});
      setup();
      await fill('old-password', PASSWORD, PASSWORD);
      await userEvent.click(screen.getByRole('button', { name: 'Update password' }));

      expect(changePassword).toHaveBeenCalledWith(7, 'old-password', PASSWORD);
      expect(await screen.findByText('Password updated')).toBeInTheDocument();
      expect(screen.getByLabelText(/current password/i)).toHaveValue('');
      expect(screen.getByLabelText(/^new password/i)).toHaveValue('');
      expect(screen.getByLabelText(/confirm new password/i)).toHaveValue('');
    });

    it('refuses to send passwords that do not match', async () => {
      setup();
      await fill('old-password', PASSWORD, `${PASSWORD}!`);
      await userEvent.click(screen.getByRole('button', { name: 'Update password' }));

      expect(await screen.findByRole('alert')).toHaveTextContent('The new passwords do not match');
      expect(changePassword).not.toHaveBeenCalled();
    });

    it('shows the error when the change fails and keeps what was typed', async () => {
      vi.mocked(changePassword).mockRejectedValue(new Error('Current password is wrong'));
      setup();
      await fill('old-password', PASSWORD, PASSWORD);
      await userEvent.click(screen.getByRole('button', { name: 'Update password' }));

      expect(await screen.findByRole('alert')).toHaveTextContent('Current password is wrong');
      expect(screen.queryByText('Password updated')).not.toBeInTheDocument();
      expect(screen.getByLabelText(/current password/i)).toHaveValue('old-password');
    });

    it('hides the confirmation again once a field is edited', async () => {
      vi.mocked(changePassword).mockResolvedValue({});
      setup();
      await fill('old-password', PASSWORD, PASSWORD);
      await userEvent.click(screen.getByRole('button', { name: 'Update password' }));
      await screen.findByText('Password updated');

      await userEvent.type(screen.getByLabelText(/current password/i), 'x');
      expect(screen.queryByText('Password updated')).not.toBeInTheDocument();
    });
  });

  describe('security questions', () => {
    it('says they are not set up yet', async () => {
      setup();
      expect(await screen.findByText(/not set up yet/i)).toBeInTheDocument();
      expect(getRecovery).toHaveBeenCalledWith(7);
    });

    it('says they are set and shows the chosen questions when they already exist', async () => {
      vi.mocked(getRecovery).mockResolvedValue({ questions: [1, 0, 1] });
      setup();
      expect(await screen.findByText(/your questions are set/i)).toBeInTheDocument();
      expect(screen.getByLabelText('Question 1')).toHaveValue('1');
      expect(screen.getByLabelText('Question 2')).toHaveValue('0');
      expect(screen.getByLabelText('Answer 1')).toHaveValue('');
    });

    it('does not show the question fields until the question sets arrive', () => {
      vi.mocked(useRecoveryQuestions).mockReturnValue({ sets: [], error: '' });
      setup();
      expect(screen.queryByLabelText('Question 1')).not.toBeInTheDocument();
    });

    it('saves the chosen questions with their answers', async () => {
      vi.mocked(setRecovery).mockResolvedValue({});
      setup();
      await screen.findByText(/not set up yet/i);
      await userEvent.selectOptions(screen.getByLabelText('Question 2'), 'School?');
      await userEvent.type(screen.getByLabelText('Answer 1'), 'Rex');
      await userEvent.type(screen.getByLabelText('Answer 2'), 'Leeds');
      await userEvent.type(screen.getByLabelText('Answer 3'), 'Dune');
      await userEvent.click(screen.getByRole('button', { name: 'Save questions' }));

      expect(setRecovery).toHaveBeenCalledWith(7, [
        { question: 0, answer: 'Rex' },
        { question: 1, answer: 'Leeds' },
        { question: 0, answer: 'Dune' },
      ]);
      expect(await screen.findByText('Security questions saved')).toBeInTheDocument();
      expect(screen.getByText(/your questions are set/i)).toBeInTheDocument();
    });

    it('shows the error when saving fails', async () => {
      vi.mocked(setRecovery).mockRejectedValue(new Error('Answers too short'));
      setup();
      await screen.findByText(/not set up yet/i);
      await userEvent.type(screen.getByLabelText('Answer 1'), 'a');
      await userEvent.type(screen.getByLabelText('Answer 2'), 'b');
      await userEvent.type(screen.getByLabelText('Answer 3'), 'c');
      await userEvent.click(screen.getByRole('button', { name: 'Save questions' }));

      expect(await screen.findByRole('alert')).toHaveTextContent('Answers too short');
      expect(screen.queryByText('Security questions saved')).not.toBeInTheDocument();
    });

    it('shows the error when the current questions cannot be loaded', async () => {
      vi.mocked(getRecovery).mockRejectedValue(new Error('Could not load questions'));
      setup();
      expect(await screen.findByRole('alert')).toHaveTextContent('Could not load questions');
    });

    it('shows the error when the question sets cannot be loaded', () => {
      vi.mocked(useRecoveryQuestions).mockReturnValue({ sets: [], error: 'Sets unavailable' });
      setup();
      expect(screen.getByRole('alert')).toHaveTextContent('Sets unavailable');
    });
  });

  it('has no accessibility violations', async () => {
    vi.mocked(getRecovery).mockResolvedValue({ questions: [] });
    const { container } = setup();
    await screen.findByText(/not set up yet/i);
    expect(await axe(container)).toHaveNoViolations();
  });
});
