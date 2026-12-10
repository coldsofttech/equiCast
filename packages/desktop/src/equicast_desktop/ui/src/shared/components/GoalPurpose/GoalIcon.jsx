import { createElement } from 'react';
import {
  BsAirplane,
  BsCarFront,
  BsFlag,
  BsHeart,
  BsHouse,
  BsMortarboard,
  BsPiggyBank,
  BsShieldCheck,
} from 'react-icons/bs';
import { Icon } from '../../../icons/Icon.jsx';

const ICONS = new Map([
  ['buy_home', BsHouse],
  ['buy_car', BsCarFront],
  ['holiday', BsAirplane],
  ['emergency_fund', BsShieldCheck],
  ['retirement', BsPiggyBank],
  ['education', BsMortarboard],
  ['wedding', BsHeart],
]);

/**
 * A goal's chosen icon, or its purpose's when none was chosen.
 * @param {{ purpose: string, icon?: string | null, size?: number }} props
 */
export function GoalIcon({ purpose, icon, size }) {
  if (icon) return <Icon name={icon} size={size} />;
  return createElement(ICONS.get(purpose) ?? BsFlag, { size, 'aria-hidden': 'true' });
}
