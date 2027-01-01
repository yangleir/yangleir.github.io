/* global hexo */
'use strict';

// Keep TeX formulas in `mathjax: true` posts from being altered by Markdown.
const rToken = /<hexoPostRenderCodeBlock>[\s\S]*?<\/hexoPostRenderCodeBlock>|<!--[\s\S]*?-->|(`+)(?:(?!\n\n)[\s\S])*?\1|\$\$[\s\S]*?\$\$|\\begin\{([a-zA-Z*]+)\}[\s\S]*?\\end\{\2\}|\$[^$\n]+?\$/g;

function protect(math) {
  return math.split('\n').map((line, i) => {
    let prefix = '';
    if (i > 0) {
      prefix = line.match(/^(?:[ \t]*>)*[ \t]*/)[0];
      line = line.slice(prefix.length);
    }
    line = line.replace(/[\\*_`[\]~<>&#|]/g, '\\$&');
    if (i > 0) line = line.replace(/^([-=+:])/, '\\$1').replace(/^(\d+)([.)])/, '$1\\$2');
    return prefix + line;
  }).join('\n');
}

hexo.extend.filter.register('before_post_render', data => {
  if (!data.mathjax || typeof data.content !== 'string') return data;
  data.content = data.content.replace(rToken, match =>
    match.startsWith('$') || match.startsWith('\\begin') ? protect(match) : match);
  return data;
}, 20);
