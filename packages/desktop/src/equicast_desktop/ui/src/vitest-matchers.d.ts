import '@testing-library/jest-dom/vitest';
import type { AxeMatchers } from 'vitest-axe/matchers';

// vitest-axe still augments the old `Vi` namespace, so extend vitest's own interfaces here.
declare module 'vitest' {
  interface Assertion extends AxeMatchers {}
  interface AsymmetricMatchersContaining extends AxeMatchers {}
}
