import './Segmented.css';

/**
 * A choice between a few options, shown side by side.
 *
 * @param {object} props
 * @param {string} props.label What is being chosen.
 * @param {string} props.value
 * @param {[string, string][]} props.options Each option's value and text.
 * @param {(value: string) => void} props.onChange
 */
export function Segmented({ label, value, options, onChange }) {
  return (
    <span className="segmented" role="group" aria-label={label}>
      {options.map(([option, text]) => (
        <button
          key={option}
          type="button"
          aria-pressed={option === value}
          onClick={() => onChange(option)}
        >
          {text}
        </button>
      ))}
    </span>
  );
}
