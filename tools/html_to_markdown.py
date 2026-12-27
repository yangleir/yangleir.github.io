#!/usr/bin/env python3
"""Reverse-convert compiled Hexo/NexT HTML posts & pages into Markdown sources.

Usage:
    python3 tools/html_to_markdown.py /path/to/compiled/site

Requires: pip install beautifulsoup4
"""

from __future__ import annotations

import argparse
import html as html_lib
import json
import re
import shutil
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import unquote

from bs4 import BeautifulSoup, Comment, NavigableString, Tag

ROOT = Path(__file__).resolve().parent.parent
TZ = timezone(timedelta(hours=8))
PAGES = ("about", "calendar", "tools")
TAXONOMY_PAGES = {"tags": "tags", "categories": "categories"}

BLOCK_TAGS = {
    "p", "h1", "h2", "h3", "h4", "h5", "h6", "ul", "ol", "blockquote",
    "figure", "table", "pre", "hr", "center", "iframe", "div",
}
ASCII_PUNCT = set("!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~")


def parse_datetime(value: str) -> str:
    d = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    return d.astimezone(TZ).strftime("%Y-%m-%d %H:%M:%S")


def yaml_str(value: str) -> str:
    plain = re.fullmatch(r"[^\W\d_][\w .()（）《》、，·/\-]*", value) and value == value.strip()
    if plain and value.lower() not in {"true", "false", "yes", "no", "on", "off", "null", "y", "n"}:
        return value
    return json.dumps(value, ensure_ascii=False)


def attr_str(tag: Tag) -> str:
    out = []
    for k, v in tag.attrs.items():
        if isinstance(v, list):
            v = " ".join(v)
        if v == "" and k in ("controls", "allowfullscreen", "disabled", "checked"):
            out.append(k)
        else:
            out.append(f'{k}="{html_lib.escape(v, quote=True)}"')
    return (" " + " ".join(out)) if out else ""


def raw_html(node) -> str:
    if isinstance(node, Comment):
        return f"<!--{node}-->"
    if isinstance(node, NavigableString):
        return html_lib.escape(str(node), quote=False)
    name = node.name
    start = f"<{name}{attr_str(node)}>"
    if name in ("br", "img", "source", "hr", "input"):
        return start
    return start + "".join(raw_html(c) for c in node.children) + f"</{name}>"


def fix_asset(url: str, site: Path) -> str:
    m = re.match(r"^(?:\./|\.\./)+images/(.+)$", url)
    if m and (site / "images" / unquote(m.group(1))).exists():
        return "/images/" + m.group(1)
    return url


def md_url(url: str) -> str:
    if url.startswith("/images/"):
        decoded = unquote(url)
        if not re.search(r"[\s()<>]", decoded):
            url = decoded
    if re.search(r"[\s()<>]", url):
        return "<" + url.replace("<", "%3C").replace(">", "%3E") + ">"
    return url


class Converter:
    def __init__(self, site: Path, math: bool = False):
        self.site = site
        self.math = math

    # ---------- text ----------
    def text(self, s: str) -> str:
        if not self.math:
            return self.escape(s)
        pattern = re.compile(
            r"\$\$.*?\$\$|\\begin\{([a-zA-Z*]+)\}.*?\\end\{\1\}|\$[^$\n]+?\$", re.S
        )
        out, pos = [], 0
        for m in pattern.finditer(s):
            out.append(self.escape(s[pos:m.start()]))
            out.append(m.group(0))
            pos = m.end()
        out.append(self.escape(s[pos:]))
        return "".join(out)

    def escape(self, s: str) -> str:
        out = []
        n = len(s)
        for i, ch in enumerate(s):
            prev = s[i - 1] if i else ""
            nxt = s[i + 1] if i + 1 < n else ""
            if ch == "\\":
                out.append("\\\\" if (nxt in ASCII_PUNCT or nxt == "") else "\\")
            elif ch in "*`":
                out.append("\\" + ch)
            elif ch == "_":
                if prev.isalnum() and nxt.isalnum():
                    out.append(ch)
                else:
                    out.append("\\_")
            elif ch == "[":
                close = s.find("]", i + 1)
                after = s[close + 1:close + 2] if close >= 0 else ""
                risky = close < 0 or after in ("(", "[", ":") or "\n" in s[i:close] or "[" in s[i + 1:close]
                out.append("\\[" if risky else "[")
            elif ch == "]":
                out.append("\\]" if nxt in ("(", "[", ":") else "]")
            elif ch == "<":
                out.append("\\<" if re.match(r"[A-Za-z/!?]", nxt) else "<")
            elif ch == "&":
                out.append("&amp;" if re.match(r"#?\w+;", s[i + 1:]) else "&")
            elif ch == "~":
                out.append("\\~" if prev == "~" or nxt == "~" else "~")
            elif ch == "$" and self.math:
                out.append(ch)
            else:
                out.append(ch)
        res = "".join(out)
        return res.replace("{{", "&#123;&#123;").replace("{%", "&#123;%").replace("{#", "&#123;#")

    def line_starts(self, s: str) -> str:
        lines = []
        for line in s.split("\n"):
            stripped = line.lstrip(" ")
            lead = line[: len(line) - len(stripped)]
            if stripped.startswith("<source"):
                lines.append(line)
                continue
            if len(lead) >= 4:
                lead = "&#32;" * len(lead)
            if re.match(r"#{1,6}(\s|$)", stripped) or stripped.startswith(">"):
                stripped = "\\" + stripped
            elif re.match(r"[-+*](\s|$)", stripped) or re.fullmatch(r"[-=_*\s]{3,}", stripped) or re.fullmatch(r"=+|-+", stripped):
                stripped = "\\" + stripped
            elif re.match(r"\d{1,9}[.)](\s|$)", stripped):
                stripped = re.sub(r"^(\d+)([.)])", r"\1\\\2", stripped)
            elif stripped.startswith("|"):
                stripped = "\\" + stripped
            elif stripped.startswith(":"):
                stripped = "\\" + stripped
            lines.append(lead + stripped)
        return "\n".join(lines)

    # ---------- inline ----------
    def inline(self, nodes, in_table: bool = False) -> str:
        # Merge text and <br> so math spanning line breaks stays intact.
        parts: list[str] = []
        buf: list[str] = []

        def flush():
            if buf:
                parts.append(self.text("".join(buf)))
                buf.clear()

        for node in nodes:
            if isinstance(node, Comment):
                flush()
                parts.append(raw_html(node))
            elif isinstance(node, NavigableString):
                buf.append(str(node).replace("\n", " "))
            elif node.name == "br" and not in_table:
                buf.append("\n")
            else:
                flush()
                parts.append(self.inline_tag(node, in_table))
        flush()
        out = "".join(parts)
        # Consecutive line breaks would otherwise split the paragraph.
        return re.sub(r"\n(?:[ \t]*\n)+", lambda m: "<br>" * m.group(0).count("\n"), out)

    @staticmethod
    def flanks(node: Tag, inner: str) -> bool:
        """Whether Markdown emphasis delimiters will be recognized here."""
        def punct(ch: str) -> bool:
            return bool(ch) and not ch.isalnum() and not ch.isspace()

        def edge(sib, last: bool) -> str:
            if sib is None:
                return ""
            if isinstance(sib, NavigableString):
                s = str(sib)
                return (s[-1:] if last else s[:1])
            return "\n" if sib.name == "br" else "*"

        before = edge(node.previous_sibling, True)
        after = edge(node.next_sibling, False)
        if punct(inner[0]) and before and not before.isspace() and before not in ASCII_PUNCT:
            return False
        if punct(inner[-1]) and after and not after.isspace() and after not in ASCII_PUNCT:
            return False
        if before == "*" or after == "*":
            return False
        return True

    def inline_tag(self, node: Tag, in_table: bool) -> str:
        name = node.name
        if name == "code":
            code = node.get_text()
            ticks = max((len(t) for t in re.findall(r"`+", code)), default=0) + 1
            fence = "`" * ticks
            pad = " " if code.startswith("`") or code.endswith("`") or (code.startswith(" ") and code.endswith(" ") and code.strip()) else ""
            return f"{fence}{pad}{code}{pad}{fence}"
        if name in ("strong", "em", "del"):
            mark = {"strong": "**", "em": "*", "del": "~~"}[name]
            inner = self.inline(node.children, in_table)
            if not inner.strip() or inner != inner.strip() or "\n" in inner or not self.flanks(node, inner):
                return f"<{name}>{inner}</{name}>"
            return f"{mark}{inner}{mark}"
        if name == "a":
            if node.get("class") == ["headerlink"]:
                return ""
            href = fix_asset(node.get("href", ""), self.site)
            text = node.get_text()
            if href.startswith("mailto:") and text == href[7:]:
                return href[7:]
            if text == href and re.match(r"^[a-z]+://", href) and not re.search(r"[\s<>]", href):
                if href.isascii():
                    return f"<{href}>"
                return raw_html(node)
            label = self.inline(node.children, in_table)
            if not node.find(["img", "code"]):
                label = re.sub(r"(?<!\\)([\[\]])", r"\\\1", label)
            return f"[{label}]({md_url(href)})"
        if name == "img":
            src = fix_asset(node.get("src", ""), self.site)
            alt = self.escape(node.get("alt", "") or "")
            return f"![{alt}]({md_url(src)})"
        if name in ("font", "b", "center", "span", "u", "sup", "sub"):
            return f"<{name}{attr_str(node)}>{self.inline(node.children, in_table)}</{name}>"
        if name == "video":
            sources = "".join(f"    {raw_html(s)}\n" for s in node.find_all("source"))
            return f"<video{attr_str(node)}>\n{sources}</video>"
        if name == "br":
            return "<br>"
        return raw_html(node)

    def video(self, node: Tag) -> str:
        sources = [raw_html(s) for s in node.find_all("source")]
        return f"<video{attr_str(node)}>\n" + "".join(f"{s}\n" for s in sources) + "</video>"

    # ---------- blocks ----------
    def code_block(self, fig: Tag) -> str:
        lines = [l.get_text() for l in fig.select("td.code span.line")]
        body = "\n".join(lines)
        longest = max((len(t) for t in re.findall(r"`{3,}", body)), default=2)
        fence = "`" * max(3, longest + 1)
        lang = ""
        cap = fig.find("figcaption")
        if cap:
            # Preserve the original info string that produced this caption.
            lang = "plain " + cap.get_text(strip=True)
        return f"{fence}{lang}\n{body}\n{fence}"

    def paragraph(self, node: Tag) -> str:
        return self.line_starts(self.inline(node.children).strip("\n"))

    def heading(self, node: Tag) -> str:
        level = int(node.name[1])
        inner = self.inline(node.children).strip()
        if inner.endswith("#"):
            inner = inner[:-1] + "\\#"
        return f"{'#' * level} {inner}"

    def table(self, node: Tag) -> str:
        rows = node.find_all("tr")
        header = rows[0].find_all(["th", "td"])

        def cell(c: Tag) -> str:
            return self.inline(c.children, in_table=True).replace("|", "\\|").replace("\n", " ").strip()

        align = {"left": ":---", "right": "---:", "center": ":---:"}
        out = ["| " + " | ".join(cell(c) for c in header) + " |",
               "| " + " | ".join(align.get(c.get("align"), "---") for c in header) + " |"]
        for r in rows[1:]:
            out.append("| " + " | ".join(cell(c) for c in r.find_all(["td", "th"])) + " |")
        return "\n".join(out)

    def listing(self, node: Tag) -> str:
        ordered = node.name == "ol"
        start = int(node.get("start", 1))
        items = node.find_all("li", recursive=False)
        loose = any(li.find("p", recursive=False) for li in items)
        rendered = []
        for idx, li in enumerate(items):
            marker = f"{start + idx}. " if ordered else "- "
            indent = " " * len(marker)
            children = list(li.children)
            prefix = ""
            if children and isinstance(children[0], Tag) and children[0].name == "input":
                prefix = "[x] " if children[0].has_attr("checked") else "[ ] "
                children = children[1:]
                if children and isinstance(children[0], NavigableString):
                    children[0] = NavigableString(str(children[0]).lstrip(" "))
            body = self.blocks(children, tight=not loose)
            if not prefix and re.match(r"\[[ xX]\]", body):
                body = "\\" + body
            body = prefix + body
            lines = body.split("\n")
            out = [marker + lines[0]]
            for line in lines[1:]:
                out.append(indent + line if line else "")
            rendered.append("\n".join(out))
        return ("\n\n" if loose else "\n").join(rendered)

    def quote(self, node: Tag) -> str:
        body = self.blocks(node.children)
        return "\n".join("> " + l if l else ">" for l in body.split("\n"))

    def is_block(self, node) -> bool:
        if isinstance(node, Comment):
            return True
        if not isinstance(node, Tag):
            return False
        if node.name == "a" and node.get("id") == "more":
            return True
        if node.name == "video":
            return True
        return node.name in BLOCK_TAGS

    def block(self, node) -> str:
        if isinstance(node, Comment):
            return raw_html(node)
        name = node.name
        if name == "p":
            if node.attrs:
                return raw_html(node)
            return self.paragraph(node)
        if re.fullmatch(r"h[1-6]", name):
            return self.heading(node)
        if name in ("ul", "ol"):
            return self.listing(node)
        if name == "blockquote":
            return self.quote(node)
        if name == "figure":
            return self.code_block(node)
        if name == "table":
            return self.table(node)
        if name == "hr":
            return "---"
        if name == "a":
            return "<!-- more -->"
        if name == "pre":
            # Indented code blocks are rendered as bare <pre><code>.
            code = node.get_text().rstrip("\n")
            return "\n".join("    " + l if l else "" for l in code.split("\n"))
        if name == "video":
            return self.video(node)
        return raw_html(node)

    def blocks(self, nodes, tight: bool = False) -> str:
        nodes = list(nodes)
        chunks: list[tuple[str, str]] = []  # (kind, text)
        i = 0
        while i < len(nodes):
            node = nodes[i]
            if self.is_block(node):
                kind = "comment" if isinstance(node, Comment) else node.name
                if isinstance(node, Tag) and node.name == "p" and node.attrs:
                    kind = "raw"
                text = self.block(node)
                if kind in ("center", "video", "iframe", "raw", "div"):
                    # A raw HTML block continues until the next blank line.
                    j = i + 1
                    while j < len(nodes):
                        nxt = nodes[j]
                        if isinstance(nxt, NavigableString) and not isinstance(nxt, Comment):
                            s = str(nxt)
                            if not s.strip():
                                if s.count("\n") >= 2:
                                    break
                                if j + 1 < len(nodes) and isinstance(nodes[j + 1], Tag) and nodes[j + 1].name in ("center", "video", "iframe"):
                                    text += s + self.block(nodes[j + 1])
                                    j += 2
                                    continue
                                if j + 1 < len(nodes) and not self.is_block(nodes[j + 1]) and not isinstance(nodes[j + 1], NavigableString):
                                    text += s + raw_html(nodes[j + 1])
                                    j += 2
                                    continue
                                break
                            head = s.split("\n\n")[0]
                            text += html_lib.escape(head.rstrip("\n"), quote=False)
                            j += 1
                            if "\n\n" in s:
                                break
                            continue
                        if isinstance(nxt, Tag) and nxt.name in ("center", "video", "iframe"):
                            text += self.block(nxt)
                            j += 1
                            continue
                        if not self.is_block(nxt):
                            text += raw_html(nxt)
                            j += 1
                            continue
                        break
                    i = j
                    chunks.append(("raw", text))
                    continue
                chunks.append((kind, text))
                i += 1
                continue
            run = []
            while i < len(nodes) and not self.is_block(nodes[i]):
                run.append(nodes[i])
                i += 1
            if all(isinstance(r, NavigableString) and not str(r).strip() for r in run):
                continue
            text = self.line_starts(self.inline(run).strip("\n"))
            chunks.append(("inline", text))

        out = ""
        prev = None
        for kind, text in chunks:
            if prev is None:
                out = text
            elif tight and kind not in ("p", "raw", "pre", "comment", "table"):
                out += "\n" + text
            elif prev in ("ul", "ol") and kind == prev:
                out += "\n\n<!-- -->\n\n" + text
            else:
                out += "\n\n" + text
            prev = kind
        return out

    def convert(self, body: Tag) -> str:
        return self.blocks(body.children).strip("\n") + "\n"


def meta(soup: BeautifulSoup, prop: str) -> str:
    el = soup.select_one(f'meta[property="{prop}"]')
    return el["content"] if el and el.get("content") else ""


def convert_post(path: Path, site: Path) -> tuple[str, str]:
    html = path.read_text(encoding="utf-8")
    soup = BeautifulSoup(html, "html.parser")
    year, month, day, slug = path.relative_to(site).parts[:4]
    title = soup.select_one("h1.post-title").get_text().strip()
    date = parse_datetime(meta(soup, "article:published_time"))
    updated = parse_datetime(meta(soup, "article:modified_time"))
    categories = [a.get_text().strip() for a in soup.select('.post-meta a[href*="/categories/"]')]
    tags = [re.sub(r"^#\s*", "", a.get_text().strip()) for a in soup.select(".post-tags a")]
    math = "text/x-mathjax-config" in html

    fm = ["---", f"title: {yaml_str(title)}", f"date: {date}", f"updated: {updated}",
          f"permalink: {year}/{month}/{day}/{slug}/"]
    if categories:
        fm.append("categories:")
        fm += [f"  - {yaml_str(c)}" for c in categories]
    if tags:
        fm.append("tags:")
        fm += [f"  - {yaml_str(t)}" for t in tags]
    if math:
        fm.append("mathjax: true")
    if 'id="valine-comments"' not in html:
        fm.append("comments: false")
    fm.append("---")
    body = Converter(site, math).convert(soup.select_one("div.post-body"))
    return f"{year}-{month}-{day}-{slug}.md", "\n".join(fm) + "\n\n" + body


def convert_page(name: str, site: Path, page_type: str | None = None) -> str:
    html = (site / name / "index.html").read_text(encoding="utf-8")
    soup = BeautifulSoup(html, "html.parser")
    fm = ["---", f"title: {yaml_str(meta(soup, 'og:title'))}",
          f"date: {parse_datetime(meta(soup, 'article:published_time'))}",
          f"updated: {parse_datetime(meta(soup, 'article:modified_time'))}"]
    if page_type:
        fm.append(f"type: {page_type}")
    fm.append(f"comments: {'true' if 'id=\"valine-comments\"' in html else 'false'}")
    fm.append("---")
    body = "" if page_type else "\n" + Converter(site).convert(soup.select_one("div.post-body"))
    return "\n".join(fm) + "\n" + body


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path, help="Directory containing the compiled site")
    parser.add_argument("--copy-images", action="store_true")
    args = parser.parse_args()
    site: Path = args.site
    if not site.is_dir():
        print(f"Missing {site}", file=sys.stderr)
        return 1

    posts_out = ROOT / "source" / "_posts"
    posts_out.mkdir(parents=True, exist_ok=True)
    counts: Counter = Counter()
    for path in sorted(site.glob("20*/*/*/*/index.html")):
        fname, content = convert_post(path, site)
        (posts_out / fname).write_text(content, encoding="utf-8")
        counts[fname[:4]] += 1

    for name in PAGES:
        out = ROOT / "source" / name / "index.md"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(convert_page(name, site), encoding="utf-8")
    for name, page_type in TAXONOMY_PAGES.items():
        out = ROOT / "source" / name / "index.md"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(convert_page(name, site, page_type), encoding="utf-8")

    if args.copy_images:
        shutil.copytree(site / "images", ROOT / "source" / "images", dirs_exist_ok=True)

    print("Posts by year:", dict(sorted(counts.items())), "total:", sum(counts.values()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
