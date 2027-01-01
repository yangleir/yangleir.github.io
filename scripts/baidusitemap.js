/* global hexo */
'use strict';

hexo.extend.generator.register('baidusitemap', locals => {
  const cfg = hexo.config.baidusitemap;
  if (!cfg || !cfg.path) return;
  const urls = locals.posts.toArray()
    .filter(post => post.baidusitemap !== false)
    .sort((a, b) => b.updated - a.updated)
    .map(post => `  <url>\n    <loc>${post.permalink}</loc>\n    <lastmod>${post.updated.format('YYYY-MM-DD')}</lastmod>\n  </url>`)
    .join('\n');
  return {
    path: cfg.path,
    data: `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls}\n</urlset>\n`
  };
});
