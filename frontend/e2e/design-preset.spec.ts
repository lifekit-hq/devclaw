import {readFileSync} from 'node:fs';
import {join} from 'node:path';

import {expect, type Page, test} from '@playwright/test';

// The Design control in Settings > Appearance is the library's own (PresetService, lifekit-common
// 6): no `data-preset` on <html> is the Lifekit look, `data-preset="carbon"` is Carbon, and the
// choice is kept on the device under `cmn-preset`.
const fixture = (name: string): unknown =>
  JSON.parse(readFileSync(join(__dirname, 'fixtures', `${name}.json`), 'utf8'));

const FEEDS = fixture('feeds') as Record<string, string>;

const radius = (page: Page): Promise<string> =>
  page.evaluate(() =>
    getComputedStyle(document.documentElement).getPropertyValue('--radius-md').trim()
  );

test.beforeEach(async ({page}) => {
  await page.route(
    url => url.pathname in FEEDS,
    route => route.fulfill({json: fixture(FEEDS[new URL(route.request().url()).pathname])})
  );
  await page.route('**/api/me/preferences', route =>
    route.fulfill({json: route.request().postDataJSON() ?? {appearance: {theme: 'system'}}})
  );
});

test('Lifekit is the default and the Design control shows it chosen', async ({page}) => {
  await page.goto('/console/settings');

  await expect(page.locator('html')).not.toHaveAttribute('data-preset', /.*/);
  expect(await radius(page)).toBe('6px');
  const design = page.getByRole('radiogroup', {name: 'Design'});
  await expect(design.getByRole('radio', {name: 'Lifekit'})).toBeChecked();
  await expect(design.getByRole('radio', {name: 'Carbon'})).not.toBeChecked();
});

test('Carbon restyles the app at once and is kept across a reload', async ({page}) => {
  await page.goto('/console/settings');
  const design = page.getByRole('radiogroup', {name: 'Design'});
  const lifekit = await radius(page);

  await design.getByRole('radio', {name: 'Carbon'}).click();
  await expect(page.locator('html')).toHaveAttribute('data-preset', 'carbon');
  expect(await radius(page)).not.toBe(lifekit);
  expect(await page.evaluate(() => localStorage.getItem('cmn-preset'))).toBe('carbon');

  await page.reload();
  await expect(page.locator('html')).toHaveAttribute('data-preset', 'carbon');
  await expect(
    page.getByRole('radiogroup', {name: 'Design'}).getByRole('radio', {name: 'Carbon'})
  ).toBeChecked();

  await page
    .getByRole('radiogroup', {name: 'Design'})
    .getByRole('radio', {name: 'Lifekit'})
    .click();
  await expect(page.locator('html')).not.toHaveAttribute('data-preset', /.*/);
  expect(await radius(page)).toBe(lifekit);
});
