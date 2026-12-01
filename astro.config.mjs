import { defineConfig } from 'astro/config';
import { readFileSync } from 'node:fs';

// Charts written as ![alt](/images/<project>/charts/<name>.svg) in a post are
// inlined, so they use the site's font and colour variables (light and dark)
// and their marks can show hover tooltips. Other images stay as <img>.
function inlineCharts() {
  const isChart = (n) =>
    n?.type === 'element' && n.tagName === 'img' && /^\/images\/[^/]+\/charts\/[\w-]+\.svg$/.test(n.properties?.src ?? '');
  const figure = (img) => ({
    type: 'raw',
    value: `<figure class="chart">${readFileSync(new URL(`./public${img.properties.src}`, import.meta.url), 'utf8')}</figure>`,
  });
  const walk = (node) => {
    if (!node.children) return;
    node.children = node.children.map((c) => {
      const kids = c.children?.filter((k) => !(k.type === 'text' && !k.value.trim()));
      if (c.type === 'element' && c.tagName === 'p' && kids?.length === 1 && isChart(kids[0])) return figure(kids[0]);
      if (isChart(c)) return figure(c);
      walk(c);
      return c;
    });
  };
  return () => walk;
}

// User site: served at the root of https://girish011.github.io/, so no `base`.
export default defineConfig({
  site: 'https://girish011.github.io',
  trailingSlash: 'always',
  markdown: { rehypePlugins: [inlineCharts()] },
});
