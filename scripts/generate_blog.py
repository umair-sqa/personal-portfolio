#!/usr/bin/env python3
"""Generate static blog pages from the committed Medium snapshot."""

from __future__ import annotations

import html
import json
import re
import shutil
import urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "content" / "medium" / "raw"
RSS_HTML = ROOT / "content" / "medium" / "rss"
COVERS = ROOT / "assets" / "blog"
BLOG = ROOT / "blog"
SITE = "https://www.umair-haider.com"

# Medium lists comments on other people's stories as posts. Keep them off the site.
EXCLUDED_IDS = {"100ab862af1f", "5cd6ba99849a"}
COMMENT_REDIRECTS = (
    ("100ab862af1f", "great-roadmap"),
    ("5cd6ba99849a", "i-literally-tell-chatgpt-to-use-middle-level-english-to-write-and-it-is-not-considered-ai-generated"),
)

# Not about testing or QA careers. Old URLs redirect to /blog/.
OFF_TOPIC_IDS = {
    "df129b4ce6b0",  # GitHub password fix
    "262682c3da39",  # SaaS and cloud models
    "43dca99aab75",  # delete git branches
    "fbc3eeb73585",  # WebSockets
    "742a6f37f2d2",  # non-QA interview prep
    "e9e7d5f3809b",  # general software tools
    "fbf248ceab79",  # Bluetooth on macOS
    "94494646dcb4",  # tree command
    "e2e71360b18e",  # MySQL setup
    "1541fcd35e1e",  # OpenVPN on AWS
    "f06591093a11",  # Git personal access token
    "136b5ad1d66d",  # JavaScript debugging
    "6d5e2e5ec201",  # Git ignore file tracking
    "c19c232c5c28",  # Git internals
    "cbf23d831619",  # Git rebase
    "21a2ab85cac7",  # sorting algorithms
}

MONTHS = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}


def post_id(slug: str) -> str:
    match = re.search(r"([0-9a-f]{10,12})$", slug)
    return match.group(1) if match else re.sub(r"[^a-z0-9]+", "-", slug.lower()).strip("-")


def parse_date(text: str, fallback: str) -> str:
    match = re.search(
        r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+(\d{1,2}),\s+(\d{4})\b",
        text,
        re.I,
    )
    if match:
        month = MONTHS[match.group(1)[:3].lower()]
        return f"{int(match.group(3)):04d}-{month:02d}-{int(match.group(2)):02d}"
    if re.search(r"\b\d+\s+(hour|day|minute)s?\s+ago\b", text, re.I):
        return fallback
    return fallback


def clean_markdown(raw: str) -> tuple[str, str, str, str]:
    cover = ""
    cover_match = re.search(r"^Page image:\s+(\S+)", raw, re.M)
    if cover_match and "da:true" not in cover_match.group(1):
        cover = cover_match.group(1)
    title = ""
    title_match = re.search(r"^# (?!Content from )(.+)$", raw, re.M)
    if title_match:
        title = title_match.group(1).strip()
    body = raw
    body = re.sub(r"^# Content from .*\n+", "", body)
    body = re.sub(r"^Page image:.*\n+", "", body, flags=re.M)
    body = re.sub(r"^Medium\s*\n+", "", body)
    body = re.sub(r"^Umairqa\s*\n+", "", body, flags=re.I)
    if title:
        body = re.sub(rf"^# {re.escape(title)}\s*\n+", "", body, count=1, flags=re.M)
    body = re.sub(r"^## .+\n+", "", body, count=1) if body.lstrip().startswith("## ") and title else body
    body = re.sub(r"^UmairQA\s*\n+", "", body)
    body = re.sub(r"^(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},\s+\d{4}\s*\n+", "", body, flags=re.I)
    body = re.sub(r"^\d+\s+(hour|day|minute)s?\s+ago\s*\n+", "", body, flags=re.I)
    body = re.sub(r"^Press enter or click to view image in full size\s*\n+", "", body, flags=re.M)
    body = re.split(r"\n## Written by UmairQA\b", body, maxsplit=1)[0]
    body = body.strip()
    date = parse_date(raw, "")
    return title, date, cover, body


def inline(text: str) -> str:
    text = html.escape(text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", text)
    text = re.sub(
        r"\[([^\]]+)\]\((https?://[^)]+)\)",
        r'<a href="\2" target="_blank" rel="noopener noreferrer">\1</a>',
        text,
    )
    return text


def markdown_to_html(md: str) -> str:
    lines = md.splitlines()
    out: list[str] = []
    i = 0
    list_type = None

    def close_list() -> None:
        nonlocal list_type
        if list_type:
            out.append(f"</{list_type}>")
            list_type = None

    while i < len(lines):
        line = lines[i]
        if line.startswith("```"):
            close_list()
            i += 1
            code: list[str] = []
            while i < len(lines) and not lines[i].startswith("```"):
                code.append(lines[i])
                i += 1
            out.append("<pre><code>" + html.escape("\n".join(code)) + "</code></pre>")
            i += 1
            continue
        heading = re.match(r"^(#{2,4})\s+(.*)$", line)
        if heading:
            close_list()
            level = len(heading.group(1))
            out.append(f"<h{level}>{inline(heading.group(2))}</h{level}>")
            i += 1
            continue
        if re.match(r"^>\s?", line):
            close_list()
            quote = re.sub(r"^>\s?", "", line)
            out.append(f"<blockquote><p>{inline(quote)}</p></blockquote>")
            i += 1
            continue
        bullet = re.match(r"^[-*]\s+(.*)$", line)
        numbered = re.match(r"^\d+\.\s+(.*)$", line)
        if bullet or numbered:
            kind = "ul" if bullet else "ol"
            if list_type != kind:
                close_list()
                out.append(f"<{kind}>")
                list_type = kind
            item = bullet.group(1) if bullet else numbered.group(1)
            out.append(f"<li>{inline(item)}</li>")
            i += 1
            continue
        if not line.strip():
            close_list()
            i += 1
            continue
        close_list()
        para = [line]
        i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#{2,4}\s+|```|[-*]\s+|\d+\.\s+|>)", lines[i]):
            para.append(lines[i])
            i += 1
        out.append("<p>" + inline(" ".join(part.strip() for part in para)) + "</p>")
    close_list()
    return "\n".join(out)


def rss_html_to_clean(raw_html: str) -> str:
    raw_html = re.sub(r"<img[^>]+medium\.com/_/stat[^>]*>", "", raw_html)
    raw_html = re.sub(r'\s(class|id|data-[\w-]+)="[^"]*"', "", raw_html)
    raw_html = re.sub(r'<img([^>]*?)alt=""', r'<img\1alt="Illustration from the article"', raw_html)
    raw_html = re.sub(r"<img(?![^>]*\balt=)", '<img alt="Illustration from the article"', raw_html)
    return raw_html


def readable_slug(slug: str) -> str:
    readable = re.sub(r"-[0-9a-f]{10,12}$", "", slug)
    readable = re.sub(r"[^a-z0-9-]+", "-", readable.lower()).strip("-")
    return readable or slug


def excerpt(text: str, limit: int = 180) -> str:
    plain = re.sub(r"<[^>]+>", " ", text)
    plain = re.sub(r"[#>*`]", "", plain)
    plain = re.sub(r"\bUmairQA\b", " ", plain, flags=re.I)
    plain = re.sub(r"\b\d+\s+(?:hour|day|minute)s?\s+ago\b", " ", plain, flags=re.I)
    plain = re.sub(
        r"\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},\s+\d{4}\b",
        " ",
        plain,
        flags=re.I,
    )
    plain = re.sub(r"Cover image generated with\s+\w+", " ", plain, flags=re.I)
    plain = re.sub(r"Press enter or click to view image in full size", " ", plain, flags=re.I)
    plain = re.sub(r"Experienced SDET skilled in[^.]*\.", " ", plain, flags=re.I)
    plain = re.sub(r"\s+", " ", plain).strip(" -·")
    lead = re.match(r"^([A-Z][A-Za-z0-9+ /-]{2,42})\s+([A-Z].+)$", plain)
    if lead and "." not in lead.group(1) and len(lead.group(1).split()) <= 4:
        plain = lead.group(2)
    if len(plain) <= limit:
        return plain
    return plain[: limit - 1].rsplit(" ", 1)[0] + "…"


def is_truncated(body: str, raw: str) -> bool:
    if "Written by UmairQA" not in raw:
        return False
    if len(body) >= 3200:
        return False
    endings = ("conclusion", "wrapping up", "key takeaways", "in short", "further considerations", "final thoughts")
    lowered = body.lower()
    if any(token in lowered for token in endings):
        return False
    return len(body) < 2800


def localize_remote_images(body_html: str, post_key: str) -> str:
    urls = re.findall(r'src="(https://(?:cdn-images-1|miro)\.medium\.com/[^"]+)"', body_html)
    for index, url in enumerate(dict.fromkeys(urls), start=1):
        ext = ".png" if ".png" in url.lower() else ".jpg"
        dest = COVERS / f"{post_key}-inline-{index}{ext}"
        COVERS.mkdir(parents=True, exist_ok=True)
        if not dest.exists():
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=30) as response:
                    dest.write_bytes(response.read())
            except Exception:
                continue
        body_html = body_html.replace(url, f"/assets/blog/{dest.name}")
    return body_html


def download_cover(post_key: str, url: str) -> str:
    if not url:
        return ""
    COVERS.mkdir(parents=True, exist_ok=True)
    ext = ".jpg"
    if ".png" in url.lower():
        ext = ".png"
    elif ".jpeg" in url.lower() or ".jpg" in url.lower():
        ext = ".jpg"
    dest = COVERS / f"{post_key}{ext}"
    if not dest.exists():
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=30) as response:
                dest.write_bytes(response.read())
        except Exception:
            return ""
    return f"/assets/blog/{dest.name}"


def page_chrome(title: str, description: str, canonical: str, body: str, extra_head: str = "", robots: str = "index,follow") -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#F6F7F5">
  <meta name="description" content="{html.escape(description)}">
  <meta name="author" content="Umair Haider">
  <meta name="robots" content="{html.escape(robots)}">
  <link rel="canonical" href="{html.escape(canonical)}">
  <link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet">
  <meta property="og:type" content="article">
  <meta property="og:title" content="{html.escape(title)}">
  <meta property="og:description" content="{html.escape(description)}">
  <meta property="og:url" content="{html.escape(canonical)}">
  <meta property="og:image" content="{SITE}/assets/og-image.png">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{html.escape(title)}">
  <meta name="twitter:description" content="{html.escape(description)}">
  <meta name="twitter:image" content="{SITE}/assets/og-image.png">
  <title>{html.escape(title)}</title>
  {extra_head}
  <link rel="stylesheet" href="/styles.css">
</head>
<body>
  <a class="skip-link" href="#main">Skip to content</a>
  <header class="site-header">
    <div class="container header-inner">
      <a class="wordmark" href="/" aria-label="Umair Haider, home"><span class="wordmark-mark">UH</span><span>Umair Haider</span></a>
      <nav class="primary-nav" id="primary-nav" aria-label="Primary navigation">
        <a href="/#about">About</a><a href="/#experience">Experience</a><a href="/#work">Work</a><a href="/blog/">Writing</a>
      </nav>
      <div class="header-actions">
        <a class="button button-small button-dark header-cta" href="/#contact">Book a 20-minute call</a>
        <button class="menu-toggle" type="button" aria-expanded="false" aria-controls="primary-nav" aria-label="Open navigation">Menu</button>
      </div>
    </div>
  </header>
  <main id="main">
    {body}
  </main>
  <footer class="site-footer">
    <div class="container footer-main"><a class="wordmark" href="/"><span class="wordmark-mark">UH</span><span>Umair Haider</span></a><p>Senior QA Automation Engineer.<br>Playwright, TypeScript, remote.</p><div class="footer-links"><a href="https://github.com/umair-sqa" target="_blank" rel="noopener noreferrer">GitHub</a><a href="https://www.linkedin.com/in/umairqa/" target="_blank" rel="noopener noreferrer">LinkedIn</a><a href="https://umairqa.medium.com/" target="_blank" rel="noopener noreferrer">Medium</a><a href="https://upwork.com/freelancers/umairqa" target="_blank" rel="noopener noreferrer">Upwork</a><a href="https://www.toptal.com/developers/resume/umair-haider1" target="_blank" rel="noopener noreferrer">Toptal</a><a href="/blog/">Writing</a><a href="/assets/Umair_Haider_CV.pdf" download>CV</a><a href="mailto:umaircheema0210@gmail.com">Email</a></div></div>
    <div class="container footer-bottom"><span>© <span id="current-year">2026</span> Umair Haider</span><a href="#main">Back to top</a></div>
  </footer>
  <script src="/script.js" defer></script>
</body>
</html>
"""


def load_catalog() -> list[dict]:
    catalog_path = ROOT / "content" / "medium" / "catalog.json"
    if catalog_path.exists():
        return json.loads(catalog_path.read_text())
    return json.loads((ROOT / "content-posts-catalog.json").read_text())


def build_posts() -> list[dict]:
    posts = []
    for item in load_catalog():
        slug = item["slug"]
        key = post_id(slug)
        if key in EXCLUDED_IDS or key in OFF_TOPIC_IDS:
            continue
        raw_path = RAW / f"{key}.md"
        rss_path = RSS_HTML / f"{key}.html"
        if not raw_path.exists() and not rss_path.exists():
            continue
        raw = raw_path.read_text() if raw_path.exists() else ""
        title, date, cover, body_md = clean_markdown(raw) if raw else ("", "", "", "")
        if not title:
            title = item.get("title") or ""
        if not title:
            for line in (body_md or "").splitlines():
                if line.strip() and not line.startswith("#"):
                    title = line.strip()
                    break
        if not title:
            title = slug.replace("-", " ")
        if not date:
            date = item.get("lastmod") or ""
        truncated = bool(body_md) and is_truncated(body_md, raw)
        if rss_path.exists():
            body_html = rss_html_to_clean(rss_path.read_text())
            truncated = False
            source = "rss"
        else:
            body_html = markdown_to_html(body_md)
            source = "medium-fetch"
        body_html = localize_remote_images(body_html, key)
        local_cover = download_cover(key, cover)
        posts.append({
            "id": key,
            "path": readable_slug(slug),
            "slug": slug,
            "title": title,
            "date": date,
            "url": item["url"].split("?")[0],
            "cover": local_cover,
            "excerpt": excerpt(body_md or re.sub(r"<[^>]+>", " ", body_html)),
            "html": body_html,
            "truncated": truncated,
            "source": source,
            "tags": item.get("tags") or [],
        })
    posts.sort(key=lambda post: post["date"], reverse=True)
    return posts


def reset_blog_dir() -> None:
    BLOG.mkdir(exist_ok=True)
    for child in BLOG.iterdir():
        if child.is_dir():
            shutil.rmtree(child)
        elif child.name != "index.html":
            child.unlink()


def redirect_page(target: str, label: str) -> str:
    return (
        "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\">"
        f"<meta http-equiv=\"refresh\" content=\"0; url={html.escape(target)}\">"
        f"<title>Redirecting — {html.escape(label)}</title></head>"
        f"<body><p>This page moved to <a href=\"{html.escape(target)}\">{html.escape(label)}</a>.</p></body></html>\n"
    )


def removed_routes() -> list[tuple[str, str]]:
    routes = list(COMMENT_REDIRECTS)
    for item in load_catalog():
        key = post_id(item["slug"])
        if key in OFF_TOPIC_IDS:
            routes.append((key, readable_slug(item["slug"])))
    return routes


def write_blog(posts: list[dict]) -> None:
    reset_blog_dir()
    full_posts = [post for post in posts if not post["truncated"]]
    preview_posts = [post for post in posts if post["truncated"]]
    cards = []
    for post in full_posts:
        cards.append(
            f"""<article class="blog-card">
              <time datetime="{html.escape(post['date'])}">{html.escape(post['date'])}</time>
              <div>
                <a href="/blog/{post['path']}/"><h2>{html.escape(post['title'])}</h2></a>
                <p>{html.escape(post['excerpt'])}</p>
              </div>
            </article>"""
        )
    medium_cards = []
    for post in preview_posts:
        medium_cards.append(
            f"""<article class="blog-card">
              <time datetime="{html.escape(post['date'])}">{html.escape(post['date'])}</time>
              <div>
                <a href="{html.escape(post['url'])}" target="_blank" rel="noopener noreferrer"><h2>{html.escape(post['title'])}</h2></a>
                <p>{html.escape(post['excerpt'])}</p>
              </div>
            </article>"""
        )
    index_body = f"""
    <section class="blog-hero">
      <div class="container">
        <p class="eyebrow">WRITING</p>
        <h1>Notes on testing,<br><span class="serif-accent">automation, and QA.</span></h1>
        <p class="hero-lede">Full articles on this site, plus shorter Medium previews listed separately.</p>
      </div>
    </section>
    <section class="container">
      <div class="blog-list">
        {''.join(cards)}
      </div>
    </section>
    <section class="container blog-more">
      <h2>More on Medium</h2>
      <p class="hero-lede">These stories are public previews. The full text is on Medium.</p>
      <div class="blog-list">
        {''.join(medium_cards)}
      </div>
    </section>
    """
    blog_ld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": "Writing — Umair Haider",
        "url": f"{SITE}/blog/",
        "isPartOf": {"@type": "Blog", "name": "Umair Haider", "url": f"{SITE}/blog/"},
        "author": {"@type": "Person", "name": "Umair Haider", "url": f"{SITE}/"},
    }
    (BLOG / "index.html").write_text(page_chrome(
        "Writing — Umair Haider",
        "Articles by Umair Haider on QA automation, Playwright, and software testing.",
        f"{SITE}/blog/",
        index_body,
        f'<script type="application/ld+json">{json.dumps(blog_ld, ensure_ascii=False)}</script>',
    ))

    redirects = []
    retired = []
    for post in posts:
        folder = BLOG / post["path"]
        folder.mkdir(exist_ok=True)
        redirects.append((post["id"], post["path"]))
        local_url = f"{SITE}/blog/{post['path']}/"
        full_text = not post["truncated"]
        canonical = local_url if full_text else post["url"]
        robots = "index,follow" if full_text else "noindex,follow"
        cover = ""
        if post["cover"]:
            cover = f'<img class="post-cover" src="{post["cover"]}" alt="Cover image for {html.escape(post["title"])}">'
        preview = ""
        if post["truncated"]:
            preview = (
                '<p class="preview-note">Medium shows only a public preview of this member story. '
                f'The full article is on <a href="{html.escape(post["url"])}" target="_blank" rel="noopener noreferrer">Medium</a>.</p>'
            )
        tags = "".join(f"<span>{html.escape(tag)}</span>" for tag in post["tags"])
        tag_row = f'<div class="tag-row-light">{tags}</div>' if tags else ""
        ld = {
            "@context": "https://schema.org",
            "@type": "BlogPosting",
            "headline": post["title"],
            "datePublished": post["date"],
            "author": {
                "@type": "Person",
                "name": "Umair Haider",
                "url": f"{SITE}/",
            },
            "url": canonical,
            "mainEntityOfPage": canonical,
            "image": f"{SITE}{post['cover']}" if post["cover"] else f"{SITE}/assets/og-image.png",
        }
        extra = f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>'
        medium_note = (
            f'<p class="medium-note">Also published on <a href="{html.escape(post["url"])}" target="_blank" rel="noopener noreferrer">Medium</a>.</p>'
            if full_text
            else f'<p class="medium-note">Read the full story on <a href="{html.escape(post["url"])}" target="_blank" rel="noopener noreferrer">Medium</a>.</p>'
        )
        body = f"""
        <article class="post-shell">
          <div class="container">
            <p class="post-meta"><time datetime="{html.escape(post['date'])}">{html.escape(post['date'])}</time> · Umair Haider</p>
            <h1>{html.escape(post['title'])}</h1>
            {tag_row}
            {medium_note}
            {cover}
            {preview}
            <div class="post-body">
              {post['html']}
            </div>
            {medium_note}
            <aside class="post-cta">
              <h2>Need reliable release checks?</h2>
              <p>Book a short call or hire me for a test suite audit, a Playwright framework, or monthly QA support.</p>
              <div class="hero-actions">
                <a class="button button-dark" href="/#contact">Book a call</a>
                <a class="button button-ghost" href="/#contact">Hire me</a>
              </div>
            </aside>
          </div>
        </article>
        """
        (folder / "index.html").write_text(page_chrome(
            f"{post['title']} — Umair Haider",
            post["excerpt"] or post["title"],
            canonical,
            body,
            extra,
            robots,
        ))
        legacy = BLOG / post["id"]
        legacy.mkdir(exist_ok=True)
        target = f"/blog/{post['path']}/"
        (legacy / "index.html").write_text(redirect_page(target, post["title"]))
    for post_id_value, path in removed_routes():
        retired.append((f"/blog/{post_id_value}", "/blog/"))
        retired.append((f"/blog/{post_id_value}/", "/blog/"))
        retired.append((f"/blog/{path}", "/blog/"))
        retired.append((f"/blog/{path}/", "/blog/"))
        for name in {post_id_value, path}:
            folder = BLOG / name
            folder.mkdir(exist_ok=True)
            (folder / "index.html").write_text(redirect_page("/blog/", "Writing"))
    write_vercel_redirects(redirects, retired)


def update_homepage(posts: list[dict]) -> None:
    index = (ROOT / "index.html").read_text()
    items = []
    for post in [item for item in posts if not item["truncated"]][:3]:
        items.append(
            f"""<article class="writing-item">
              <time datetime="{html.escape(post['date'])}">{html.escape(post['date'])}</time>
              <a href="/blog/{post['path']}/"><h3>{html.escape(post['title'])}</h3><p>{html.escape(post['excerpt'])}</p></a>
            </article>"""
        )
    block = "<!-- latest-writing:start -->\n        <div class=\"writing-list\" id=\"latest-writing\">\n          " + "\n          ".join(items) + "\n        </div>\n        <!-- latest-writing:end -->"
    index = re.sub(
        r"<!-- latest-writing:start -->.*?<!-- latest-writing:end -->",
        block,
        index,
        flags=re.S,
    )
    (ROOT / "index.html").write_text(index)


def write_vercel_redirects(redirects: list[tuple[str, str]], retired: list[tuple[str, str]]) -> None:
    rules = []
    for post_id_value, path in redirects:
        rules.append({"source": f"/blog/{post_id_value}", "destination": f"/blog/{path}/", "permanent": True})
        rules.append({"source": f"/blog/{post_id_value}/", "destination": f"/blog/{path}/", "permanent": True})
    for source, destination in retired:
        rules.append({"source": source, "destination": destination, "permanent": True})
    (ROOT / "vercel.json").write_text(json.dumps({"redirects": rules}, indent=2) + "\n")


def write_sitemap(posts: list[dict]) -> None:
    today = datetime.utcnow().strftime("%Y-%m-%d")
    entries = [(f"{SITE}/", today), (f"{SITE}/blog/", today)]
    entries += [(f"{SITE}/blog/{post['path']}/", post["date"] or today) for post in posts if not post["truncated"]]
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for url, lastmod in entries:
        lines.append("  <url>")
        lines.append(f"    <loc>{url}</loc>")
        lines.append(f"    <lastmod>{lastmod}</lastmod>")
        lines.append("  </url>")
    lines.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(lines) + "\n")


def write_llms(posts: list[dict]) -> None:
    lines = [
        "# Umair Haider",
        "",
        "> Senior QA Automation Engineer with 5+ years of experience. Playwright, Cypress, and TypeScript. Web, mobile, and API testing for UK and US remote teams. Based in Sargodha, Pakistan.",
        "",
        "## Contact",
        "",
        "- Email: umaircheema0210@gmail.com",
        "- Site: https://www.umair-haider.com/",
        "- CV: https://www.umair-haider.com/assets/Umair_Haider_CV.pdf",
        "- LinkedIn: https://www.linkedin.com/in/umairqa/",
        "- GitHub: https://github.com/umair-sqa",
        "- Medium: https://umairqa.medium.com/",
        "- Upwork: https://upwork.com/freelancers/umairqa",
        "- Toptal: https://www.toptal.com/developers/resume/umair-haider1",
        "",
        "## Current role",
        "",
        "- QA Automation Engineer, Alchemy Global Solutions, UK remote, July 2023 – present",
        "- Freelance QA Automation Engineer, 2019 – 2023",
        "- Contract QA Automation Engineer, Fabletics / TechStyle, October 2026 – present",
        "",
        "## Education",
        "",
        "- M.Sc Computer Science, University of Central Punjab, 2017 – 2019",
        "",
        "## Skills",
        "",
        "- Test automation: Playwright, Cypress, Selenium, Robot Framework, Appium, TypeScript, JavaScript, Python",
        "- API and performance: Postman, REST APIs, JMeter, K6",
        "- CI/CD: GitHub Actions, Jenkins, CircleCI, Git",
        "- AI-assisted testing: Claude Code, GitHub Copilot, MCP servers",
        "",
        "## Selected results",
        "",
        "- 1,000+ automated tests built across his career",
        "- Built 185 automated tests from scratch on the Fabletics project",
        "- Cut full regression to about 20 minutes with 3 parallel CI lanes",
        "- Passed 39/39 UAT checks on production-backed data",
        "- Automated a 240-case B2B order workflow in 4 days",
        "- Jupiter: automated coverage up to 80%",
        "- Callisto: up to 40% less manual testing effort",
        "",
        "## Public projects",
        "",
        "- TestForge: https://github.com/umair-sqa/testforge",
        "- QA Automation Skills: https://github.com/umair-sqa/qa-automation-skills",
        "- Playwright Selectors: https://github.com/umair-sqa/playwright-selectors",
        "- Cypress API: https://github.com/umair-sqa/cypress-api",
        "- Gears UP POS: https://github.com/umair-sqa/gears-up",
        "- Premium Browser Collection: https://github.com/umair-sqa/premium-browser-collection",
        "",
        "## Writing",
        "",
        "Blog index: https://www.umair-haider.com/blog/",
        "",
    ]
    for post in posts:
        if post["truncated"]:
            continue
        lines.append(f"- {post['date']}: {post['title']} — https://www.umair-haider.com/blog/{post['path']}/ (also on Medium: {post['url']})")
    lines.append("")
    (ROOT / "llms.txt").write_text("\n".join(lines))


def main() -> None:
    posts = build_posts()
    snapshot = [{k: v for k, v in post.items() if k != "html"} for post in posts]
    (ROOT / "content" / "medium").mkdir(parents=True, exist_ok=True)
    (ROOT / "content" / "medium" / "posts.json").write_text(json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n")
    write_blog(posts)
    update_homepage(posts)
    write_sitemap(posts)
    write_llms(posts)
    full = [post for post in posts if not post["truncated"]]
    truncated = [post["title"] for post in posts if post["truncated"]]
    print(f"generated {len(posts)} posts; {len(full)} full self-canonical; {len(truncated)} noindexed previews; {len(OFF_TOPIC_IDS)} off-topic removed")
    for title in truncated:
        print("preview:", title)


if __name__ == "__main__":
    main()
