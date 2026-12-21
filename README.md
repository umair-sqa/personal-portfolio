# Umair Haider — Portfolio

A static-first professional portfolio built by following **Book 02 — Build a Professional Portfolio Website** from the AI App Builder Prompt Books.

**Design approval:** Editorial Engineering (Direction A), with both light and dark themes.  
**Primary stack:** HTML, CSS, vanilla JavaScript, Vercel, Playwright.  
**Content workflow:** Git-backed source files.  
**Backend/database:** Not required for the approved scope.

## Project goals

Present Umair's professional positioning, capabilities, selected public work and engineering approach in a responsive, accessible and maintainable portfolio.

## Features

- Editorial visual system with original CSS project artwork.
- Light/dark theme toggle with local preference persistence.
- Responsive navigation and project category filters.
- Semantic landmarks, skip link, keyboard focus and reduced-motion support.
- Six verified public GitHub project destinations.
- Email, LinkedIn, Medium and Upwork contact/profile links.\n- Toptal Top 3% Talent credential with a direct, safely opened profile/hiring link.
- SEO metadata, canonical URL, sitemap, robots policy and social preview asset.
- Custom not-found page.
- Playwright browser tests and GitHub Actions workflow.

## Local setup

Prerequisites: Node.js 22 or compatible current LTS, npm, Python 3, and Git.

```bash
npm install
npx playwright install chromium
npm test
npm run serve
```

Open http://localhost:4173.

The site itself has no runtime package dependency. Node/npm and Playwright are used only for automated verification. CI currently uses `npm install`; a committed `package-lock.json` is still outstanding and should be added before routine dependency upgrades to make test-tool resolution fully reproducible. Python's standard-library HTTP server is used for local preview.

## Content maintenance

- Edit professional copy and sections in `index.html`.
- Update the project cards in the Selected Work section. Keep links pointed at public, owner-approved destinations.
- Update design tokens and responsive styles in `styles.css`.
- Update interactions in `script.js`.
- Update metadata and canonical URLs in `index.html`, `robots.txt` and `sitemap.xml` if the public site URL changes.
- Replace the profile avatar only with an image intentionally approved for public use.
- The downloadable CV is `assets/Umair_Haider_CV.pdf`.
- The hero photo and the Person structured data use the GitHub profile avatar. To change it, update both image URLs in `index.html`.
- Medium comments that appear as posts are kept off the site by `EXCLUDED_IDS` in `scripts/generate_blog.py`.

## Refreshing Medium articles

The blog is static HTML generated from a committed snapshot. Medium’s RSS feed returns about the 10 latest posts, and the publication sitemap lists the rest.

```bash
npm run import:blog
```

That command:

1. Reads `https://umairqa.medium.com/sitemap/sitemap.xml` and `https://medium.com/feed/@umairqa`.
2. Saves full article HTML when the RSS item includes it, under `content/medium/rss/`.
3. Keeps previously saved public article text in `content/medium/raw/<post-id>.md`.
4. Regenerates `/blog/`, each post page, the homepage “Latest writing” teaser, `sitemap.xml`, and `llms.txt`.

Full-text posts use a self-referencing canonical on this site and keep a small “Also published on Medium” link. Preview-only posts are `noindex,follow`, stay off `sitemap.xml` and `llms.txt`, and are listed on `/blog/` under “More on Medium”. Off-topic posts and Medium comments redirect to `/blog/`.

If Medium only returns a member preview for a story, the site publishes that public preview and says so, with a link to the full Medium article. To replace a preview later, save the fuller public text to `content/medium/raw/<post-id>.md` and run `npm run generate:blog`.

Vercel serves the committed static files. Do not add a `build` script unless the deploy is intentionally changed to generate pages during the Vercel build.

## Privacy and security

- No contact form, database, authentication, analytics, cookies for tracking, or visitor data collection.
- Contact is via an explicit email link; no simulated submission or false delivery confirmation.
- External links opened in a new tab use `rel="noopener noreferrer"`.
- No API keys or secrets are required.
- Google Fonts and the GitHub avatar are external requests. If a fully self-hosted/privacy-minimal deployment is preferred, download properly licensed font files and use a locally approved portrait asset.
- Review the public content and all linked assets before deployment.

## Deployment

This repository is intended for GitHub Pages. Configure Pages to deploy from the `main` branch root after merging the implementation. The canonical URL currently assumes:

`https://umair-sqa.github.io/experiment-portfolio/`

Confirm the Pages URL and update canonical/social metadata and sitemap if GitHub Pages assigns a different URL. No paid service is required.

## Validation status

The repository includes browser tests and a CI workflow. These are test definitions, not proof that the workflow has passed. Record actual GitHub Actions results before marking browser validation PASS.

- [x] Clean dependency install — GitHub Actions completed successfully; npm reported 0 vulnerabilities in the installed dependency tree.
- [x] Playwright Chromium installation — GitHub Actions.
- [x] Desktop browser suite — passed.
- [x] Mobile browser suite — passed.
- [x] Combined result: 15 passed, 1 expected skip (mobile-only navigation test skipped on desktop). [PR workflow run](https://github.com/umair-sqa/experiment-portfolio/actions/runs/47174624583).
- [ ] Manual keyboard and screen-reader spot checks
- [ ] Contrast review against WCAG 2.2 AA target
- [ ] Visual review at 320–375px, tablet, laptop and wide desktop
- [ ] Content and permission owner sign-off
- [x] Vercel production deployment and custom-domain URL verification

## Book 02 prompt traceability

| Prompt | Implementation / evidence |
|---|---|
| P11–P12 | Approved editorial art direction and tokens in `styles.css` |
| P13–P15 | Page hierarchy and this implementation; formal UI spec in `docs/UI-SPECIFICATION.md` |
| P16–P18 | Shared shell, navigation, home and about content in `index.html` |
| P19–P21 | Project index, approach and capability sections in `index.html` |
| P22 | Git-backed HTML content workflow |
| P23 | Email link chosen instead of a form; no simulated send |
| P24 | GitHub-hosted profile avatar; no unverified CV file published |
| P25–P26 | Metadata, sitemap, social artwork and lean static implementation |
| P27–P28 | Responsive/accessibility implementation and security notes; manual audits pending |
| P29–P30 | Playwright suite, CI workflow and visual QA checklist |
| P31–P32 | Build/deployment configuration; actual Pages deployment pending |
| P33–P34 | This README, handover and acceptance matrix |

## License

Personal portfolio content and design. Do not reuse personal content, portrait or branding without permission.
