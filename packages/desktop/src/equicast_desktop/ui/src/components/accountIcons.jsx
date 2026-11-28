import {
  BsBank,
  BsBriefcase,
  BsBuilding,
  BsBullseye,
  BsCashStack,
  BsCoin,
  BsCreditCard,
  BsGraphUp,
  BsGraphUpArrow,
  BsHeartPulse,
  BsHourglassSplit,
  BsHouse,
  BsMortarboard,
  BsPerson,
  BsPieChart,
  BsPiggyBank,
  BsSafe,
  BsShield,
  BsWallet2,
} from 'react-icons/bs';

/** Bootstrap icons offered when creating an account, keyed as stored (`bs:` + export name). */
export const ACCOUNT_ICONS = {
  'bs:BsBank': { label: 'Bank', Icon: BsBank },
  'bs:BsPiggyBank': { label: 'Piggy bank', Icon: BsPiggyBank },
  'bs:BsWallet2': { label: 'Wallet', Icon: BsWallet2 },
  'bs:BsCashStack': { label: 'Cash', Icon: BsCashStack },
  'bs:BsCoin': { label: 'Coin', Icon: BsCoin },
  'bs:BsCreditCard': { label: 'Card', Icon: BsCreditCard },
  'bs:BsSafe': { label: 'Safe', Icon: BsSafe },
  'bs:BsGraphUp': { label: 'Chart', Icon: BsGraphUp },
  'bs:BsGraphUpArrow': { label: 'Growth', Icon: BsGraphUpArrow },
  'bs:BsPieChart': { label: 'Pie chart', Icon: BsPieChart },
  'bs:BsBriefcase': { label: 'Briefcase', Icon: BsBriefcase },
  'bs:BsBuilding': { label: 'Building', Icon: BsBuilding },
  'bs:BsHouse': { label: 'House', Icon: BsHouse },
  'bs:BsPerson': { label: 'Person', Icon: BsPerson },
  'bs:BsMortarboard': { label: 'Education', Icon: BsMortarboard },
  'bs:BsHourglassSplit': { label: 'Retirement', Icon: BsHourglassSplit },
  'bs:BsHeartPulse': { label: 'Health', Icon: BsHeartPulse },
  'bs:BsShield': { label: 'Shield', Icon: BsShield },
  'bs:BsBullseye': { label: 'Target', Icon: BsBullseye },
};

/** Shows a stored icon key, or nothing when it is empty or unknown. */
export function AccountIcon({ name, size = 22 }) {
  const entry = name ? ACCOUNT_ICONS[name] : undefined;
  if (!entry) return null;
  return <entry.Icon size={size} aria-hidden="true" />;
}
