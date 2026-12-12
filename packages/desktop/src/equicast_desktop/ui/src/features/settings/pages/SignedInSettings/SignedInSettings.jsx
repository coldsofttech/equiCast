import { useNavigate } from 'react-router-dom';
import { GlobalSettings } from '../GlobalSettings/GlobalSettings.jsx';

/**
 * App settings for a signed-in user: the plans are a page of their own, so the dock's arrow leads
 * back from them.
 */
export function SignedInSettings() {
  const navigate = useNavigate();
  return <GlobalSettings onShowPlans={() => navigate('/app-settings/plans')} />;
}
