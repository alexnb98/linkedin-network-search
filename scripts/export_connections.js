// Run AFTER collect_connections.js reports done: true.
// Puts the collected rows into the page as one text block so Claude can read
// them with get_page_text (javascript results are cut at ~1000 characters).
// Format per line: name » headline » connected on » profile slug
// Nothing leaves the browser except through Claude reading the page.
(() => {
  const S = window.__lns;
  if (!S || !S.rows.size) return 'nothing collected yet';
  document.querySelectorAll('#lns-out').forEach(e => e.remove());
  const art = document.createElement('article');
  art.id = 'lns-out';
  const pre = document.createElement('pre');
  pre.textContent = 'LNS-BEGIN\n' + [...S.rows.values()].map(r =>
    [r.name, r.headline, r.connected, r.url.replace('https://www.linkedin.com/in/', '')]
      .map(x => (x || '').replace(/[\n»]/g, ' ')).join(' » ')).join('\n') + '\nLNS-END';
  art.appendChild(pre);
  document.body.prepend(art);
  return 'ready: ' + S.rows.size + ' rows. Now call get_page_text.';
})()
