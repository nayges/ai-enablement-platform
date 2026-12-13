import { expect, test, type Page } from '@playwright/test'

async function signIn(page: Page, persona: string) {
  await page.goto('/')
  await page.getByTestId(`persona-${persona}`).click()
  await expect(page.getByTestId('whoami')).toBeVisible()
}

test('demo login lists three fictional orgs and lands on the overview', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByTestId('demo-login')).toContainText('Maple Crest Health Network')
  await expect(page.getByTestId('demo-login')).toContainText('Corvid Freight Logistics')
  await expect(page.getByTestId('demo-login')).toContainText('Lumora Financial Cooperative')
  await page.getByTestId('persona-lumora-lead').click()
  await expect(page.getByTestId('org-name')).toHaveText('Lumora Financial Cooperative')
  await expect(page.getByTestId('kpi-readiness')).toContainText('/100')
  await expect(page.getByTestId('top-priorities').locator('li')).toHaveCount(5)
  await page.getByTestId('sign-out').click()
  await expect(page.getByTestId('demo-login')).toBeVisible()
})

test('readiness live preview and save (lead)', async ({ page }) => {
  await signIn(page, 'maple-lead')
  await page.getByTestId('nav-readiness').click()
  await expect(page.getByTestId('readiness-radar')).toBeVisible()
  const keys = ['data', 'skills', 'governance', 'infrastructure', 'culture'].flatMap((d) => [1, 2, 3, 4].map((i) => `${d}_${i}`))
  for (const k of keys) await page.getByTestId(`q-${k}`).selectOption('4')
  await expect(page.getByTestId('readiness-overall')).toContainText('100/100')
  await page.getByTestId('save-readiness').click()
  await expect(page.getByTestId('readiness-saved')).toContainText('Transforming')
})

test('guardrails gate a use case from pilot; meeting them unblocks it', async ({ page }) => {
  await signIn(page, 'corvid-lead')
  await page.getByTestId('nav-use-cases').click()
  await page.getByTestId('new-use-case').click()
  await page.getByLabel('Title').fill('Shipment delay explainer')
  await page.getByLabel('Description').fill('Explain shipment delays to customers in plain language.')
  await page.getByLabel('Risk level').selectOption('medium')
  await page.getByTestId('submit-use-case').click()
  await expect(page.getByTestId('uc-status')).toHaveText('intake')
  await page.getByTestId('move-evaluating').click()
  await expect(page.getByTestId('uc-status')).toHaveText('evaluating')
  await page.getByTestId('move-pilot').click()
  await expect(page.getByTestId('blockers').locator('li')).toHaveCount(4)
  for (const k of ['au_approved_tool', 'au_no_confidential', 'dp_data_inventory', 'qe_baseline']) {
    await page.getByTestId(`check-${k}`).selectOption('met')
    await expect(page.getByTestId(`check-${k}`)).toHaveValue('met')
  }
  await page.getByTestId('move-pilot').click()
  await expect(page.getByTestId('uc-status')).toHaveText('pilot')
})

test('viewer is read-only', async ({ page }) => {
  await signIn(page, 'lumora-viewer')
  await page.getByTestId('nav-use-cases').click()
  await expect(page.getByTestId('backlog')).toBeVisible()
  await expect(page.getByTestId('new-use-case')).toHaveCount(0)
  await page.getByTestId('backlog').locator('tbody tr').first().click()
  await expect(page.getByTestId('guardrails')).toBeVisible()
  await expect(page.locator('[data-testid^="move-"]')).toHaveCount(0)
  await page.getByTestId('nav-readiness').click()
  await expect(page.getByTestId('save-readiness')).toHaveCount(0)
})

test('training heatmap and module completion', async ({ page }) => {
  await signIn(page, 'lumora-lead')
  await page.getByTestId('nav-training').click()
  await expect(page.getByTestId('heatmap').locator('tbody tr')).toHaveCount(6)
  const btn = page.locator('[data-testid^="complete-"]').first()
  const before = await page.locator('[data-testid^="complete-"]').count()
  await btn.click()
  await expect(page.getByTestId('enrollments')).toBeVisible()
  await expect.poll(async () => (await page.locator('[data-testid^="complete-"]').count()) <= before).toBe(true)
})

test('prompt library: version, rate and render', async ({ page }) => {
  await signIn(page, 'maple-contributor')
  await page.getByTestId('nav-prompts').click()
  await page.getByLabel('Template title').fill('Shift handover note')
  await page.getByLabel('Template category').fill('operations')
  await page.getByLabel('Template body').fill('Write a handover note for {{unit}} covering {{topics}}.')
  await page.getByTestId('create-prompt').click()
  await expect(page.getByTestId('prompt-body')).toContainText('{{unit}}')
  await page.getByLabel('New version body').fill('Write a short handover note for {{unit}}.')
  await page.getByLabel('Changelog').fill('Shorter, one variable')
  await page.getByTestId('add-version').click()
  await expect(page.getByTestId('versions').locator('li')).toHaveCount(2)
  await page.getByTestId('star-4').click()
  await expect(page.getByTestId('rating-avg')).toHaveText('4')
  await page.getByTestId('var-unit').fill('Ward 3B')
  await page.getByTestId('render').click()
  await expect(page.getByTestId('rendered')).toHaveText('Write a short handover note for Ward 3B.')
})

test('adoption analytics and the mock assistant', async ({ page }) => {
  await signIn(page, 'corvid-viewer')
  await page.getByTestId('nav-adoption').click()
  await expect(page.getByTestId('chart-active').locator('.recharts-line')).toHaveCount(2)
  await expect(page.getByTestId('chart-teams')).toBeVisible()
  await page.getByTestId('nav-assistant').click()
  await page.getByTestId('chat-input').fill('How is our readiness?')
  await page.getByTestId('chat-send').click()
  await expect(page.getByTestId('assistant-answer')).toContainText('Corvid Freight Logistics scores')
  await expect(page.getByTestId('assistant-answer')).toContainText('via mock')
})

test('dark mode toggle persists', async ({ page }) => {
  await signIn(page, 'maple-admin')
  await page.getByTestId('theme-toggle').click()
  await expect(page.locator('html')).toHaveClass(/dark/)
  await page.reload()
  await expect(page.locator('html')).toHaveClass(/dark/)
})
