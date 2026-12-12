// Visitor analytics, in two tiers (see the privacy page):
//
// 1. Until the visitor chooses, anonymous counts: an event name, the page path and what was acted on.
//    Nothing is stored on the device and no identifier is sent, so no two events can be tied to each
//    other or to a person. Not sent at all after "Decline", or when the browser asks not to be
//    tracked (Global Privacy Control, Do Not Track).
// 2. After "Accept", the same events also carry two random ids, one kept in localStorage (visitor)
//    and one per tab in sessionStorage (session), so a visit can be followed from page to page.
//    Withdrawing consent deletes both.
//
// Events go to our own Worker (POST /api/event, worker/index.ts), which writes them to Cloudflare
// Workers Analytics Engine. No third parties, no cookies, no IP addresses, no free text.

const CONSENT_KEY = 'stateofairisk:consent';
const VISITOR_KEY = 'stateofairisk:visitor';
const SESSION_KEY = 'stateofairisk:session';
/** Ask again after a year. */
const CONSENT_MAX_AGE = 365 * 24 * 3600 * 1000;

export type Consent = 'granted' | 'denied' | undefined;
type Props = { family?: string; key?: string; detail?: string; value?: number };

const store = (s: 'local' | 'session') => {
  try {
    return s === 'local' ? window.localStorage : window.sessionStorage;
  } catch {
    return undefined;
  }
};

/** A choice made on this page that could not be saved (storage blocked or full). */
let chosen: Consent;

export function getConsent(): Consent {
  if (typeof window === 'undefined') return undefined;
  if (chosen) return chosen;
  try {
    const c = JSON.parse(store('local')?.getItem(CONSENT_KEY) ?? 'null') as { analytics: boolean; at: number } | null;
    if (!c || typeof c.at !== 'number' || Date.now() - c.at > CONSENT_MAX_AGE) return undefined;
    return c.analytics ? 'granted' : 'denied';
  } catch {
    return undefined;
  }
}

/** The browser asks sites not to track: Global Privacy Control or Do Not Track. */
export function privacySignal(): boolean {
  const n = navigator as Navigator & { globalPrivacyControl?: boolean };
  return n.globalPrivacyControl === true || n.doNotTrack === '1';
}

/** Whether to ask on page load: no choice yet. Asked even with a privacy signal, which only stops counting before the choice. */
export const shouldAsk = () => getConsent() === undefined;

export function setConsent(analytics: boolean) {
  const was = getConsent();
  chosen = analytics ? 'granted' : 'denied';
  const attempt = (f: () => void) => {
    try {
      f();
    } catch {
      /* storage blocked or full: the in-memory choice still holds for this page */
    }
  };
  let saved = false;
  attempt(() => {
    const local = store('local');
    if (!local) return;
    local.setItem(CONSENT_KEY, JSON.stringify({ analytics, at: Date.now() }));
    saved = true;
  });
  if (saved) chosen = undefined;
  if (!analytics) {
    attempt(() => store('local')?.removeItem(VISITOR_KEY));
    attempt(() => store('session')?.removeItem(SESSION_KEY));
  }
  if (analytics && was !== 'granted') track('session_start');
}

function randomId(): string {
  const b = new Uint8Array(12);
  crypto.getRandomValues(b);
  return Array.from(b, (x) => x.toString(16).padStart(2, '0')).join('');
}

function idIn(s: Storage | undefined, key: string): string | undefined {
  if (!s) return undefined;
  try {
    let id = s.getItem(key);
    if (!id || !/^[a-f0-9]{24}$/.test(id)) s.setItem(key, (id = randomId()));
    return id;
  } catch {
    return undefined;
  }
}

const collecting = (consent: Consent) => consent === 'granted' || (consent === undefined && !privacySignal());

/** Sends one event, if the visitor's choice allows it. Never throws, never waits. */
export function track(name: string, props: Props = {}, extra: { referrer?: string } = {}) {
  if (typeof window === 'undefined') return;
  try {
    const consent = getConsent();
    if (!collecting(consent)) return;
    const granted = consent === 'granted';
    const body = {
      e: name,
      p: location.pathname,
      f: props.family ?? document.querySelector<HTMLElement>('[data-track-family]')?.dataset.trackFamily,
      k: props.key,
      d: props.detail,
      n: props.value,
      r: extra.referrer,
      c: granted ? 1 : 0,
      v: granted ? idIn(store('local'), VISITOR_KEY) : undefined,
      s: granted ? idIn(store('session'), SESSION_KEY) : undefined,
    };
    const json = JSON.stringify(body);
    if (!navigator.sendBeacon?.('/api/event', json)) fetch('/api/event', { method: 'POST', body: json, keepalive: true, credentials: 'omit' }).catch(() => {});
  } catch {
    /* analytics must never break the page */
  }
}

/** Page view and outbound link clicks, wired once per page by the Consent component. */
export function initAnalytics() {
  const ref = document.referrer ? new URL(document.referrer).hostname : '';
  track('page_view', {}, { referrer: ref && ref !== location.hostname ? ref : undefined });
  window.addEventListener('storage', (e) => {
    if (e.key !== CONSENT_KEY && e.key !== null) return;
    chosen = undefined;
    if (getConsent() !== 'granted') {
      try {
        store('session')?.removeItem(SESSION_KEY);
      } catch {
        /* nothing stored to clear */
      }
    }
  });
  document.addEventListener(
    'click',
    (e) => {
      const a = (e.target as Element | null)?.closest?.('a[href]') as HTMLAnchorElement | null;
      if (!a) return;
      const url = new URL(a.href, location.href);
      if (!/^https?:$/.test(url.protocol) || url.hostname === location.hostname) return;
      track('outbound_click', { key: url.hostname, detail: a.dataset.trackKind ?? 'link' });
    },
    { capture: true },
  );
}
