let style = 'normal';

/** @returns {boolean} Whether holding and pie cards are shown as one slim row each. */
export const isSlimCards = () => style === 'slim';

/** @param {{ holding_card_style?: string }} user Takes the signed-in user's choice, keeping the last one if it has none. */
export function rememberCardStyle(user) {
  style = user.holding_card_style ?? style;
}
