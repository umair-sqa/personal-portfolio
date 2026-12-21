const { test, expect } = require('@playwright/test');

test.beforeEach(async ({ page }) => {
  await page.goto('/');
});

test('homepage communicates the portfolio owner and positioning', async ({ page }) => {
  await expect(page).toHaveTitle(/Umair Haider/);
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Umair Haider');
  await expect(page.getByText(/Senior QA Automation Engineer/i).first()).toBeVisible();
  await expect(page.getByText(/5\+ years/i).first()).toBeVisible();
  await expect(page.getByText(/Sargodha, Pakistan/i).first()).toBeVisible();
  await expect(page.getByRole('link', { name: /Download CV/i }).first()).toHaveAttribute('href', /Umair_Haider_CV\.pdf/);
  await expect(page.locator('meta[property="og:image"]')).toHaveAttribute('content', /og-image\.png$/);
});

test('primary navigation reaches the main portfolio sections', async ({ page }) => {
  if ((page.viewportSize()?.width ?? 1024) <= 700) await page.locator('.menu-toggle').click();
  const nav = page.getByRole('navigation', { name: 'Primary navigation' });
  await expect(nav.getByRole('link', { name: 'About' })).toHaveAttribute('href', '#about');
  await expect(nav.getByRole('link', { name: 'Experience' })).toHaveAttribute('href', '#experience');
  await expect(nav.getByRole('link', { name: 'Work' })).toHaveAttribute('href', '#work');
  await expect(nav.getByRole('link', { name: 'Writing' })).toHaveAttribute('href', '/blog/');
});

test('project filters show only matching project categories', async ({ page }) => {
  const cards = page.locator('.project-card');
  await expect(cards).toHaveCount(6);
  await page.getByRole('button', { name: /Development/ }).click();
  await expect(page.locator('.project-card:visible')).toHaveCount(2);
  await page.getByRole('button', { name: /Automation/ }).click();
  await expect(page.locator('.project-card:visible')).toHaveCount(4);
  await page.getByRole('button', { name: /All/ }).click();
  await expect(page.locator('.project-card:visible')).toHaveCount(6);
});

test('external project links use safe new-tab attributes', async ({ page }) => {
  const projectLinks = page.locator('.project-card a.project-link');
  await expect(projectLinks).toHaveCount(6);
  for (const link of await projectLinks.all()) {
    await expect(link).toHaveAttribute('target', '_blank');
    await expect(link).toHaveAttribute('rel', /noopener/);
    await expect(link).toHaveAttribute('href', /^https:\/\/github\.com\/umair-sqa\//);
  }
});

test('contact action uses a real mail link rather than a fake form submission', async ({ page }) => {
  expect(await page.locator('a[href^="mailto:"]').count()).toBeGreaterThanOrEqual(3);
  await expect(page.locator('form')).toHaveCount(0);
});

test('page has no horizontal overflow at the current viewport', async ({ page }) => {
  const dimensions = await page.evaluate(() => ({
    viewport: document.documentElement.clientWidth,
    content: document.documentElement.scrollWidth
  }));
  expect(dimensions.content).toBeLessThanOrEqual(dimensions.viewport);
});

test('mobile menu opens and closes accessibly', async ({ page }) => {
  test.skip((page.viewportSize()?.width ?? 1024) > 700, 'Mobile navigation is only applicable to the mobile project');
  const menu = page.locator('.menu-toggle');
  await menu.click();
  await expect(menu).toHaveAttribute('aria-expanded', 'true');
  await page.getByRole('navigation', { name: 'Primary navigation' }).getByRole('link', { name: 'About' }).click();
  await expect(menu).toHaveAttribute('aria-expanded', 'false');
});

test('Toptal credential is visible and links safely to the verified profile', async ({ page }) => {
  const credential = page.getByRole('link', { name: /Top 3% Talent, vetted by Toptal/i });
  await expect(credential).toBeVisible();
  await expect(credential).toHaveAttribute('href', 'https://www.toptal.com/developers/resume/umair-haider1#nOzOVb');
  await expect(credential).toHaveAttribute('target', '_blank');
  await expect(credential).toHaveAttribute('rel', /noopener/);
  await expect(credential).toContainText('Hire me');
});

test('structured data names the person and public profiles', async ({ page }) => {
  const raw = await page.locator('script[type="application/ld+json"]').first().textContent();
  const data = JSON.parse(raw);
  const person = data['@graph'].find((item) => item['@type'] === 'Person');
  const faq = data['@graph'].find((item) => item['@type'] === 'FAQPage');
  expect(person.jobTitle).toMatch(/Senior QA Automation Engineer/);
  expect(person.worksFor.name).toBe('Alchemy Global Solutions');
  expect(person.alumniOf.name).toBe('University of Central Punjab');
  expect(faq.mainEntity.length).toBeGreaterThanOrEqual(4);
  expect(person.sameAs).toEqual(expect.arrayContaining([
    'https://github.com/umair-sqa',
    'https://www.linkedin.com/in/umairqa/',
    'https://umairqa.medium.com/',
    'https://upwork.com/freelancers/umairqa',
    'https://www.toptal.com/developers/resume/umair-haider1'
  ]));
});

test('blog index and a post keep Medium as the canonical source', async ({ page }) => {
  await page.goto('/blog/');
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Notes on testing');
  await expect(page.locator('.blog-card')).toHaveCount(94);
  await expect(page.locator('meta[property="og:image"]')).toHaveAttribute('content', /og-image\.png$/);
  const indexLd = JSON.parse(await page.locator('script[type="application/ld+json"]').first().textContent());
  expect(indexLd['@type']).toBe('CollectionPage');
  await page.goto('/blog/claude-can-drive-the-browser-now-heres-how-i-d-use-it-as-a-tester/');
  await expect(page.locator('link[rel="canonical"]')).toHaveAttribute('href', /umairqa\.medium\.com\/claude-can-drive-the-browser/);
  await expect(page.getByRole('link', { name: 'Medium' }).first()).toBeVisible();
  await expect(page.getByRole('link', { name: 'Upwork' })).toBeVisible();
  await expect(page.getByRole('link', { name: 'Toptal' })).toBeVisible();
  await expect(page.getByText(/Originally published on/i).first()).toBeVisible();
  const raw = await page.locator('script[type="application/ld+json"]').first().textContent();
  const data = JSON.parse(raw);
  expect(data['@type']).toBe('BlogPosting');
  expect(data.author.name).toBe('Umair Haider');
  expect(data.headline).toMatch(/Claude Can Drive the Browser/);
});

test('Medium comments are not published as posts', async ({ request }) => {
  for (const path of ['/blog/', '/sitemap.xml', '/llms.txt']) {
    const body = await (await request.get(path)).text();
    expect(body).not.toMatch(/great-roadmap|i-literally-tell-chatgpt/);
  }
  expect((await request.get('/blog/great-roadmap/')).status()).toBe(404);
});

test('headline stats show final values at full size', async ({ page }) => {
  const values = page.locator('.stat-value');
  expect(await values.allTextContents()).toEqual(['5+', '185', '~20-min', '80%', '40%']);
  const size = await values.first().evaluate((el) => parseFloat(getComputedStyle(el).fontSize));
  expect(size).toBeGreaterThanOrEqual(28);
});

test('hero uses a real portrait', async ({ page }) => {
  await expect(page.getByRole('img', { name: 'Portrait of Umair Haider' })).toBeVisible();
  await expect(page.locator('[src*="umair-photo"]')).toHaveCount(0);
});

test('mobile menu label fits inside its button', async ({ page }) => {
  test.skip((page.viewportSize()?.width ?? 1024) > 700, 'Mobile only');
  const fits = await page.locator('.menu-toggle').evaluate((el) => el.scrollWidth <= el.clientWidth);
  expect(fits).toBe(true);
});

test('old blog id URLs point at the readable slug', async ({ page }) => {
  await page.goto('/blog/631827c2937d/');
  await expect(page).toHaveURL(/\/blog\/claude-can-drive-the-browser-now-heres-how-i-d-use-it-as-a-tester\/$/);
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Claude Can Drive the Browser');
});
