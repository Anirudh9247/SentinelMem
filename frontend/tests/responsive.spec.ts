import { expect, test } from '@playwright/test'

test('dashboard has no horizontal page overflow at 390px', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/')

  const widths = await page.evaluate(() => ({
    viewport: window.innerWidth,
    document: document.documentElement.scrollWidth,
    body: document.body.scrollWidth,
  }))

  expect(widths.viewport).toBe(390)
  expect(Math.max(widths.document, widths.body)).toBeLessThanOrEqual(widths.viewport)
})
