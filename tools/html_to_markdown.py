#!/usr/bin/env python3
"""Reverse-convert compiled Hexo/NexT HTML posts & pages into Markdown sources."""

from __future__ import annotations

import argparse
import html as html_lib
import re
import shutil
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote

from bs4 import BeautifulSoup, NavigableString, Tag
from markdownify import MarkdownConverter

MASTER = Path("/tmp/master-site")
ROOT = Path("/workspace")
POSTS_OUT = ROOT / "source" / "_posts"
PAGES = ("about", "calendar", "tools")

# highlight.js sometimes invents odd language names; keep common ones, else plain.
LANG_ALIASES = {
    "bash": "bash",
    "sh": "bash",
    "shell": "bash",
    "zsh": "bash",
    "python": "python",
    "py": "python",
    "js": "javascript",
    "javascript": "javascript",
    "ts": "typescript",
    "typescript": "typescript",
    "json": "json",
    "yaml": "yaml",
    "yml": "yaml",
    "xml": "xml",
    "html": "html",
    "css": "css",
    "scss": "scss",
    "less": "less",
    "c": "c",
    "cpp": "cpp",
    "c++": "cpp",
    "matlab": "matlab",
    "r": "r",
    "ruby": "ruby",
    "go": "go",
    "rust": "rust",
    "java": "java",
    "sql": "sql",
    "dockerfile": "dockerfile",
    "makefile": "makefile",
    "markdown": "markdown",
    "md": "markdown",
    "plaintext": "",
    "text": "",
    "plain": "",
}


def decode_entities(text: str) -> str:
    return html_lib.unescape(text)


def extract_code_from_figure(fig: Tag) -> tuple[str, str]:
    classes = fig.get("class") or []
    lang = ""
    for c in classes:
        if c != "highlight":
            lang = c
            break
    lang = LANG_ALIASES.get(lang.lower(), lang if lang.isalpha() and len(lang) <= 12 else "")

    code_td = fig.select_one("td.code")
    if code_td:
        lines = []
        for line in code_td.select("span.line"):
            lines.append(line.get_text("", strip=False))
        if not lines:
            pre = code_td.find("pre")
            text = pre.get_text("\n") if pre else code_td.get_text("\n")
        else:
            text = "\n".join(lines)
    else:
        pre = fig.find("pre")
        text = pre.get_text("\n") if pre else fig.get_text("\n")

    # Drop trailing blank line artifacts
    text = text.replace("\u00a0", " ")
    text = re.sub(r"\n+$", "", text)
    return lang, decode_entities(text)


def preprocess_post_body(soup: BeautifulSoup) -> None:
    """Mutate soup body: replace NexT artifacts with markdown-friendly nodes."""
    # Remove headerlink anchors inside headings
    for a in soup.select("a.headerlink"):
        a.decompose()

    # Convert figure.highlight to <pre><code class="language-xxx">
    for fig in list(soup.select("figure.highlight")):
        lang, code = extract_code_from_figure(fig)
        pre = soup.new_tag("pre")
        code_tag = soup.new_tag("code")
        if lang:
            code_tag["class"] = [f"language-{lang}"]
        code_tag.string = code
        pre.append(code_tag)
        fig.replace_with(pre)

    # Convert <a id="more"></a> to a marker comment for hexo
    for more in list(soup.select("a#more")):
        more.replace_with(NavigableString("\n<!-- more -->\n"))

    # Remove empty paragraphs that only contain whitespace
    for p in list(soup.find_all("p")):
        if not p.get_text(strip=True) and not p.find("img"):
            p.decompose()


class HexoMarkdownConverter(MarkdownConverter):
    """markdownify tweaks for blog content."""

    def convert_pre(self, el, text, parent_tags=None, **kwargs):
        code = el.find("code")
        lang = ""
        if code and code.has_attr("class"):
            for c in code["class"]:
                if c.startswith("language-"):
                    lang = c[len("language-") :]
                    break
        body = code.get_text() if code else el.get_text()
        body = body.replace("\r\n", "\n").rstrip("\n")
        return f"\n\n```{lang}\n{body}\n```\n\n"

    def convert_img(self, el, text, parent_tags=None, **kwargs):
        alt = el.get("alt", "") or ""
        src = el.get("src", "") or ""
        title = el.get("title")
        if title:
            return f'![{alt}]({src} "{title}")'
        return f"![{alt}]({src})"

    def convert_iframe(self, el, text, parent_tags=None, **kwargs):
        # Keep calendar etc. as raw HTML
        return "\n\n" + str(el) + "\n\n"


def html_fragment_to_markdown(fragment: str) -> str:
    soup = BeautifulSoup(fragment, "lxml")
    # lxml wraps in html/body
    body = soup.body if soup.body else soup
    preprocess_post_body(body)
    md = HexoMarkdownConverter(
        heading_style="ATX",
        bullets="-",
        code_language="",
        strip=["script", "style"],
        escape_asterisks=False,
        escape_underscores=False,
    ).convert(str(body))
    md = md.replace("\r\n", "\n")
    # Normalize excessive blank lines
    md = re.sub(r"\n{3,}", "\n\n", md).strip() + "\n"
    # Keep hexo more tag tidy
    md = re.sub(r"\n*<!-- more -->\n*", "\n\n<!-- more -->\n\n", md)
    return md


def yaml_escape(value: str) -> str:
    if value is None:
        return '""'
    if re.search(r'[:#\[\]\{\},&*!|>\'"%@`]|^\s|\s$', value) or "\n" in value:
        return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'
    return value


def format_list(items: list[str]) -> str:
    if not items:
        return ""
    return "\n" + "\n".join(f"  - {yaml_escape(i)}" for i in items)


def parse_datetime(dt: str) -> str:
    """Normalize to 'YYYY-MM-DD HH:MM:SS' local-ish string for Hexo."""
    if not dt:
        return ""
    # 2019-12-29T14:33:59+08:00 or 2020-01-04T13:58:24.000Z
    dt = dt.strip()
    try:
        if dt.endswith("Z"):
            d = datetime.fromisoformat(dt.replace("Z", "+00:00"))
        else:
            d = datetime.fromisoformat(dt)
        # Keep wall-clock as displayed in +08:00 when present
        return d.strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        return dt[:19].replace("T", " ")


def extract_post_meta(html: str, path: Path) -> dict:
    soup = BeautifulSoup(html, "lxml")

    # Title: prefer post-title text
    title_el = soup.select_one("h1.post-title, h1.article-title")
    if title_el:
        title = title_el.get_text(strip=True)
    else:
        t = soup.title.get_text(strip=True) if soup.title else path.parent.name
        title = re.sub(r"\s*\|\s*学习笔记\s*$", "", t)

    time_el = soup.select_one(
        'time[itemprop="dateCreated datePublished"], time[itemprop="dateCreated"], time.post-meta-date-created'
    )
    date = ""
    if time_el and time_el.get("datetime"):
        date = parse_datetime(time_el["datetime"])
    else:
        # Fallback from path /YYYY/MM/DD/slug/
        parts = path.parts
        try:
            i = next(i for i, p in enumerate(parts) if re.fullmatch(r"20\d{2}", p))
            date = f"{parts[i]}-{parts[i+1]}-{parts[i+2]} 00:00:00"
        except Exception:
            date = "1970-01-01 00:00:00"

    updated = ""
    upd_el = soup.select_one('time[itemprop="dateModified"], time.post-meta-date-modified')
    if upd_el and upd_el.get("datetime"):
        updated = parse_datetime(upd_el["datetime"])
    else:
        upd = soup.select_one('meta[property="article:modified_time"]')
        if upd and upd.get("content"):
            updated = parse_datetime(upd["content"])

    categories = []
    # Only article post-meta (avoid sidebar "分类" site-state links)
    for a in soup.select('.post-meta a[rel="index"], .post-meta a[href*="/categories/"]'):
        href = a.get("href", "")
        if "/categories/" not in href:
            continue
        name_el = a.select_one('[itemprop="name"]')
        text = (name_el.get_text(strip=True) if name_el else a.get_text(strip=True)) or unquote(
            href.rstrip("/").split("/")[-1]
        )
        if text and text not in categories:
            categories.append(text)

    tags = []
    # Only footer post-tags; NexT renders them as "# Name"
    for a in soup.select(".post-tags a[rel='tag'], .post-tags a[href*='/tags/']"):
        text = a.get_text(strip=True)
        text = re.sub(r"^#\s*", "", text)
        if not text:
            href = a.get("href", "")
            text = unquote(href.rstrip("/").split("/")[-1]).replace("-", " ")
        if text and text not in tags:
            tags.append(text)

    body_el = soup.select_one('div.post-body[itemprop="articleBody"], div.post-body')
    if not body_el:
        raise ValueError(f"No post-body in {path}")

    # Clone-ish: use the element HTML only
    body_html = "".join(str(c) for c in body_el.children)
    markdown = html_fragment_to_markdown(body_html)

    slug = path.parent.name
    # .../YYYY/MM/DD/slug/index.html
    year, month, day = path.parts[-5], path.parts[-4], path.parts[-3]
    permalink = f"{year}/{month}/{day}/{slug}/"

    return {
        "title": title,
        "date": date,
        "updated": updated,
        "categories": categories,
        "tags": tags,
        "slug": slug,
        "permalink": permalink,
        "markdown": markdown,
    }


def write_post_markdown(meta: dict, out_path: Path) -> None:
    fm = [
        "---",
        f"title: {yaml_escape(meta['title'])}",
        f"date: {meta['date']}",
    ]
    if meta.get("updated"):
        fm.append(f"updated: {meta['updated']}")
    fm.append(f"slug: {yaml_escape(meta['slug'])}")
    # Explicit permalink keeps URL stable even if slugify differs
    fm.append(f"permalink: {meta['permalink']}")
    if meta["categories"]:
        fm.append("categories:" + format_list(meta["categories"]))
    if meta["tags"]:
        fm.append("tags:" + format_list(meta["tags"]))
    fm.append("---")
    fm.append("")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(fm) + meta["markdown"], encoding="utf-8")


def extract_page_body(html: str) -> tuple[str, str, str]:
    soup = BeautifulSoup(html, "lxml")
    title_meta = soup.select_one('meta[property="og:title"]')
    title = title_meta["content"] if title_meta else (
        re.sub(r"\s*\|\s*学习笔记\s*$", "", soup.title.get_text(strip=True)) if soup.title else ""
    )
    date = ""
    pub = soup.select_one('meta[property="article:published_time"]')
    if pub:
        date = parse_datetime(pub["content"])
    body_el = soup.select_one("div.post-body")
    if not body_el:
        raise ValueError("No page body")
    body_html = "".join(str(c) for c in body_el.children)
    return title, date, html_fragment_to_markdown(body_html)


def convert_all_posts() -> Counter:
    counts: Counter = Counter()
    posts = sorted(MASTER.glob("20*/*/*/*/index.html"))
    POSTS_OUT.mkdir(parents=True, exist_ok=True)
    for html_path in posts:
        # .../YYYY/MM/DD/slug/index.html
        year = html_path.parts[-5]
        meta = extract_post_meta(html_path.read_text(encoding="utf-8", errors="replace"), html_path)
        # Filename: keep slug with date prefix for uniqueness/sorting
        fname = f"{meta['date'][:10]}-{meta['slug']}.md"
        write_post_markdown(meta, POSTS_OUT / fname)
        counts[year] += 1
        print(f"OK post {meta['permalink']} -> {fname}")
    return counts


def convert_pages() -> list[str]:
    done = []
    for name in PAGES:
        html_path = MASTER / name / "index.html"
        if not html_path.exists():
            print(f"SKIP missing page {name}")
            continue
        title, date, md = extract_page_body(html_path.read_text(encoding="utf-8", errors="replace"))
        out_dir = ROOT / "source" / name
        out_dir.mkdir(parents=True, exist_ok=True)
        fm = ["---", f"title: {yaml_escape(title)}"]
        if date:
            fm.append(f"date: {date}")
        fm.extend(["type: page", "comments: true", "---", ""])
        (out_dir / "index.md").write_text("\n".join(fm) + md, encoding="utf-8")
        done.append(name)
        print(f"OK page /{name}/")
    return done


def collect_referenced_images() -> set[str]:
    refs: set[str] = set()
    paths = list(MASTER.glob("20*/*/*/*/index.html"))
    for name in PAGES:
        p = MASTER / name / "index.html"
        if p.exists():
            paths.append(p)
    for p in paths:
        html = p.read_text(encoding="utf-8", errors="replace")
        soup = BeautifulSoup(html, "lxml")
        body = soup.select_one("div.post-body") or soup
        for tag in body.find_all(["img", "source", "video", "a"]):
            for attr in ("src", "href", "poster"):
                val = tag.get(attr)
                if not val:
                    continue
                if "/images/" in val:
                    rel = val[val.index("/images/") :]
                    rel = rel.split("?")[0].split("#")[0]
                    refs.add(unquote(rel))
    # Always keep theme / site chrome assets present on master
    for chrome in [
        "/images/xingchi.jpg",
        "/images/apple-touch-icon-next.png",
        "/images/favicon-32x32-next.png",
        "/images/favicon-16x16-next.png",
        "/images/logo.svg",
    ]:
        if (MASTER / chrome.lstrip("/")).exists():
            refs.add(chrome)
    return refs


def copy_images(all_images: bool = True) -> dict:
    """Copy images from master. Default: copy entire images/ tree (real blog assets)."""
    src = MASTER / "images"
    dst = ROOT / "source" / "images"
    if dst.exists():
        shutil.rmtree(dst)
    stats = {"mode": "all" if all_images else "referenced", "files": 0, "bytes": 0, "missing": []}

    if all_images:
        shutil.copytree(src, dst)
        files = [f for f in dst.rglob("*") if f.is_file()]
        stats["files"] = len(files)
        stats["bytes"] = sum(f.stat().st_size for f in files)
        return stats

    refs = collect_referenced_images()
    dst.mkdir(parents=True, exist_ok=True)
    for rel in sorted(refs):
        s = MASTER / rel.lstrip("/")
        d = ROOT / "source" / rel.lstrip("/")
        if not s.exists():
            stats["missing"].append(rel)
            continue
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(s, d)
        stats["files"] += 1
        stats["bytes"] += s.stat().st_size
    return stats


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--posts-only", action="store_true")
    parser.add_argument("--pages-only", action="store_true")
    parser.add_argument("--images-only", action="store_true")
    parser.add_argument("--referenced-images", action="store_true", help="Only copy images referenced by posts/pages")
    args = parser.parse_args()

    if not MASTER.exists():
        print("Missing /tmp/master-site snapshot", file=sys.stderr)
        return 1

    if args.images_only:
        stats = copy_images(all_images=not args.referenced_images)
        print(stats)
        return 0

    if not args.pages_only:
        counts = convert_all_posts()
        print("Post counts by year:", dict(sorted(counts.items())))
        print("Total posts:", sum(counts.values()))

    if not args.posts_only:
        pages = convert_pages()
        print("Pages:", pages)

    if not args.posts_only and not args.pages_only:
        stats = copy_images(all_images=not args.referenced_images)
        print(
            f"Images: {stats['files']} files, {stats['bytes']/1e6:.1f} MB, "
            f"mode={stats['mode']}, missing={len(stats['missing'])}"
        )
        if stats["missing"]:
            print("Missing:", stats["missing"][:20])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
