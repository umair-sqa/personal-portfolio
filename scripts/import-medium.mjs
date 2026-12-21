#!/usr/bin/env node
/**
 * Refresh the Medium snapshot, then regenerate static blog pages.
 *
 * Medium's public RSS returns about the 10 latest posts, and only some of
 * those include the full article HTML. The publication sitemap lists the
 * rest. Article pages are often blocked or member-preview-only for logged-out
 * readers, so this script:
 *   1. Reads the sitemap and RSS
 *   2. Saves any RSS item that includes full HTML
 *   3. Keeps previously saved article text in content/medium/raw
 *   4. Regenerates blog pages, the homepage teaser, sitemap.xml, and llms.txt
 *
 * Run: npm run import:blog
 */

import { mkdir, readFile, writeFile } from "node:fs/promises";
import { spawnSync } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const mediumDir = path.join(root, "content", "medium");
const rssDir = path.join(mediumDir, "rss");

function postId(slug) {
  const match = slug.match(/([0-9a-f]{10,12})$/);
  return match ? match[1] : slug;
}

function decode(text) {
  return text
    .replace(/<!\[CDATA\[([\s\S]*?)\]\]>/g, "$1")
    .replace(/&amp;/g, "&")
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .replace(/&quot;/g, '"');
}

async function fetchText(url) {
  const response = await fetch(url, { headers: { "user-agent": "umair-haider-portfolio-import" } });
  if (!response.ok) throw new Error(`${url} -> ${response.status}`);
  return response.text();
}

function parseSitemap(xml) {
  const posts = [];
  const blocks = xml.match(/<url>[\s\S]*?<\/url>/g) || [];
  for (const block of blocks) {
    const loc = (block.match(/<loc>(.*?)<\/loc>/) || [])[1];
    const lastmod = (block.match(/<lastmod>(.*?)<\/lastmod>/) || [])[1] || "";
    if (!loc) continue;
    const slug = loc.replace(/\/$/, "").split("/").pop();
    if (!/[0-9a-f]{10,12}$/.test(slug)) continue;
    posts.push({ url: loc, slug, lastmod });
  }
  return posts;
}

function parseRss(xml) {
  const items = [];
  const blocks = xml.match(/<item>[\s\S]*?<\/item>/g) || [];
  for (const block of blocks) {
    const title = decode((block.match(/<title>([\s\S]*?)<\/title>/) || [])[1] || "");
    const link = decode((block.match(/<link>([\s\S]*?)<\/link>/) || [])[1] || "").split("?")[0];
    const pubDate = (block.match(/<pubDate>([\s\S]*?)<\/pubDate>/) || [])[1] || "";
    const tags = [...block.matchAll(/<category>([\s\S]*?)<\/category>/g)]
      .map((match) => decode(match[1]))
      .filter((tag) => tag && tag !== "umairqa");
    const contentMatch = block.match(/<content:encoded>([\s\S]*?)<\/content:encoded>/);
    const content = contentMatch ? decode(contentMatch[1]) : "";
    const slug = link.replace(/\/$/, "").split("/").pop();
    items.push({ title, url: link, slug, pubDate, tags, content });
  }
  return items;
}

async function main() {
  await mkdir(rssDir, { recursive: true });
  const sitemap = parseSitemap(await fetchText("https://umairqa.medium.com/sitemap/sitemap.xml"));
  const rss = parseRss(await fetchText("https://medium.com/feed/@umairqa"));
  const bySlug = new Map(sitemap.map((post) => [post.slug, post]));
  for (const item of rss) {
    const existing = bySlug.get(item.slug) || { url: item.url, slug: item.slug, lastmod: "" };
    existing.title = item.title;
    existing.tags = item.tags;
    existing.pubDate = item.pubDate;
    if (item.pubDate) {
      const parsed = new Date(item.pubDate);
      if (!Number.isNaN(parsed.valueOf())) existing.lastmod = parsed.toISOString().slice(0, 10);
    }
    bySlug.set(item.slug, existing);
    if (item.content && item.content.length > 1500) {
      await writeFile(path.join(rssDir, `${postId(item.slug)}.html`), item.content);
      console.log("saved full RSS HTML:", item.title);
    } else {
      console.log("RSS preview only:", item.title);
    }
  }
  const catalog = [...bySlug.values()];
  await writeFile(path.join(mediumDir, "catalog.json"), JSON.stringify(catalog, null, 2) + "\n");
  console.log(`catalog posts: ${catalog.length}`);
  const missing = [];
  for (const post of catalog) {
    const id = postId(post.slug);
    try {
      await readFile(path.join(mediumDir, "raw", `${id}.md`));
    } catch {
      try {
        await readFile(path.join(rssDir, `${id}.html`));
      } catch {
        missing.push(post.url);
      }
    }
  }
  if (missing.length) {
    console.log("No saved article text yet for:");
    for (const url of missing) console.log(" -", url);
    console.log("Save the public article text to content/medium/raw/<post-id>.md, then rerun.");
  }
  const generated = spawnSync("python3", ["scripts/generate_blog.py"], { cwd: root, stdio: "inherit" });
  if (generated.status !== 0) process.exit(generated.status || 1);
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
