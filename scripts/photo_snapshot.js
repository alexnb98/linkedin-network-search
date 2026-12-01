// Run on a LinkedIn people-search page for ONE person (search by their name).
// Shrinks the first result's photo to a 96px JPEG and keeps it in this tab's
// sessionStorage under "lns-photo:<NAME>". Set NAME before running.
// Search pages are used instead of profiles: a profile visit shows up in
// the person's "who viewed your profile".
await (async () => {
  const NAME = '__NAME__';
  const img = [...document.querySelectorAll('main img')].find(x => x.width >= 40);
  if (!img) return 'no photo for ' + NAME;
  const c = document.createElement('canvas'); c.width = c.height = 96;
  const im = new Image(); im.crossOrigin = 'anonymous'; im.src = img.src; await im.decode();
  c.getContext('2d').drawImage(im, 0, 0, 96, 96);
  sessionStorage.setItem('lns-photo:' + NAME, c.toDataURL('image/jpeg', 0.78));
  return 'saved ' + NAME;
})()
