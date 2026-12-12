// The AI forecasters we ask ourselves. Each has a page listing every run and its full write-up.
import { read } from './model';

export interface BotRun { id: string; bot: string; date: string; model: string; modelId?: string; value: number; setup: string; summary?: string; research: string; answer: string }
export interface Bot { id: string; name: string; url: string; link: string; logo?: { src: string; w: number; h: number }; about: string[] }

export const BOTS: Bot[] = [
  {
    id: 'metaculus-bot',
    name: 'Metaculus Bot',
    url: 'https://github.com/Metaculus/metac-bot-template',
    link: 'Template bot on GitHub',
    logo: { src: '/logos/metaculus-icon.png', w: 28, h: 28 },
    about: [
      'The open-source template bot Metaculus publishes for its AI forecasting tournaments.',
      'Two steps: a research step that searches the web and writes a dated rundown, then one fixed prompt that asks for the status quo, a No scenario, a Yes scenario, a rationale and a probability.',
      'Any language model can drive it. Each model is its own source with its own vote.',
      'We give it one question and nothing else from this site.',
    ],
  },
];

export const runs = () => read<BotRun[]>('data/bot-runs.json');
export const botOf = (forecastId: string) => { const r = runs().find((x) => x.id === forecastId); return r ? BOTS.find((b) => b.id === r.bot) : undefined; };
