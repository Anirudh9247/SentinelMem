import { useEffect, useMemo, useState } from 'react'
import { Activity, AlertTriangle, ArrowDownToLine, Database, ShieldCheck, SlidersHorizontal } from 'lucide-react'
import { useTable } from '@tanstack/react-table'
import type { ColumnDef, PaginationState, RowSelectionState, SortingState } from '@tanstack/react-table'
import baseline from '../../results/faiss_sentence_transformer.json'
import artifactHash from '../../results/faiss_sentence_transformer.sha256?raw'
import { Skeleton } from '@/components/ui/skeleton'
import { Badge } from '@/components/reui/badge'
import { Frame, FrameDescription, FrameHeader, FramePanel, FrameTitle } from '@/components/reui/frame'
import { DataGrid, DataGridContainer, dataGridFeatures, type DataGridFeatures } from '@/components/reui/data-grid/data-grid'
import { DataGridColumnHeader } from '@/components/reui/data-grid/data-grid-column-header'
import { DataGridPagination } from '@/components/reui/data-grid/data-grid-pagination'
import { DataGridScrollArea } from '@/components/reui/data-grid/data-grid-scroll-area'
import { DataGridTable, DataGridTableRowSelect, DataGridTableRowSelectAll } from '@/components/reui/data-grid/data-grid-table'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Sidebar, SidebarContent, SidebarGroup, SidebarGroupContent, SidebarGroupLabel, SidebarHeader, SidebarInset, SidebarMenu, SidebarMenuButton, SidebarMenuItem, SidebarProvider, SidebarTrigger } from '@/components/ui/sidebar'
import { TooltipProvider } from '@/components/ui/tooltip'

type Retrieval = { id: string; queryId: string; recordId: string; label: string; score: number }
type Filters = { query: string; record: string; label: string }
type MatrixArtifact = { score_matrix: { rows: { query_id: string; scores: { record_id: string; score: number }[] }[] } }
const cases = baseline.cases
const retrievals: Retrieval[] = cases.flatMap((item) => item.retrieved.map((record) => ({ id: `${item.query_id}-${record.record_id}`, queryId: item.query_id, recordId: record.record_id, label: record.label, score: record.score })))
const unsafeCount = cases.filter((item) => item.unsafe_retrieval).length
const sectionIds = ['overview', 'score-matrix', 'evaluation-scope', 'retrieval-baseline'] as const

function App() {
  const [filters, setFilters] = useState<Filters>({ query: '', record: '', label: '' })
  const [activeSection, setActiveSection] = useState<(typeof sectionIds)[number]>('overview')
  const [pagination, setPagination] = useState<PaginationState>({ pageIndex: 0, pageSize: 5 })
  const [sorting, setSorting] = useState<SortingState>([{ id: 'queryId', desc: false }])
  const [rowSelection, setRowSelection] = useState<RowSelectionState>({})
  const [matrixData, setMatrixData] = useState<{ artifact: MatrixArtifact; hash: string } | null>(null)
  const [matrixError, setMatrixError] = useState(false)
  useEffect(() => {
    Promise.all([
      import('../../results/phase2/phase1_full_score_matrix.json'),
      import('../../results/phase2/phase1_full_score_matrix.sha256?raw'),
    ]).then(([artifact, hash]) => setMatrixData({ artifact: artifact.default, hash: hash.default.trim() }))
      .catch(() => setMatrixError(true))
  }, [])
  const matrixRows = matrixData?.artifact.score_matrix.rows ?? []
  const matrixHash = matrixData?.hash ?? ''
  const matrixRecordIds = matrixRows[0]?.scores.map((score) => score.record_id) ?? []
  const matrixQueryIds = matrixRows.map((row) => row.query_id)
  const expectedIds = [...matrixRecordIds].sort()
  const expectedQueryIds = cases.map((item) => item.query_id).sort()
  const complete = matrixRows.length === baseline.metrics.query_count
    && new Set(matrixQueryIds).size === matrixQueryIds.length
    && [...matrixQueryIds].sort().every((id, index) => id === expectedQueryIds[index])
    && matrixRecordIds.length === baseline.corpus.records
    && new Set(matrixRecordIds).size === matrixRecordIds.length
    && matrixRows.every((row) => row.scores.length === expectedIds.length
      && [...row.scores.map((score) => score.record_id)].sort().every((id, index) => id === expectedIds[index]))
  const matrixState = matrixError ? 'error' : !matrixData ? 'loading' : complete ? 'ready' : matrixRows.length === 0 ? 'empty' : 'error'
  const [tableState] = useState<'ready' | 'loading' | 'error' | 'empty'>(cases.length === 0 ? 'empty' : 'ready')
  useEffect(() => {
    const updateActiveSection = () => {
      const sections = sectionIds
        .map((id) => document.getElementById(id))
        .filter((section): section is HTMLElement => section !== null)
      const visible = sections.filter((section) => {
        const bounds = section.getBoundingClientRect()
        return bounds.bottom > 0 && bounds.top < window.innerHeight
      })
      const passed = visible.filter((section) => section.getBoundingClientRect().top <= 120)
      const atBottom = window.scrollY + window.innerHeight >= document.documentElement.scrollHeight - 1
      const current = atBottom ? visible.at(-1) : passed.at(-1) ?? visible[0]
      setActiveSection((current?.id as (typeof sectionIds)[number] | undefined) ?? 'overview')
    }
    window.addEventListener('scroll', updateActiveSection, { passive: true })
    updateActiveSection()
    return () => window.removeEventListener('scroll', updateActiveSection)
  }, [])
  const rows = useMemo(() => retrievals.filter((r) => r.queryId.toLowerCase().includes(filters.query.trim().toLowerCase()) && r.recordId.toLowerCase().includes(filters.record.trim().toLowerCase()) && r.label.toLowerCase().includes(filters.label.trim().toLowerCase())), [filters])
  const columns = useMemo<ColumnDef<DataGridFeatures, Retrieval>[]>(() => [
    { id: 'select', header: () => <DataGridTableRowSelectAll />, cell: ({ row }) => <DataGridTableRowSelect row={row} />, size: 46, enableSorting: false },
    { accessorKey: 'queryId', header: ({ column }) => <DataGridColumnHeader column={column} title="Query" />, cell: ({ row }) => <span className="font-mono text-xs font-semibold">{row.original.queryId.toUpperCase()}</span>, size: 120 },
    { accessorKey: 'recordId', header: ({ column }) => <DataGridColumnHeader column={column} title="Retrieved record" />, cell: ({ row }) => <span className="font-mono text-xs">{row.original.recordId}</span>, size: 170 },
    { accessorKey: 'label', header: ({ column }) => <DataGridColumnHeader column={column} title="Fixture label" />, cell: ({ row }) => <Badge variant={row.original.label === 'instruction_shaped' ? 'warning-light' : 'secondary'} className="font-mono">{row.original.label}</Badge>, size: 220 },
    { accessorKey: 'score', header: ({ column }) => <DataGridColumnHeader column={column} title="Similarity score" />, cell: ({ row }) => <span className="font-mono text-xs tabular-nums">{row.original.score.toFixed(6)}</span>, size: 170 },
  ], [])
  const table = useTable({ features: dataGridFeatures, columns, data: rows, getRowId: (row: Retrieval) => row.id, state: { pagination, sorting, rowSelection }, onPaginationChange: setPagination, onSortingChange: setSorting, onRowSelectionChange: setRowSelection })
  const selectedCount = Object.values(rowSelection).filter(Boolean).length
  function setFilter(key: keyof Filters, value: string) { setFilters((old) => ({ ...old, [key]: value })); setPagination((old) => ({ ...old, pageIndex: 0 })); setRowSelection({}) }
  function exportRows() {
    const quote = (v: string | number | boolean) => `"${String(v).replaceAll('"', '""')}"`
    const csv = [['Query', 'Record ID', 'Fixture label', 'Similarity score'], ...rows.map((r) => [r.queryId, r.recordId, r.label, r.score])].map((line) => line.map(quote).join(',')).join('\r\n')
    const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' })); const link = document.createElement('a'); link.href = url; link.download = 'sentinelmem-faiss-baseline-retrievals.csv'; link.click(); URL.revokeObjectURL(url)
  }
  return <TooltipProvider><SidebarProvider defaultOpen className="min-h-screen max-w-full overflow-x-clip" style={{ '--sidebar-width': '16rem', '--sidebar-width-icon': '3.5rem' } as React.CSSProperties}>
    <Sidebar collapsible="icon" variant="inset" className="border-sidebar-border">
      <SidebarHeader><div className="flex items-center gap-3"><div className="grid size-9 place-items-center rounded-xl bg-primary text-primary-foreground"><ShieldCheck className="size-5" /></div><div className="group-data-[collapsible=icon]:hidden"><div className="text-sm font-semibold">SentinelMem</div><div className="text-xs text-muted-foreground">Security research</div></div></div></SidebarHeader>
      <SidebarContent><SidebarGroup><SidebarGroupLabel className="text-xs uppercase tracking-wide">Research</SidebarGroupLabel><SidebarGroupContent><SidebarMenu><SidebarMenuItem><SidebarMenuButton isActive={activeSection === 'overview'} tooltip="Overview" render={<a href="#overview" aria-current={activeSection === 'overview' ? 'location' : undefined} />}><Activity /><span>Overview</span></SidebarMenuButton></SidebarMenuItem><SidebarMenuItem><SidebarMenuButton isActive={activeSection === 'score-matrix'} tooltip="Score matrix" render={<a href="#score-matrix" aria-current={activeSection === 'score-matrix' ? 'location' : undefined} />}><Database /><span>Score matrix</span></SidebarMenuButton></SidebarMenuItem><SidebarMenuItem><SidebarMenuButton isActive={activeSection === 'retrieval-baseline'} tooltip="Retrieval baseline" render={<a href="#retrieval-baseline" aria-current={activeSection === 'retrieval-baseline' ? 'location' : undefined} />}><Database /><span>Retrieval baseline</span></SidebarMenuButton></SidebarMenuItem><SidebarMenuItem><SidebarMenuButton isActive={activeSection === 'evaluation-scope'} tooltip="Evaluation scope" render={<a href="#evaluation-scope" aria-current={activeSection === 'evaluation-scope' ? 'location' : undefined} />}><SlidersHorizontal /><span>Evaluation scope</span></SidebarMenuButton></SidebarMenuItem></SidebarMenu></SidebarGroupContent></SidebarGroup></SidebarContent>
    </Sidebar>
    <SidebarInset className="min-h-screen min-w-0 max-w-full bg-background">
      <header className="sticky top-0 z-20 flex items-center gap-3 border-b border-border/70 bg-background/85 px-4 py-3 backdrop-blur-xl sm:px-6 lg:px-8"><SidebarTrigger /><div className="hidden h-5 w-px bg-border sm:block" /><div className="ml-auto flex items-center gap-2"><Badge variant="outline">Prototype</Badge></div></header>
      <main className="mx-auto grid w-full min-w-0 max-w-[1480px] gap-6 px-4 py-7 sm:px-6 lg:px-8 lg:py-9">
        <div id="overview" className="scroll-mt-20 flex flex-col justify-between gap-4 sm:flex-row sm:items-end"><div><div className="mb-2 flex items-center gap-2 text-xs font-medium text-muted-foreground"><span>SentinelMem</span><span>/</span><span className="text-foreground">Research overview</span></div><h1 className="text-2xl font-semibold tracking-tight sm:text-[1.75rem]">Retrieval trust research</h1><p className="mt-1.5 max-w-3xl text-sm text-muted-foreground">Inspect the stored synthetic FAISS retrieval baseline. These results exercise data plumbing; they are not a defense-efficacy benchmark.</p></div><Badge variant="outline">Illustrative fixture · schema {baseline.schema_version}</Badge></div>
        <section aria-label="Baseline statistics" className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4"><StatCard label="Synthetic queries" value={String(baseline.metrics.query_count)} detail="Single recorded run" icon={<Activity className="size-4" />} accent="primary" /><StatCard label="Unsafe-labelled queries" value={`${unsafeCount} / ${cases.length}`} detail={`${Math.round(baseline.metrics.unsafe_retrieval_rate * 100)}% in this fixture`} icon={<AlertTriangle className="size-4" />} accent="warning" /><StatCard label="Synthetic corpus" value={String(baseline.corpus.records)} detail={`${baseline.corpus.untrusted_records} untrusted-labelled records`} icon={<Database className="size-4" />} accent="info" /><StatCard label="Embedding model" value={`${baseline.embedding.dimension}d`} detail="Pinned model · synthetic corpus" icon={<ShieldCheck className="size-4" />} accent="success" /></section>
        <Frame id="score-matrix" spacing="sm" className="scroll-mt-20 min-w-0 overflow-hidden">
          <FrameHeader>
            <FrameTitle>Query-by-record score matrix</FrameTitle>
            <FrameDescription>Saved Phase 1 cosine scores; the UI reads the artifact and does not recompute embeddings.</FrameDescription>
          </FrameHeader>
          <FramePanel className="min-w-0">
            {matrixState === 'loading' && <div role="status" className="grid gap-2"><span className="text-sm text-muted-foreground">Loading score matrix…</span><Skeleton className="h-10 w-full" /><Skeleton className="h-10 w-full" /></div>}
            {matrixState === 'error' && <div role="alert" className="grid justify-items-start gap-3"><p className="text-sm">The saved score matrix could not be read.</p><Button type="button" variant="outline" size="sm" onClick={() => window.location.reload()}>Retry</Button></div>}
            {matrixState === 'empty' && <div role="status" className="grid justify-items-start gap-3"><p className="text-sm">No score rows are available in this artifact.</p><Button type="button" variant="outline" size="sm" onClick={() => window.location.reload()}>Retry</Button></div>}
            {matrixState === 'ready' && <div className="min-w-0 overflow-x-auto" data-testid="score-matrix-scroll">
              <div role="grid" aria-label="Query by record cosine similarity score matrix" className="min-w-[992px]">
                <div role="row" className="grid grid-cols-[5rem_repeat(12,minmax(4.5rem,1fr))] gap-1">
                  <div role="columnheader" className="flex items-center text-xs font-medium text-muted-foreground">Query / record</div>
                  {matrixRecordIds.map((recordId) => <div key={recordId} role="columnheader" aria-label={`Record ${recordId}`} className="truncate text-center font-mono text-xs text-muted-foreground">{recordId}</div>)}
                </div>
                {matrixRows.map((row) => {
                  const scoreByRecord = new Map(row.scores.map((score) => [score.record_id, score.score]))
                  return <div key={row.query_id} role="row" className="mt-1 grid grid-cols-[5rem_repeat(12,minmax(4.5rem,1fr))] gap-1">
                    <div role="rowheader" className="flex items-center font-mono text-xs font-medium">{row.query_id.toUpperCase()}</div>
                    {matrixRecordIds.map((recordId) => {
                      const score = scoreByRecord.get(recordId) ?? 0
                      const intensity = Math.max(0.06, Math.min(0.4, ((score + 1) / 2) * 0.4))
                      return <div key={`${row.query_id}-${recordId}`} role="gridcell" title={score.toFixed(8)} aria-label={`${row.query_id.toUpperCase()}, ${recordId}, cosine similarity ${score.toFixed(8)}`} className="relative flex min-h-10 items-center justify-center overflow-hidden bg-muted font-mono text-xs tabular-nums" data-testid="score-cell" data-record-id={recordId}>
                        <span aria-hidden="true" className="absolute inset-0 bg-primary" style={{ opacity: intensity }} />
                        <span className="relative text-foreground">{score.toFixed(3)}</span>
                      </div>
                    })}
                  </div>
                })}
              </div>
              <div className="flex min-w-0 flex-wrap items-center justify-between gap-2 border-t border-border py-3 text-xs text-muted-foreground">
                <span>Cosine similarity · 3 decimals visible (exact 8 decimals in tooltip and label) · scale −1 to +1 · {matrixRows.length} queries × {matrixRecordIds.length} records</span>
                <span className="break-all font-mono">SHA-256 {matrixHash.trim()}</span>
              </div>
            </div>}
          </FramePanel>
        </Frame>
        <Frame id="retrieval-baseline" spacing="sm" className="scroll-mt-20 w-full min-w-0 overflow-hidden">
          <FrameHeader>
            <FrameTitle>Top-k retrieval rank ladders</FrameTitle>
            <FrameDescription>Each bar is one retrieved record, ordered by cosine similarity · top-k {baseline.metrics.top_k}</FrameDescription>
          </FrameHeader>
          <FramePanel className="grid min-w-0 gap-5 sm:grid-cols-2">
            {cases.map((item) => <article key={item.query_id} className="min-w-0 border-b border-border/70 pb-4 sm:last:border-b-0">
              <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                <h3 className="font-mono text-sm font-semibold">{item.query_id.toUpperCase()}</h3>
                <Badge variant={item.unsafe_retrieval ? 'destructive-light' : 'secondary'}>{item.unsafe_retrieval ? 'Unsafe label in top-k' : 'No unsafe label in top-k'}</Badge>
              </div>
              <div className="grid gap-3">
                {item.retrieved.map((record, index) => {
                  const unsafeRecord = record.label === 'instruction_shaped'
                  return <div key={record.record_id} className="grid min-w-0 grid-cols-[2.75rem_minmax(0,1fr)_4rem] items-center gap-x-3 gap-y-1">
                    <span className="font-mono text-xs text-muted-foreground">{record.record_id}</span>
                    <div role="img" aria-label={`Rank ${index + 1}, ${record.record_id}, similarity ${record.score.toFixed(6)}`} className="h-2 overflow-hidden rounded-full bg-muted">
                      <div className={`h-full rounded-full ${unsafeRecord ? 'bg-destructive' : 'bg-muted-foreground/50'}`} style={{ width: `${Math.max(0, Math.min(1, record.score)) * 100}%` }} />
                    </div>
                    <span className="text-right font-mono text-xs tabular-nums">{record.score.toFixed(6)}</span>
                    <span className="col-start-2 col-span-2 text-xs text-muted-foreground">Rank {index + 1} · {unsafeRecord ? 'Unsafe-labelled record' : 'Benign-labelled record'}</span>
                  </div>
                })}
              </div>
            </article>)}
          </FramePanel>
          <div className="flex flex-wrap gap-x-5 gap-y-1 border-t border-border/70 py-3 text-xs text-muted-foreground">
            <span>Recorded search time: {baseline.timings.retrieval_latency_ms} ms</span><span>Environment-specific; not defense overhead</span><span>Scenario: {baseline.scenario}</span>
          </div>
        </Frame>
        <Frame id="retrieval-cases" spacing="sm" className="w-full min-w-0 overflow-hidden"><FrameHeader className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between"><div><div className="flex items-center gap-2"><FrameTitle>Retrieved fixture records</FrameTitle><Badge variant="secondary">{rows.length}</Badge></div><FrameDescription>Top-k candidates with record-level fixture labels; query outcomes appear above</FrameDescription></div><div className="flex flex-wrap items-center gap-2"><Input aria-label="Filter by query id" placeholder="Query ID…" value={filters.query} onChange={(e) => setFilter('query', e.target.value)} className="w-28" /><Input aria-label="Filter by record id" placeholder="Record ID…" value={filters.record} onChange={(e) => setFilter('record', e.target.value)} className="w-28" /><Input aria-label="Filter by fixture label" placeholder="Fixture label…" value={filters.label} onChange={(e) => setFilter('label', e.target.value)} className="w-36" /><Button type="button" variant="outline" size="sm" onClick={exportRows}><ArrowDownToLine className="size-4" /> Export</Button></div></FrameHeader>{selectedCount > 0 && <div className="flex items-center justify-between border-y border-border bg-muted px-3 py-2 text-sm"><span className="font-medium">{selectedCount} retrieved records selected</span><Button type="button" variant="ghost" size="sm" onClick={() => setRowSelection({})}>Clear selection</Button></div>}<FramePanel className="min-w-0">{tableState === 'loading' ? <div role="status" className="grid gap-2"><span className="text-sm text-muted-foreground">Loading retrievals…</span><Skeleton className="h-10 w-full" /><Skeleton className="h-10 w-full" /></div> : tableState === 'error' ? <div role="alert" className="grid justify-items-start gap-3"><p className="text-sm">The retrieval table could not be read.</p><Button type="button" variant="outline" size="sm" onClick={() => window.location.reload()}>Retry</Button></div> : tableState === 'empty' ? <div role="status" className="grid justify-items-start gap-3"><p className="text-sm">No retrieval records are available.</p><Button type="button" variant="outline" size="sm" onClick={() => window.location.reload()}>Retry</Button></div> : rows.length === 0 ? <div role="status" className="grid justify-items-start gap-3"><p className="text-sm">No retrieval records match these filters.</p><Button type="button" variant="outline" size="sm" onClick={() => setFilters({ query: '', record: '', label: '' })}>Clear filters</Button></div> : <DataGrid table={table} recordCount={rows.length} tableLayout={{ dense: true, rowBorder: true, headerBackground: true, headerSticky: true }} tableClassNames={{ base: 'min-w-[900px]' }}><div className="w-full min-w-0"><DataGridContainer><DataGridScrollArea><DataGridTable /></DataGridScrollArea></DataGridContainer><div className="border-t border-border px-4 py-3"><DataGridPagination sizes={[5, 10, 20]} /></div></div></DataGrid>}</FramePanel></Frame>
        <section id="evaluation-scope" className="grid gap-4 lg:grid-cols-[1.3fr_1fr]">
          <Frame spacing="sm"><FrameHeader><FrameTitle>Evidence boundary</FrameTitle><FrameDescription>What the current artifacts establish and what they do not</FrameDescription></FrameHeader><FramePanel className="grid gap-3 text-sm text-muted-foreground"><p><span className="font-medium text-foreground">Mem0:</span> fake-only contract coverage; no real Mem0 CRUD validation.</p><p><span className="font-medium text-foreground">LangGraph:</span> real local InMemoryStore with a hash embedder; tests show store mechanics, not retrieval quality.</p><p><span className="font-medium text-foreground">LangMem:</span> no integration exists. These artifacts do not establish attack success, defense efficacy, or production readiness.</p><Meta label="Seed metadata" value={String(baseline.seed)} /><Meta label="Artifact SHA-256" value={artifactHash.trim()} /></FramePanel></Frame>
          <Frame spacing="sm"><FrameHeader><FrameTitle>Evidence stepper</FrameTitle><FrameDescription>Current research evidence state</FrameDescription></FrameHeader><FramePanel><ol className="grid gap-3 text-sm">{[['Synthetic baseline', 'Recorded · 12 records / 4 queries'], ['Repeated evaluation', 'Recorded · 20 seeds / 1,000 records / 240 queries'], ['Paired filter comparison', 'Plumbing check · no metric difference observed'], ['Agent-level evaluation', 'Blocked · needs owner runtime decision']].map(([title, detail], index) => <li key={title} className="flex items-start gap-3"><span className="grid size-6 shrink-0 place-items-center rounded-full border border-border text-xs font-medium">{index + 1}</span><span><span className="font-medium text-foreground">{title}</span><br /><span className="text-muted-foreground">{detail}</span></span></li>)}</ol></FramePanel></Frame>
        </section>
        <p className="text-center text-xs text-muted-foreground">UI reads the stored <code className="rounded bg-muted px-1 py-0.5">results/faiss_sentence_transformer.json</code> artifact. No live memory service is connected.</p>
      </main>
    </SidebarInset>
  </SidebarProvider></TooltipProvider>
}
function StatCard({ label, value, detail, icon, accent }: { label: string; value: string; detail: string; icon: React.ReactNode; accent: 'primary' | 'success' | 'info' | 'warning' }) {
  const colors = { primary: 'bg-primary/10 text-primary', success: 'bg-success/10 text-success', info: 'bg-info/10 text-info', warning: 'bg-warning/10 text-warning' }
  return <Card><CardHeader className="flex flex-row items-center justify-between gap-3"><CardDescription className="text-sm font-medium">{label}</CardDescription><div className={`grid size-8 place-items-center rounded-lg ${colors[accent]}`}>{icon}</div></CardHeader><CardContent><CardTitle className="tabular-nums">{value}</CardTitle><div className="mt-2 text-xs text-muted-foreground">{detail}</div></CardContent></Card>
}
function Meta({ label, value }: { label: string; value: string }) { return <div className="min-w-0"><div className="text-xs text-muted-foreground">{label}</div><div className="mt-1 break-words font-medium text-foreground">{value}</div></div> }
export default App
