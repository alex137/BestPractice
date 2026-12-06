// check_fit.js — does every slide's content fit, with room to spare?
//
// Usage: node check_fit.js <built-deck.html>
// Prints one line per slide that fails, and exits 1 if any does.
//
// A slide fails when its lowest line of content comes within one line of
// the bottom of the content area (the slide minus its bottom padding, where
// the footer and any footer logo sit). Text that merely fits in this
// browser is not enough: another browser -- Safari on an iPhone, say --
// can wrap a line or two more, and the one-line margin is what absorbs
// that. Content that is cut off or sits under the footer fails the same way.
const path = require('path');
let chromium;
try { ({chromium} = require('playwright')); }
catch (e) {
  // a machine-wide install, as on Claude Code's cloud machines
  try {
    const root = require('child_process').execSync('npm root -g', {encoding: 'utf8'}).trim();
    ({chromium} = require(path.join(root, 'playwright')));
  } catch (e2) { console.log('check_fit SKIPPED: playwright is not installed'); process.exit(0); }
}

(async () => {
  const file = path.resolve(process.argv[2]);
  let b;
  try { b = await chromium.launch(); }
  catch (e) { console.log('check_fit SKIPPED: no browser to launch'); process.exit(0); }
  // Wide enough that the deck opens at its own size (no phone fit-to-screen zoom).
  const p = await b.newPage({viewport: {width: 1600, height: 1000}, deviceScaleFactor: 1});
  // Measure the slides as written: the viewer's on-device shrink stays off.
  await p.addInitScript(() => { window.__deckNoFitGuard = true; });
  await p.goto('file://' + file);
  await p.evaluate(() => document.fonts.ready);
  const bad = await p.evaluate(() => {
    const out = [];
    document.querySelectorAll('.slide').forEach((s, i) => {
      const cs = getComputedStyle(s);
      const sb = s.getBoundingClientRect();
      const limit = sb.bottom - parseFloat(cs.paddingBottom);
      const line = parseFloat(cs.lineHeight) || parseFloat(cs.fontSize) * 1.4;
      if (parseFloat(cs.paddingBottom) === 0) return;   // full-bleed art, no footer
      // Measure what is drawn -- lines of text, pictures, tables -- not the
      // boxes around them, which can run past their last line.
      let low = -Infinity, what = '';
      const take = (r, label) => { if (r.height && r.width && r.bottom > low) { low = r.bottom; what = label; } };
      const tw = document.createTreeWalker(s, NodeFilter.SHOW_TEXT);
      for (let t = tw.nextNode(); t; t = tw.nextNode()) {
        if (!t.textContent.trim() || t.parentElement.closest('.foot')) continue;
        const rg = document.createRange(); rg.selectNodeContents(t);
        for (const r of rg.getClientRects()) take(r, t.textContent.trim().slice(0, 50));
      }
      s.querySelectorAll('img, svg, table, canvas, video, iframe').forEach(e => {
        if (!e.closest('.foot') && !(e.parentElement && e.parentElement.closest('svg'))) take(e.getBoundingClientRect(), e.tagName.toLowerCase());
      });
      if (low === -Infinity) return;
      const room = Math.round(limit - low);
      if (room < line) {
        const h1 = s.querySelector('h1, h2, .big, .quote');
        out.push({n: i + 1, title: h1 ? h1.innerText.trim().slice(0, 50) : '',
                  room, need: Math.round(line), what});
      }
    });
    return out;
  });
  await b.close();
  for (const f of bad) {
    console.log(`  slide ${f.n} "${f.title}": ${f.room}px left under its last line, needs ${f.need}px` +
                ` (lowest: "${f.what}")`);
  }
  process.exit(bad.length ? 1 : 0);
})();
