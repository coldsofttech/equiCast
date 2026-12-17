import { lazyPage } from './utils/lazyPage.js';

export const AccountDetail = lazyPage(
  () => import('./features/accounts/pages/AccountDetail/AccountDetail.jsx'),
  'AccountDetail',
);
export const PieDetail = lazyPage(
  () => import('./features/accounts/pages/PieDetail/PieDetail.jsx'),
  'PieDetail',
);
export const Accounts = lazyPage(
  () => import('./features/accounts/pages/Accounts/Accounts.jsx'),
  'Accounts',
);
export const Help = lazyPage(() => import('./features/help/pages/Help/Help.jsx'), 'Help');
export const GlobalSettings = lazyPage(
  () => import('./features/settings/pages/GlobalSettings/GlobalSettings.jsx'),
  'GlobalSettings',
);
export const LicensePlans = lazyPage(
  () => import('./features/settings/pages/LicensePlans/LicensePlans.jsx'),
  'LicensePlans',
);
export const SignedInSettings = lazyPage(
  () => import('./features/settings/pages/SignedInSettings/SignedInSettings.jsx'),
  'SignedInSettings',
);
export const Goals = lazyPage(() => import('./features/goals/pages/Goals/Goals.jsx'), 'Goals');
export const GoalDetail = lazyPage(
  () => import('./features/goals/pages/GoalDetail/GoalDetail.jsx'),
  'GoalDetail',
);
export const Dashboard = lazyPage(
  () => import('./features/dashboard/pages/Dashboard/Dashboard.jsx'),
  'Dashboard',
);
export const HoldingDetail = lazyPage(
  () => import('./features/holdings/pages/HoldingDetail/HoldingDetail.jsx'),
  'HoldingDetail',
);
export const Profile = lazyPage(
  () => import('./features/profile/pages/Profile/Profile.jsx'),
  'Profile',
);
export const Screener = lazyPage(
  () => import('./features/screener/pages/Screener/Screener.jsx'),
  'Screener',
);
export const Watchlists = lazyPage(
  () => import('./features/watchlists/pages/Watchlists/Watchlists.jsx'),
  'Watchlists',
);
export const RecoverySetup = lazyPage(
  () => import('./features/auth/pages/RecoverySetup/RecoverySetup.jsx'),
  'RecoverySetup',
);
export const Import = lazyPage(
  () => import('./features/accounts/pages/Import/Import.jsx'),
  'Import',
);
export const ImportReview = lazyPage(
  () => import('./features/accounts/pages/ImportReview/ImportReview.jsx'),
  'ImportReview',
);
export const Settings = lazyPage(
  () => import('./features/settings/pages/Settings/Settings.jsx'),
  'Settings',
);
