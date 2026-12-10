/** Marks a mandatory field; the input's own `required` tells assistive technology. */
export function Required() {
  return (
    <span className="required-mark" aria-hidden="true">
      *
    </span>
  );
}
