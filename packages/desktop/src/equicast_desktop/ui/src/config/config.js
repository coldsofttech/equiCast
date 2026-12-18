import core from './core.config.json';
import screener from './screener.config.json';
import auth from './auth.config.json';
import license from './license.config.json';
import profile from './profile.config.json';
import goals from './goals.config.json';
import watchlists from './watchlists.config.json';
import accounts from './accounts.config.json';
import holdings from './holdings.config.json';
import settings from './settings.config.json';
import charts from './charts.config.json';
import dashboard from './dashboard.config.json';

/** Merged tunable values, assembled from the per-area `*.config.json` files. */
export default {
  ...core,
  ...screener,
  ...auth,
  ...license,
  ...profile,
  ...goals,
  ...watchlists,
  ...accounts,
  ...holdings,
  ...settings,
  ...charts,
  ...dashboard,
};
