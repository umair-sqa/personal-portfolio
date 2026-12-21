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

test('primary call to action books a call and the CV stays secondary', async ({ page }) => {
  await expect(page.locator('.header-cta')).toHaveText('Book a 20-minute call');
  await expect(page.locator('.header-cta')).toHaveAttribute('href', '#contact');
  await expect(page.locator('.hero-actions').getByRole('link', { name: 'Book a 20-minute call' })).toHaveAttribute('href', '#contact');
  await expect(page.locator('#home .hero-actions').getByRole('link', { name: 'Download CV' })).toHaveAttribute('href', /Umair_Haider_CV\.pdf/);
  await expect(page.getByText('Playwright automation that cuts regression to minutes')).toBeVisible();
  await expect(page.locator('.photo-slot figcaption')).toHaveText('Available for contract and remote QA work');
  await expect(page.getByText(/based on the work in my CV/i)).toHaveCount(0);
  await expect(page.getByRole('heading', { name: 'Ways to work together' })).toBeVisible();
  await expect(page.locator('.offer-grid article')).toHaveCount(3);
});

test('contact form opens a prefilled mail draft', async ({ page }) => {
  await page.locator('#contact-form input[name="name"]').fill('Alex Client');
  await page.locator('#contact-form input[name="email"]').fill('alex@example.com');
  await page.locator('#contact-form textarea[name="message"]').fill('We need a Playwright audit.');
  await page.locator('#contact-form button[type="submit"]').click();
  const mailto = await page.locator('#contact-form').getAttribute('data-mailto');
  expect(mailto).toContain('mailto:umaircheema0210@gmail.com?');
  expect(decodeURIComponent(mailto)).toContain('Alex Client');
  expect(decodeURIComponent(mailto)).toContain('alex@example.com');
  expect(decodeURIComponent(mailto)).toContain('We need a Playwright audit.');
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

test('full posts are self-canonical and previews stay off the sitemap', async ({ page, request }) => {
  await page.goto('/blog/');
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Notes on testing');
  await expect(page.getByRole('heading', { name: 'More on Medium' })).toBeVisible();
  await expect(page.locator('meta[property="og:image"]')).toHaveAttribute('content', /og-image\.png$/);
  const indexLd = JSON.parse(await page.locator('script[type="application/ld+json"]').first().textContent());
  expect(indexLd['@type']).toBe('CollectionPage');
  await page.goto('/blog/claude-can-drive-the-browser-now-heres-how-i-d-use-it-as-a-tester/');
  await expect(page.locator('link[rel="canonical"]')).toHaveAttribute('href', 'https://www.umair-haider.com/blog/claude-can-drive-the-browser-now-heres-how-i-d-use-it-as-a-tester/');
  await expect(page.locator('meta[name="robots"]')).toHaveAttribute('content', 'index,follow');
  await expect(page.getByText(/Also published on/i).first()).toBeVisible();
  await expect(page.getByRole('link', { name: 'Book a call' })).toHaveAttribute('href', '/#contact');
  await expect(page.getByRole('link', { name: 'Hire me' }).last()).toHaveAttribute('href', '/#contact');
  const raw = await page.locator('script[type="application/ld+json"]').first().textContent();
  const data = JSON.parse(raw);
  expect(data['@type']).toBe('BlogPosting');
  expect(data.url).toBe('https://www.umair-haider.com/blog/claude-can-drive-the-browser-now-heres-how-i-d-use-it-as-a-tester/');
  await page.goto('/blog/playwright-network-interception-a-complete-guide-to-mocking-modifying-and-monitoring-api-traffic/');
  await expect(page.locator('meta[name="robots"]')).toHaveAttribute('content', 'noindex,follow');
  const sitemap = await (await request.get('/sitemap.xml')).text();
  const llms = await (await request.get('/llms.txt')).text();
  expect(sitemap).toContain('/blog/claude-can-drive-the-browser-now-heres-how-i-d-use-it-as-a-tester/');
  expect(sitemap).not.toContain('playwright-network-interception');
  expect(llms).not.toContain('playwright-network-interception');
  expect(sitemap).not.toMatch(/bluetooth|mysql|sorting-algorithms|interview-prep/);
});

test('Medium comments and off-topic posts redirect to the blog', async ({ page, request }) => {
  for (const path of ['/blog/', '/sitemap.xml', '/llms.txt']) {
    const body = await (await request.get(path)).text();
    expect(body).not.toMatch(/great-roadmap|i-literally-tell-chatgpt|bluetooth-disconnection|set-up-mysql|sorting-algorithms/);
  }
  await page.goto('/blog/great-roadmap/');
  await expect(page).toHaveURL(/\/blog\/$/);
  await page.goto('/blog/how-to-set-up-mysql-on-macos/');
  await expect(page).toHaveURL(/\/blog\/$/);
});

test('headline stats show final values at full size', async ({ page }) => {
  const values = page.locator('.stat-value');
  expect(await values.allTextContents()).toEqual(['5+', '1,000+', '~20-min', '80%', '40%']);
  await expect(page.getByText('automated tests built', { exact: true })).toBeVisible();
  await expect(page.getByRole('heading', { name: /185 automated tests built from scratch on the Fabletics project/ })).toBeVisible();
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
