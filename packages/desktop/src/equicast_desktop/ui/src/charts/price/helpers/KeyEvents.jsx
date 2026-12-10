import './KeyEvents.css';
import { useEffect, useRef } from 'react';
import { BsX } from 'react-icons/bs';
import { EVENT_KINDS, eventDetails, eventTitle, isUpcoming, tone } from './keyEvents.js';

/** @typedef {import('./keyEvents.js').KeyEvent} KeyEvent */
/** @typedef {import('./keyEvents.js').PlacedMarker} PlacedMarker */

/** @param {string} date */
const dayLabel = (date) =>
  new Date(`${date}T00:00:00Z`).toLocaleDateString(undefined, {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    timeZone: 'UTC',
  });

/**
 * What a marker says to a screen reader and in the native tooltip.
 *
 * @param {PlacedMarker} marker
 */
function markerLabel(marker) {
  if (marker.events.length > 1) {
    return `${marker.events.length} key events around ${dayLabel(marker.events[0].date)}`;
  }
  const [event] = marker.events;
  return `${eventTitle(event)}, ${dayLabel(event.date)}`;
}

/**
 * The mark for one event: a circle for earnings, a triangle for ratings, a square for splits.
 *
 * @param {{ event: KeyEvent }} props
 */
function Glyph({ event }) {
  const hollow = isUpcoming(event);
  const className = `key-event key-event-${tone(event)}${hollow ? ' key-event-upcoming' : ''}`;
  if (event.type === 'rating') {
    const up = event.action === 'up';
    const down = event.action === 'down';
    const points = down ? '-6,-4 6,-4 0,6' : up ? '-6,5 6,5 0,-6' : '0,-6 6,0 0,6 -6,0';
    return <polygon className={className} points={points} />;
  }
  if (event.type === 'split') {
    return <rect className={className} x="-5" y="-5" width="10" height="10" rx="2" />;
  }
  return <circle className={className} r="6" />;
}

/**
 * The strip of key-event markers under the plot. Each marker can be focused and opened with the
 * keyboard; `strip` is where the strip's centre line sits in the chart's own coordinates.
 *
 * @param {{
 *   markers: PlacedMarker[],
 *   strip: number,
 *   left: number,
 *   right: number,
 *   openId: string | null,
 *   onOpen: (id: string | null) => void,
 * }} props
 */
export function EventMarkers({ markers, strip, left, right, openId, onOpen }) {
  return (
    <g className="key-events">
      <line className="key-events-rail" x1={left} x2={right} y1={strip} y2={strip} />
      {markers.map((marker) => {
        const merged = marker.events.length > 1;
        return (
          <g
            key={marker.id}
            className="key-event-marker"
            transform={`translate(${marker.x.toFixed(1)} ${strip})`}
            role="button"
            tabIndex={0}
            aria-label={markerLabel(marker)}
            aria-expanded={openId === marker.id}
            onClick={() => onOpen(openId === marker.id ? null : marker.id)}
            onKeyDown={(event) => {
              if (event.key === 'Enter' || event.key === ' ') {
                event.preventDefault();
                onOpen(openId === marker.id ? null : marker.id);
              }
            }}
          >
            <title>{markerLabel(marker)}</title>
            {merged ? (
              <>
                <circle className="key-event key-event-flat key-event-count" r="9" />
                <text className="key-event-number" textAnchor="middle" dy="3.5">
                  {marker.events.length}
                </text>
              </>
            ) : (
              <Glyph event={marker.events[0]} />
            )}
          </g>
        );
      })}
    </g>
  );
}

/**
 * The type filters and the colour key, shown while key events are switched on.
 *
 * @param {{
 *   counts: Record<string, number>,
 *   kinds: Set<string>,
 *   onToggle: (type: string) => void,
 * }} props
 */
export function EventFilters({ counts, kinds, onToggle }) {
  // `type` always comes from the configured event kinds.
  /** @param {string} type */
  // eslint-disable-next-line security/detect-object-injection
  const countOf = (type) => counts[type] ?? 0;

  return (
    <div className="key-events-filters" role="group" aria-label="Key event types">
      {EVENT_KINDS.map(({ type, label }) => (
        <button
          key={type}
          type="button"
          className="key-events-filter"
          aria-pressed={kinds.has(type)}
          disabled={countOf(type) === 0}
          onClick={() => onToggle(type)}
        >
          <span className={`key-events-swatch key-events-swatch-${type}`} aria-hidden="true" />
          {label}
          <span className="key-events-count">{countOf(type)}</span>
        </button>
      ))}
      <span className="key-events-key muted">
        <span className="key-events-tone key-events-tone-up" aria-hidden="true" /> good news
        <span className="key-events-tone key-events-tone-down" aria-hidden="true" /> bad news
        <span className="key-events-tone key-events-tone-upcoming" aria-hidden="true" /> upcoming
      </span>
    </div>
  );
}

/**
 * The details of the events behind one marker, anchored over it.
 *
 * @param {{ marker: PlacedMarker, position: number, onClose: () => void }} props
 */
export function EventPopover({ marker, position, onClose }) {
  const closeRef = useRef(/** @type {HTMLButtonElement | null} */ (null));

  useEffect(() => {
    closeRef.current?.focus();
    /** @param {KeyboardEvent} event */
    const onKey = (event) => {
      if (event.key === 'Escape') onClose();
    };
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [onClose]);

  return (
    <div
      className="key-event-popover"
      role="dialog"
      aria-label="Key event details"
      style={{ left: `${position}%` }}
    >
      <button
        ref={closeRef}
        type="button"
        className="key-event-popover-close"
        aria-label="Close key event details"
        onClick={onClose}
      >
        <BsX aria-hidden="true" />
      </button>
      <ul>
        {marker.events.map((event, index) => (
          // Events have no id of their own; the list never reorders while it is open.
          <li key={`${event.type}-${event.date}-${index}`}>
            <p className="key-event-popover-title">
              <span
                className={`key-events-tone key-events-tone-${tone(event)}`}
                aria-hidden="true"
              />
              {eventTitle(event)}
            </p>
            <p className="muted">{dayLabel(event.date)}</p>
            <dl>
              {eventDetails(event).map(([label, value]) => (
                <div key={label}>
                  <dt>{label}</dt>
                  <dd>{value}</dd>
                </div>
              ))}
            </dl>
          </li>
        ))}
      </ul>
    </div>
  );
}
