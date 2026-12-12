import { useState } from 'react';
import config from '../../../../config/config.json';
import { readText } from './readText.js';

const { fileExtension, maxFileBytes } = config.license;

/**
 * Takes a license key, from a license file or pasted.
 * @param {object} props
 * @param {boolean} props.busy
 * @param {(key: string) => Promise<boolean>} props.onSave Resolves to whether the key was taken.
 * @param {(message: string) => void} props.onError
 */
export function LicenseActivate({ busy, onSave, onError }) {
  const [key, setKey] = useState('');

  async function chooseFile(event) {
    const input = event.target;
    const file = input.files?.[0];
    // Cleared so that choosing the same file again is noticed.
    input.value = '';
    if (!file) return;
    if (file.size > maxFileBytes) return onError('That file is too large to be a license file.');
    let text;
    try {
      text = await readText(file);
    } catch {
      return onError('Could not read that file.');
    }
    if (!text.trim()) return onError('That file is empty.');
    await onSave(text.trim());
  }

  async function submit(event) {
    event.preventDefault();
    if (await onSave(key.trim())) setKey('');
  }

  return (
    <div className="license-activate">
      <label className="license-drop">
        <span className="button-text button-primary">Choose license file</span>
        <span className="muted">The {fileExtension} file you were sent</span>
        <input
          type="file"
          className="visually-hidden"
          accept={fileExtension}
          disabled={busy}
          onChange={chooseFile}
        />
      </label>
      <form onSubmit={submit} className="license-paste">
        <label htmlFor="license-key">Or paste the key</label>
        <textarea
          id="license-key"
          rows={3}
          spellCheck={false}
          placeholder="ECLIC1.…"
          value={key}
          onChange={(event) => setKey(event.target.value)}
        />
        <button type="submit" className="profile-button" disabled={busy || !key.trim()}>
          Activate
        </button>
      </form>
    </div>
  );
}
