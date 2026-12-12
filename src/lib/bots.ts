// The AI forecasters we ask ourselves. Each has a page listing every run and its full write-up.
import { read } from './model';

export interface BotRun { id: string; bot: string; date: string; model: string; modelId?: string; value: number; setup: string; summary?: string; research: string; answer: string }
export interface Bot { id: string; name: string; url: string; link: string; logo?: { src: string; w: number; h: number }; about: string[] }

export const BOTS: Bot[] = [
  {
    id: 'autocast',
    name: 'Metaculus Autocast',
    url: 'https://autocast.metaculus.com/',
    link: 'Autocast',
    logo: { src: '/logos/metaculus-icon.png', w: 28, h: 28 },
    about: [
      'The AI forecasting agent Metaculus opened to the public on 2 December 2026.',
      'It searches the web and earlier Metaculus forecasts, has three frontier models forecast separately, and averages them.',
      'We give it one question and nothing else from this site.',
    ],
  },
];

export const runs = () => read<BotRun[]>('data/bot-runs.json');
export const botOf = (forecastId: string) => { const r = runs().find((x) => x.id === forecastId); return r ? BOTS.find((b) => b.id === r.bot) : undefined; };
