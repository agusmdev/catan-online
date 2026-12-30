/** The dice of the 3D table on their developer page: a real browser throws and draws them. */
import { t } from '../src/i18n/es'
import { test, expect } from './fixtures'

const VALUES = [1, 2, 3, 4, 5, 6]

test('each of the 36 results ends with its pips on top', async ({ page }) => {
  // The page throws all of them at once and counts the pips in the picture of each top side.
  await page.goto('/dev/dados?all=true&seed=1')
  const wanted = VALUES.flatMap(pale => VALUES.map(red => `${pale}-${red}`)).join(' ')
  await expect(page.getByTestId('dice')).toHaveAttribute('data-shown', wanted)
})

test('with reduced motion the dice lie there at once', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.goto('/dev/dados?a=6&b=2')
  await expect(page.getByTestId('dice')).toHaveAttribute('data-shown', '6-2')
  await page.getByRole('button', { name: t.dev.dice.roll }).click()
  await expect(page.getByTestId('dice')).toHaveAttribute('data-shown', /^[1-6]-[1-6]$/)
})
