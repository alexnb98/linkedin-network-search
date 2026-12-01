// Reads YOUR OWN connections list (linkedin.com/mynetwork/invite-connect/connections/)
// while scrolling it at a human pace. Run it in the page with Claude in Chrome's
// javascript tool, once per chunk. It only scrolls and reads text that is
// already on screen: no clicks, no messages, no invitations, no internal API calls.
//
// Each call does up to STEPS scroll steps (2-5 s random pause each) and returns
// progress only. Call again until done === true, then call with
// window.__lns.dump() to get the rows. State lives in window.__lns.
//
// Stops immediately on anything that looks like a challenge or limit.
(async () => {
  const STEPS = 8;               // per call; keeps one call under ~45 s
  const MAX_TOTAL_STEPS = 60;    // hard cap per run (~600 connections)
  const STALL_LIMIT = 3;         // stop after 3 steps without new people

  if (!location.pathname.startsWith('/mynetwork/invite-connect/connections')) {
    return { error: 'open https://www.linkedin.com/mynetwork/invite-connect/connections/ first' };
  }
  const S = (window.__lns = window.__lns || { rows: new Map(), steps: 0, stalls: 0, done: false, stop: null });
  S.dump = () => JSON.stringify([...S.rows.values()]);

  const challenge = () => {
    const t = (document.body.innerText || '').slice(0, 20000);
    if (/checkpoint|challenge|authwall|login/i.test(location.pathname)) return 'redirected to ' + location.pathname;
    const m = t.match(/(unusual activity|security verification|verify you.?re (a )?human|captcha|too many requests|temporarily restricted|ungewöhnliche aktivität|sicherheitsüberprüfung)/i);
    return m ? m[0] : null;
  };

  const harvest = () => {
    for (const a of document.querySelectorAll('main a[href*="/in/"]')) {
      const url = a.href.split('?')[0].replace(/\/$/, '');
      if (S.rows.has(url)) continue;
      let c = a;
      while (c && !/Connected on|Verbunden am/.test(c.innerText || '')) c = c.parentElement;
      if (!c || c.querySelectorAll('a[href*="/in/"]').length > 3) continue;
      const lines = c.innerText.split('\n').map(s => s.trim()).filter(Boolean)
        .filter(l => !/^(Message|Nachricht|More|Mehr)$/i.test(l));
      const conn = lines.find(l => /^(Connected on|Verbunden am)/.test(l)) || '';
      const rest = lines.filter(l => l !== conn);
      S.rows.set(url, {
        name: rest[0] || '',
        headline: rest.slice(1).join(' | '),
        connected: conn.replace(/^(Connected on|Verbunden am)\s*/, ''),
        url,
      });
    }
  };

  const box = document.querySelector('main#workspace') || document.querySelector('main') || document.scrollingElement;
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  harvest();
  for (let i = 0; i < STEPS && !S.done; i++) {
    const why = challenge();
    if (why) { S.done = true; S.stop = 'STOPPED: ' + why; break; }
    if (S.steps >= MAX_TOTAL_STEPS) { S.done = true; S.stop = 'step cap reached'; break; }
    const before = S.rows.size;
    box.scrollTo(0, box.scrollHeight);
    S.steps++;
    await sleep(2000 + Math.random() * 3000);
    harvest();
    S.stalls = S.rows.size === before ? S.stalls + 1 : 0;
    if (S.stalls >= STALL_LIMIT) { S.done = true; S.stop = 'end of list'; }
  }
  const total = (document.querySelector('main')?.innerText.match(/([\d.,]+)\s+(connections|Kontakte)/i) || [])[1];
  return { collected: S.rows.size, listed_total: total || null, steps: S.steps, done: S.done, stop: S.stop };
})()
