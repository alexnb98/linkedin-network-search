// Adds a small "copy photos" button to the page. Clicking it (Claude clicks
// it with the computer tool, by ref) copies all saved thumbnails as JSON to
// the clipboard; then run: pbpaste | python3 -I scripts/save_photos.py OUT.json
// Remove it afterwards with photo_cleanup (see SKILL.md).
(() => {
  document.querySelectorAll('#lns-copy').forEach(e => e.remove());
  const b = document.createElement('button');
  b.id = 'lns-copy'; b.textContent = 'LNS copy photos';
  b.style.cssText = 'position:fixed;top:80px;left:20px;z-index:99999;padding:12px 18px;background:#172b36;color:#fff;border-radius:999px;font-size:14px';
  b.onclick = async () => {
    const o = Object.fromEntries(Object.keys(sessionStorage).filter(k => k.startsWith('lns-photo:'))
      .map(k => [k.slice(10), sessionStorage.getItem(k)]));
    await navigator.clipboard.writeText(JSON.stringify(o));
    b.textContent = 'copied ' + Object.keys(o).length;
  };
  document.body.appendChild(b);
  return 'button ready';
})()
