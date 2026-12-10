import { useId, useState } from 'react';
import config from '../../../../config/config.json';
import { GOAL_ICONS } from '../../../../icons/helpers/iconSets.js';
import { IconPicker } from '../../../../icons/IconPicker.jsx';
import { PURPOSES } from '../../../../utils/goals.js';
import { Required } from '../../../../shared/components/Required/Required.jsx';
import { useSourceOptions } from '../../hooks/useSourceOptions.js';
import { toSelection, toSources } from '../../utils/sources.js';
import { SourcePicker } from '../SourcePicker/SourcePicker.jsx';
import { GoalField } from './GoalField.jsx';

const { nameMaxLength, descriptionMaxLength, customPurposeMaxLength } = config.goals;

/**
 * Sets up a new goal, or edits one.
 *
 * @param {object} props
 * @param {import('../../../../utils/goals.js').Goal} [props.initial]
 * @param {import('../../../../utils/goals.js').Goal[]} props.goals Every goal, to warn of shares.
 * @param {string} props.submitLabel
 * @param {(details: object, sources: object[]) => Promise<unknown>} props.onSubmit
 */
export function GoalForm({ initial, goals, submitLabel, onSubmit }) {
  const { accounts, error: loadError } = useSourceOptions();
  const [fields, setFields] = useState({
    name: initial?.name ?? '',
    purpose: initial?.purpose ?? PURPOSES[0].value,
    custom_purpose: initial?.custom_purpose ?? '',
    target_amount: initial ? String(initial.target_amount) : '',
    target_date: initial?.target_date ?? '',
    description: initial?.description ?? '',
  });
  const [selection, setSelection] = useState(() => toSelection(initial?.sources));
  const [icon, setIcon] = useState(initial?.icon ?? '');
  const iconLabelId = useId();
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const set = (/** @type {string} */ name) => (/** @type {string} */ value) =>
    setFields((current) => ({ ...current, [name]: value }));

  /** @param {import('react').FormEvent} event */
  const submit = async (event) => {
    event.preventDefault();
    setBusy(true);
    setError('');
    const details = {
      ...fields,
      icon: icon || null,
      target_amount: Number(fields.target_amount),
      target_date: fields.target_date || null,
    };
    try {
      await onSubmit(details, toSources(selection));
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
      setBusy(false);
    }
  };

  return (
    <form className="drawer-form" onSubmit={submit}>
      <p className="muted">Fields marked * are required.</p>
      <GoalField
        label="Name"
        required
        value={fields.name}
        onChange={set('name')}
        maxLength={nameMaxLength}
      />
      <label>
        <span>
          Purpose <Required />
        </span>
        <span className="login-field">
          <select value={fields.purpose} onChange={(event) => set('purpose')(event.target.value)}>
            {PURPOSES.map(({ value, label }) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </span>
      </label>
      {fields.purpose === 'other' && (
        <GoalField
          label="What is it for?"
          required
          value={fields.custom_purpose}
          onChange={set('custom_purpose')}
          maxLength={customPurposeMaxLength}
        />
      )}
      <GoalField
        label="Target amount"
        required
        type="number"
        min="0.01"
        step="any"
        value={fields.target_amount}
        onChange={set('target_amount')}
      />
      <GoalField
        label="Target date"
        type="date"
        value={fields.target_date}
        onChange={set('target_date')}
      />
      <GoalField
        label="Description"
        value={fields.description}
        onChange={set('description')}
        maxLength={descriptionMaxLength}
      />
      <div className="drawer-field">
        <span id={iconLabelId}>Icon</span>
        <IconPicker icons={GOAL_ICONS} value={icon} onChange={setIcon} labelledBy={iconLabelId} />
      </div>
      {accounts ? (
        <SourcePicker
          accounts={accounts}
          selection={selection}
          onChange={setSelection}
          goals={goals}
          goalId={initial?.id}
        />
      ) : (
        <p className="muted" aria-busy={!loadError}>
          {loadError || 'Loading accounts…'}
        </p>
      )}
      {error && (
        <p className="login-error" role="alert">
          {error}
        </p>
      )}
      <div className="profile-actions">
        <button type="submit" className="login-submit profile-save" disabled={busy || !accounts}>
          {submitLabel}
        </button>
      </div>
    </form>
  );
}
