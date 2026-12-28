import {readFileSync} from 'node:fs';
import {join} from 'node:path';

import {expect, type Page, test} from '@playwright/test';

// The Design control in Settings > Appearance is the library's own (PresetService, lifekit-common
// 7): no `data-preset` on <html> is the Warm look, `data-preset="calm"` is Calm, and the choice is
// kept on the device under `cmn-preset`.
const fixture = (name: string): unknown =>
  JSON.parse(readFileSync(join(__dirname, 'fixtures', `${name}.json`), 'utf8'));

const FEEDS = fixture('feeds') as Record<string, string>;

// Each look's `--radius-md`, read from the installed stylesheet that declares it, tells the two
// looks apart on the page.
const declaredRadius = (stylesheet: string): string => {
  const css = readFileSync(require.resolve(`@lifekit-hq/tokens/${stylesheet}`), 'utf8');
  const value = /--radius-md:\s*([^;]+);/.exec(css)?.[1]?.trim();
  if (!value) throw new Error(`@lifekit-hq/tokens/${stylesheet} declares no --radius-md`);
  return value;
};
const WARM_RADIUS = declaredRadius('theme.css');
const CALM_RADIUS = declaredRadius('presets/calm.css');

const radius = (page: Page): Promise<string> =>
  page.evaluate(() =>
    getComputedStyle(document.documentElement).getPropertyValue('--radius-md').trim()
  );

const design = (page: Page) => page.getByRole('radiogroup', {name: 'Design'});

test.beforeEach(async ({page}) => {
  await page.route(
    url => url.pathname in FEEDS,
    route => route.fulfill({json: fixture(FEEDS[new URL(route.request().url()).pathname])})
  );
  await page.route('**/api/me/preferences', route =>
    route.fulfill({json: route.request().postDataJSON() ?? {appearance: {theme: 'system'}}})
  );
});

test('Warm is the default and the Design control shows it chosen', async ({page}) => {
  await page.goto('/console/settings');

  await expect(page.locator('html')).not.toHaveAttribute('data-preset', /.*/);
  expect(await radius(page)).toBe(WARM_RADIUS);
  await expect(design(page).getByRole('radio', {name: 'Warm'})).toBeChecked();
  await expect(design(page).getByRole('radio', {name: 'Calm'})).not.toBeChecked();
});

test('Calm restyles the app at once and is kept across a reload', async ({page}) => {
  expect(CALM_RADIUS).not.toBe(WARM_RADIUS);
  await page.goto('/console/settings');

  await design(page).getByRole('radio', {name: 'Calm'}).click();
  await expect(page.locator('html')).toHaveAttribute('data-preset', 'calm');
  expect(await radius(page)).toBe(CALM_RADIUS);
  expect(await page.evaluate(() => localStorage.getItem('cmn-preset'))).toBe('calm');

  await page.reload();
  await expect(page.locator('html')).toHaveAttribute('data-preset', 'calm');
  await expect(design(page).getByRole('radio', {name: 'Calm'})).toBeChecked();

  await design(page).getByRole('radio', {name: 'Warm'}).click();
  await expect(page.locator('html')).not.toHaveAttribute('data-preset', /.*/);
  expect(await radius(page)).toBe(WARM_RADIUS);
});

// The console on lifekit-common 6 offered Lifekit (the default), Carbon and Linear, and kept the
// choice under `cmn-preset`. 7.0 removed Carbon and Lifekit and renamed Linear to Calm
// (lifekit-common docs/MIGRATING-TO-7.md), so a device that chose one of them before the upgrade
// must open on a look 7 still offers, with the Design control showing it chosen.
for (const {stored, look, preset, px} of [
  {stored: 'lifekit', look: 'Warm', preset: null, px: WARM_RADIUS},
  {stored: 'carbon', look: 'Warm', preset: null, px: WARM_RADIUS},
  {stored: 'linear', look: 'Calm', preset: 'calm', px: CALM_RADIUS},
]) {
  test(`a device that chose ${stored} on lifekit-common 6 opens on ${look}`, async ({page}) => {
    await page.addInitScript(id => localStorage.setItem('cmn-preset', id), stored);
    await page.goto('/console/settings');

    if (preset === null) {
      await expect(page.locator('html')).not.toHaveAttribute('data-preset', /.*/);
    } else {
      await expect(page.locator('html')).toHaveAttribute('data-preset', preset);
    }
    expect(await radius(page)).toBe(px);
    await expect(design(page).getByRole('radio', {name: look})).toBeChecked();
  });
}
