// The logo beside a source's name, the same wherever the name is a heading. A logo with alt text is
// a wordmark and stands in for the name.
import { BOTS } from './bots';
export interface Logo { src: string; alt: string; w: number; h: number }
const FRI: Logo = { src: '/logos/fri.png', alt: '', w: 30, h: 30 };
const LOGO: Record<string, Logo> = {
  Manifold: { src: '/logos/manifold.svg', alt: '', w: 28, h: 28 },
  Metaculus: { src: '/logos/metaculus.svg', alt: 'Metaculus', w: 121, h: 22 },
};
export function logoOf(who: string, botId?: string): Logo | null {
  const bot = BOTS.find((b) => (botId ? b.id === botId : b.name === who));
  return (bot?.logo && { ...bot.logo, alt: '' }) ?? LOGO[who] ?? (/^(XPT|LEAP|AIRO)/.test(who) ? FRI : null);
}
