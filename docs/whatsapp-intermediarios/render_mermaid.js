const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const dir = path.join(__dirname, 'diagrams');
const files = fs.readdirSync(dir).filter(f => f.endsWith('.mmd'));

const mermaidJsPath = path.join(__dirname, 'node_modules', 'mermaid', 'dist', 'mermaid.min.js');
const mermaidJs = fs.readFileSync(mermaidJsPath, 'utf8');

(async () => {
  const browser = await chromium.launch({ executablePath: '/opt/pw-browsers/chromium-1194/chrome-linux/chrome' });
  const page = await browser.newPage();

  for (const file of files) {
    const src = fs.readFileSync(path.join(dir, file), 'utf8');
    const html = `<!doctype html><html><head><meta charset="utf-8"></head>
<body><div id="graph"></div>
<script>${mermaidJs}</script>
<script>
  mermaid.initialize({ startOnLoad: false, theme: 'default', htmlLabels: false, flowchart: { htmlLabels: false }, er: { fontSize: 14 } });
</script>
</body></html>`;
    await page.setContent(html, { waitUntil: 'load' });

    const svg = await page.evaluate(async (source) => {
      const { svg } = await mermaid.render('graph', source);

      // Re-attach the returned SVG so its embedded <style> block resolves,
      // then bake every computed style into inline attributes. LibreOffice's
      // SVG import filter does not evaluate CSS class selectors, so a raw
      // mermaid SVG renders as unstyled black boxes.
      const holder = document.createElement('div');
      holder.style.position = 'absolute';
      holder.style.left = '-99999px';
      holder.innerHTML = svg;
      document.body.appendChild(holder);
      const svgEl = holder.querySelector('svg');

      const props = ['fill', 'stroke', 'stroke-width', 'stroke-dasharray', 'stroke-linecap',
        'stroke-linejoin', 'font-family', 'font-size', 'font-weight', 'font-style',
        'text-anchor', 'opacity', 'fill-opacity', 'stroke-opacity', 'color'];

      const inline = (el) => {
        if (el.nodeType !== 1) return;
        const cs = window.getComputedStyle(el);
        let styleStr = '';
        for (const p of props) {
          const v = cs.getPropertyValue(p);
          if (v) styleStr += `${p}:${v};`;
        }
        if (styleStr) el.setAttribute('style', styleStr);
        for (const child of Array.from(el.children)) inline(child);
      };
      inline(svgEl);

      // Drop the now-redundant <style>/<defs> class rules and any
      // interactive-only cruft that isn't needed for a static raster export.
      svgEl.querySelectorAll('style').forEach(n => n.remove());

      // Force explicit pixel width/height from the viewBox: a width="100%"
      // root has no fixed size outside a browser and LibreOffice clips it.
      const vb = svgEl.getAttribute('viewBox');
      if (vb) {
        const parts = vb.trim().split(/\s+/).map(Number);
        if (parts.length === 4) {
          svgEl.setAttribute('width', String(parts[2]));
          svgEl.setAttribute('height', String(parts[3]));
        }
      }
      svgEl.removeAttribute('style');

      const out = svgEl.outerHTML;
      holder.remove();
      return out;
    }, src);

    const outName = file.replace(/\.mmd$/, '.svg');
    fs.writeFileSync(path.join(dir, outName), svg, 'utf8');
    console.log('Rendered', outName);
  }

  await browser.close();
})();
