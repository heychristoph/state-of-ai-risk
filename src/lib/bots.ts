// The AI forecasters we ask ourselves. Each has a page listing every run and its full write-up.
import { read } from './model';

export interface BotRun { id: string; bot: string; date: string; model: string; modelId?: string; value: number; setup: string; summary?: string; /** The exact question text given to the forecaster, when it differs from the canonical one. */ question?: string; /** How that text differs. */ deviation?: string; /** Separate forecasters inside one run. */ parts?: { name: string; value: number; text: string }[]; /** What was shortened or left out of the write-up. */ note?: string; /** The record cannot be opened without the account that made it. */ private?: boolean; /** The forecaster's own record of this run. */ link?: string; research: string; answer: string }
export interface Bot { id: string; name: string; url: string; link: string; logo?: { src: string; w: number; h: number }; about: string[] }

export const BOTS: Bot[] = [
  {
    id: 'autocast',
    name: 'Metaculus Autocast',
    url: 'https://autocast.metaculus.com/',
    link: 'Autocast',
    logo: { src: '/logos/autocast.svg', w: 28, h: 28 },
    about: [
      'The AI forecasting agent Metaculus opened to the public on 2 December 2026.',
      'It searches the web and earlier Metaculus forecasts, has three forecasters, Claude, GPT and Gemini, forecast separately and averages them.',
      'We give it one question and nothing else from this site.',
    ],
  },
  {
    id: 'futuresearch',
    name: 'FutureSearch',
    url: 'https://futuresearch.ai/',
    link: 'FutureSearch',
    logo: { src: '/logos/futuresearch.png', w: 32, h: 28 },
    about: [
      'AI forecasting agents by FutureSearch that research a question on the web and return a probability with a rationale.',
      'We give them one question and nothing else from this site.',
    ],
  },
  {
    id: 'prophet-arena',
    name: 'Prophet Arena',
    url: 'https://www.prophetarena.co/ask',
    link: 'Prophet Arena Ask',
    logo: { src: '/logos/prophet-arena.png', w: 28, h: 28 },
    about: [
      'A live benchmark that scores AI models on real forecasting questions. Its Ask tool has a chosen frontier model research one question live and give a probability.',
      'We give it one question and nothing else from this site.',
    ],
  },
];

export const runs = () => read<BotRun[]>('data/bot-runs.json');
export const botOf = (forecastId: string) => { const r = runs().find((x) => x.id === forecastId); return r ? BOTS.find((b) => b.id === r.bot) : undefined; };
