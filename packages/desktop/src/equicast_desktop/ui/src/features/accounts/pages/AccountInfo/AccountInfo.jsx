import { useCallback, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { getAccountMetricDetails, getAccountMetrics, removeAccount } from '../../../../api/accounts/index.js';
import { ImportProgress } from '../../../../shared/components/ImportProgress/ImportProgress.jsx';
import { AccountActions } from '../../components/AccountActions/AccountActions.jsx';
import { AccountInfoHeading } from '../../components/AccountInfoHeading/AccountInfoHeading.jsx';
import { AccountMetricDetails } from '../../components/AccountMetricDetails/AccountMetricDetails.jsx';
import { AccountMetrics } from '../../components/AccountMetrics/AccountMetrics.jsx';
import { DeleteAccountModal } from '../../components/DeleteAccountModal/DeleteAccountModal.jsx';
import { DetailSkeleton } from '../../components/DetailSkeleton/DetailSkeleton.jsx';
import { EditAccountModal } from '../../components/EditAccountModal/EditAccountModal.jsx';
import { ImportSourcePicker } from '../../components/ImportSourceSelect/ImportSourceSelect.jsx';
import { useAccountInfo } from '../../hooks/useAccountInfo.js';
import { useImportFile } from '../../hooks/useImportFile.js';
import { usePricedFetch } from '../../hooks/usePricedFetch.js';

/**
 * An account's page, for now showing its own details, its headline figures and its highlights,
 * each from its own call and all asked for at once. The holdings, pies and charts come back one
 * step at a time.
 *
 * @param {object} props
 * @param {{ currency?: string }} props.user
 * @param {boolean} [props.balancesHidden]
 */
export function AccountInfo({ user, balancesHidden = false }) {
  const accountId = Number(useParams().accountId);
  const navigate = useNavigate();
  const { info, error, setInfo } = useAccountInfo(accountId);
  const metrics = usePricedFetch(accountId, getAccountMetrics);
  const details = usePricedFetch(accountId, getAccountMetricDetails);
  const importFile = useImportFile();
  const [editing, setEditing] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [deleteError, setDeleteError] = useState('');
  const [busy, setBusy] = useState(false);
  const closeEditor = useCallback(() => setEditing(false), []);
  const closeConfirm = useCallback(() => {
    setConfirming(false);
    setDeleteError('');
  }, []);
  const currency = user.currency || 'GBP';
  const money = (/** @type {number} */ amount) =>
    new Intl.NumberFormat(undefined, { style: 'currency', currency, currencyDisplay: 'narrowSymbol' }).format(amount);

  async function remove() {
    setDeleteError('');
    setBusy(true);
    try {
      await removeAccount(accountId);
      navigate('/accounts', { replace: true });
    } catch (err) {
      setDeleteError(err instanceof Error ? err.message : String(err));
      setBusy(false);
    }
  }

  if (error) {
    return (
      <section className="profile">
        <p className="login-error" role="alert">
          {error}
        </p>
        <Link to="/accounts">Back to accounts</Link>
      </section>
    );
  }
  if (!info) return <DetailSkeleton label="Loading account…" />;
  return (
    <section className="profile profile-reveal" aria-labelledby="account-title">
      <AccountInfoHeading info={info}>
        <AccountActions
          importing={importFile.busy}
          onImport={() => importFile.start(info)}
          onDelete={() => setConfirming(true)}
          onEdit={() => setEditing(true)}
        />
      </AccountInfoHeading>
      <AccountMetrics state={metrics} currency={currency} hidden={balancesHidden} />
      <AccountMetricDetails state={details} hidden={balancesHidden} money={money} />
      <EditAccountModal open={editing} account={info} onClose={closeEditor} onSaved={setInfo} />
      <DeleteAccountModal
        open={confirming}
        name={info.name}
        error={deleteError}
        busy={busy}
        onConfirm={remove}
        onClose={closeConfirm}
      />
      <input {...importFile.inputProps} />
      <ImportSourcePicker {...importFile.pickerProps} />
      <ImportProgress {...importFile.progressProps} />
    </section>
  );
}
