import { expect, test } from '@playwright/test'

test('renders warehouse metrics, filters them and downloads CSV', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Visão executiva' })).toBeVisible()
  await expect(page.getByRole('img', { name: 'Receita mensal de produtos' })).toBeVisible()
  const revenue = page.locator('.metric').first().locator('strong')
  const initial = await revenue.textContent()
  await page.getByRole('combobox', { name: 'UF do cliente' }).selectOption('SP')
  await page.getByRole('button', { name: 'Aplicar' }).click()
  await expect(revenue).not.toHaveText(initial!)
  await page.getByRole('link', { name: 'Exportar dados' }).click()
  const download = page.waitForEvent('download')
  await page.getByRole('link', { name: 'Série diária' }).click()
  expect((await download).suggestedFilename()).toBe('series.csv')
})

test('paginates products and recalculates financial scenarios', async ({ page }) => {
  await page.goto('/#products')
  await expect(page.getByText('Página 1')).toBeVisible()
  await page.getByRole('button', { name: 'Próxima página' }).click()
  await expect(page.getByText('Página 2')).toBeVisible()
  await page.getByRole('link', { name: 'Simulação financeira' }).click()
  await page.getByLabel('Preço unitário (R$)').fill('100')
  await page.getByLabel('Volume (un.)').fill('10')
  await page.getByLabel('Desconto (%)').fill('10')
  await page.getByRole('button', { name: 'Calcular cenário' }).click()
  await expect(page.getByText(/R\$\s900,00/)).toBeVisible()
})

test('opens mobile navigation without page overflow', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/')
  await page.getByRole('button', { name: 'Abrir navegação' }).click()
  await page.getByRole('link', { name: 'Logística' }).click()
  await expect(page.getByRole('heading', { name: 'Logística' })).toBeVisible()
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390)
})

test('labels the selected retail source and the separate synthetic simulation', async ({ page }) => {
  const expected = process.env.MAVIH_TEST_SOURCE === 'olist' ? 'Histórico Olist' : 'Demonstração sintética'
  await page.goto('/')
  await expect(page.locator('.topbar .source')).toHaveText(expected)
  await page.getByRole('link', { name: 'Previsão de demanda' }).click()
  await expect(page.getByRole('heading', { name: 'Teste final reservado' })).toBeVisible()
  await page.getByRole('link', { name: 'Estoque simulado' }).click()
  await expect(page.locator('.topbar .source')).toHaveText('Operação sintética Mavih')
  await expect(page.getByText('Business Simulation — Mavih', { exact: false })).toBeVisible()
  await expect(page.locator('footer')).toHaveText(/Operação sintética Mavih/)
})
