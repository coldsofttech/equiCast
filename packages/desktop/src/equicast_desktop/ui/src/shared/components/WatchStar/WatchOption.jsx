import { BsStarFill } from 'react-icons/bs';
import { Icon } from '../../../icons/Icon.jsx';

/**
 * One list of the picker.
 * @param {object} props
 * @param {import('./watchStore.js').List} props.list
 * @param {boolean} props.checked Whether the list holds the instrument.
 * @param {boolean} props.disabled
 * @param {(checked: boolean) => void} props.onChange
 */
export function WatchOption({ list, checked, disabled, onChange }) {
  return (
    <li>
      <label className="watch-picker-row">
        <input
          type="checkbox"
          aria-label={list.is_default ? `${list.name} (default)` : list.name}
          checked={checked}
          disabled={disabled}
          onChange={(event) => onChange(event.target.checked)}
        />
        <span className="watch-picker-icon">{list.icon && <Icon name={list.icon} />}</span>
        <span className="watch-picker-name">
          {list.name}
          {list.is_default && <BsStarFill role="img" aria-label="Default" title="Default" />}
        </span>
        <span className="muted">{list.item_count}</span>
      </label>
    </li>
  );
}
