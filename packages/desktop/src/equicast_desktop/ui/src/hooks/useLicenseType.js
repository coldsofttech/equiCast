import { createContext, useContext } from 'react';

/** @type {import('react').Context<'trial' | 'pro' | null>} */
export const LicenseContext = createContext(null);

/** The type of license in use: null when there is none or it is not known yet. */
export const useLicenseType = () => useContext(LicenseContext);
