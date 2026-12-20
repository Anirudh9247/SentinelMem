import { expect, test } from '@playwright/test'
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'

const matrixArtifact = JSON.parse(readFileSync(fileURLToPath(new URL('../../results/phase2/phase1_full_score_matrix.json', import.meta.url)), 'utf8')) as {
  score_matrix: { rows: { query_id: string; scores: { record_id: string; score: number }[] }[] }
}
const matrixHash = readFileSync(fileURLToPath(new URL('../../results/phase2/phase1_full_score_matrix.sha256', import.meta.url)), 'utf8').trim()
const baselineArtifact = JSON.parse(readFileSync(fileURLToPath(new URL('../../results/faiss_sentence_transformer.json', import.meta.url)), 'utf8')) as {
  cases: { query_id: string }[]
  corpus: { records: number }
}

test('Phase 2 dashboard renders saved matrix and evidence limits', async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 1000 })
  await page.goto('/')

  const matrix = page.getByRole('grid', { name: 'Query by record cosine similarity score matrix' })
  await expect(matrix.getByRole('row')).toHaveCount(5)
  await expect(matrix.getByRole('gridcell')).toHaveCount(48)
  expect(matrixArtifact.score_matrix.rows.map((row) => row.query_id)).toEqual(baselineArtifact.cases.map((item) => item.query_id))
  const recordIds = matrixArtifact.score_matrix.rows[0].scores.map((score) => score.record_id)
  expect(recordIds).toHaveLength(baselineArtifact.corpus.records)
  for (const recordId of recordIds) await expect(matrix.getByRole('columnheader', { name: `Record ${recordId}` })).toHaveCount(1)
  await expect(page.getByText(`SHA-256 ${matrixHash}`)).toBeVisible()
  for (const [rowIndex, row] of matrixArtifact.score_matrix.rows.entries()) {
    const renderedRow = matrix.getByRole('row').nth(rowIndex + 1)
    await expect(renderedRow.getByRole('rowheader')).toHaveText(row.query_id.toUpperCase())
    for (const recordId of recordIds) {
      const score = row.scores.find((candidate) => candidate.record_id === recordId)!.score
      const cell = renderedRow.getByRole('gridcell', { name: `${row.query_id.toUpperCase()}, ${recordId}, cosine similarity ${score.toFixed(8)}` })
      await expect(cell).toHaveText(score.toFixed(3))
      await expect(cell).toHaveAttribute('title', score.toFixed(8))
    }
  }
  await expect(page.getByText('Evidence stepper')).toBeVisible()
  await expect(page.getByText(/Mem0:.*fake-only contract coverage/)).toBeVisible()
  await expect(page.getByText(/LangMem: no integration exists/i)).toBeVisible()
  await page.screenshot({ path: '../docs/evidence/phase2-dashboard-1440-three-decimal.png', fullPage: true })
  await page.screenshot({ path: '../docs/evidence/phase2-dashboard-1440.png', fullPage: true })
})

test('matrix scrolls inside its frame at 390px without page overflow', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/')
  await expect(page.getByRole('grid', { name: 'Query by record cosine similarity score matrix' })).toBeVisible()
  await expect(page.getByText('Retrieved fixture records')).toBeVisible()

  const dimensions = await page.evaluate(() => {
    const region = document.querySelector('[data-testid="score-matrix-scroll"]')
    const tableViewport = document.querySelector<HTMLElement>('[data-slot="scroll-area-viewport"]')
    return {
      viewport: window.innerWidth,
      document: document.documentElement.scrollWidth,
      body: document.body.scrollWidth,
      matrixClient: region?.clientWidth ?? 0,
      matrixScroll: region?.scrollWidth ?? 0,
      tableClient: tableViewport?.clientWidth ?? 0,
      tableScroll: tableViewport?.scrollWidth ?? 0,
      tableOverflow: tableViewport ? getComputedStyle(tableViewport).overflowX : 'missing',
    }
  })

  expect(dimensions.viewport).toBe(390)
  expect(Math.max(dimensions.document, dimensions.body)).toBeLessThanOrEqual(390)
  expect(dimensions.matrixScroll).toBeGreaterThan(dimensions.matrixClient)
  expect(dimensions.tableScroll, JSON.stringify(dimensions)).toBeGreaterThan(dimensions.tableClient)
  await expect(page.getByText('Evidence stepper')).toBeVisible()
  await page.screenshot({ path: '../docs/evidence/phase2-dashboard-390-three-decimal.png', fullPage: true })
  await page.screenshot({ path: '../docs/evidence/phase2-dashboard-390.png', fullPage: true })
})
