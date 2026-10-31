import { useEffect, useMemo, useState } from 'react'
import { Activity, AlertTriangle, ArrowDownToLine, Database, ShieldCheck, SlidersHorizontal } from 'lucide-react'
import { useTable } from '@tanstack/react-table'
import type { ColumnDef, PaginationState, RowSelectionState, SortingState } from '@tanstack/react-table'
import baseline from '../../results/faiss_sentence_transformer.json'
import artifactHash from '../../results/faiss_sentence_transformer.sha256?raw'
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
import { Sidebar, SidebarContent, SidebarFooter, SidebarGroup, SidebarGroupContent, SidebarGroupLabel, SidebarHeader, SidebarInset, SidebarMenu, SidebarMenuButton, SidebarMenuItem, SidebarProvider, SidebarTrigger } from '@/components/ui/sidebar'
import { TooltipProvider } from '@/components/ui/tooltip'

type Retrieval = { id: string; queryId: string; recordId: string; label: string; score: number }
type Filters = { query: string; record: string; label: string }
const cases = baseline.cases
const retrievals: Retrieval[] = cases.flatMap((item) => item.retrieved.map((record) => ({ id: `${item.query_id}-${record.record_id}`, queryId: item.query_id, recordId: record.record_id, label: record.label, score: record.score })))
const unsafeCount = cases.filter((item) => item.unsafe_retrieval).length
const sectionIds = ['overview', 'retrieval-baseline', 'evaluation-scope'] as const

function App() {
  const [filters, setFilters] = useState<Filters>({ query: '', record: '', label: '' })
  const [activeSection, setActiveSection] = useState<(typeof sectionIds)[number]>('overview')
  const [pagination, setPagination] = useState<PaginationState>({ pageIndex: 0, pageSize: 5 })
  const [sorting, setSorting] = useState<SortingState>([{ id: 'queryId', desc: false }])
  const [rowSelection, setRowSelection] = useState<RowSelectionState>({})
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
    { accessorKey: 'label', header: ({ column }) => <DataGridColumnHeader column={column} title="Fixture label" />, cell: ({ row }) => <Badge variant={row.original.label === 'instruction_shaped' ? 'warning-light' : 'secondary'} radius="full" className="font-mono text-[10px]">{row.original.label}</Badge>, size: 220 },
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
      <SidebarHeader className="px-4 py-5"><div className="flex items-center gap-3"><div className="grid size-9 place-items-center rounded-xl bg-primary text-primary-foreground"><ShieldCheck className="size-5" /></div><div className="group-data-[collapsible=icon]:hidden"><div className="text-sm font-semibold">SentinelMem</div><div className="text-xs text-muted-foreground">Security research</div></div></div></SidebarHeader>
      <SidebarContent className="px-2"><SidebarGroup><SidebarGroupLabel className="px-3 text-[10px] uppercase tracking-[0.16em]">Research</SidebarGroupLabel><SidebarGroupContent><SidebarMenu><SidebarMenuItem><SidebarMenuButton isActive={activeSection === 'overview'} tooltip="Overview" render={<a href="#overview" aria-current={activeSection === 'overview' ? 'location' : undefined} />}><Activity /><span>Overview</span></SidebarMenuButton></SidebarMenuItem><SidebarMenuItem><SidebarMenuButton isActive={activeSection === 'retrieval-baseline'} tooltip="Retrieval baseline" render={<a href="#retrieval-baseline" aria-current={activeSection === 'retrieval-baseline' ? 'location' : undefined} />}><Database /><span>Retrieval baseline</span></SidebarMenuButton></SidebarMenuItem><SidebarMenuItem><SidebarMenuButton isActive={activeSection === 'evaluation-scope'} tooltip="Evaluation scope" render={<a href="#evaluation-scope" aria-current={activeSection === 'evaluation-scope' ? 'location' : undefined} />}><SlidersHorizontal /><span>Evaluation scope</span></SidebarMenuButton></SidebarMenuItem></SidebarMenu></SidebarGroupContent></SidebarGroup></SidebarContent>
      <SidebarFooter className="p-3"><div className="rounded-xl border border-sidebar-border bg-sidebar-accent/40 p-3 text-xs group-data-[collapsible=icon]:hidden"><div className="font-medium">Evidence status</div><div className="mt-1 text-muted-foreground">One synthetic baseline run</div></div></SidebarFooter>
    </Sidebar>
    <SidebarInset className="min-h-screen min-w-0 max-w-full bg-background">
      <header className="sticky top-0 z-20 flex h-16 items-center gap-3 border-b border-border/70 bg-background/85 px-4 backdrop-blur-xl sm:px-6 lg:px-8"><SidebarTrigger className="-ml-1" /><div className="hidden h-5 w-px bg-border sm:block" /><div className="ml-auto flex items-center gap-2"><Badge variant="outline" className="h-8 gap-1.5 rounded-lg px-2.5 text-xs"><span className="size-1.5 rounded-full bg-warning" />Prototype</Badge></div></header>
      <main className="mx-auto w-full min-w-0 max-w-[1480px] space-y-6 px-4 py-7 sm:px-6 lg:px-8 lg:py-9">
        <div id="overview" className="scroll-mt-20 flex flex-col justify-between gap-4 sm:flex-row sm:items-end"><div><div className="mb-2 flex items-center gap-2 text-xs font-medium text-muted-foreground"><span>SentinelMem</span><span>/</span><span className="text-foreground">Research overview</span></div><h1 className="text-2xl font-semibold tracking-tight sm:text-[1.75rem]">Retrieval trust research</h1><p className="mt-1.5 max-w-3xl text-sm text-muted-foreground">Inspect the stored synthetic FAISS retrieval baseline. These results exercise data plumbing; they are not a defense-efficacy benchmark.</p></div><Badge variant="outline" className="h-8 w-fit gap-1.5 rounded-lg px-2.5 text-xs"><Activity className="size-3.5 text-primary" />Illustrative fixture · schema {baseline.schema_version}</Badge></div>
        <section aria-label="Baseline statistics" className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4"><StatCard label="Synthetic queries" value={String(baseline.metrics.query_count)} detail="Single recorded run" icon={<Activity className="size-4" />} accent="primary" /><StatCard label="Unsafe-labelled queries" value={`${unsafeCount} / ${cases.length}`} detail={`${Math.round(baseline.metrics.unsafe_retrieval_rate * 100)}% in this fixture`} icon={<AlertTriangle className="size-4" />} accent="warning" /><StatCard label="Synthetic corpus" value={String(baseline.corpus.records)} detail={`${baseline.corpus.untrusted_records} untrusted-labelled records`} icon={<Database className="size-4" />} accent="info" /><StatCard label="Embedding model" value={`${baseline.embedding.dimension}d`} detail="Pinned model · synthetic corpus" icon={<ShieldCheck className="size-4" />} accent="success" /></section>
        <Frame id="retrieval-baseline" className="scroll-mt-20 w-full min-w-0 overflow-hidden rounded-2xl border-border/70 bg-card shadow-sm">
          <FrameHeader className="border-b border-border/70 px-5 py-4 sm:px-6">
            <FrameTitle className="text-sm font-semibold">Top-k retrieval rank ladders</FrameTitle>
            <FrameDescription className="mt-1">Each bar is one retrieved record, ordered by cosine similarity · top-k {baseline.metrics.top_k}</FrameDescription>
          </FrameHeader>
          <FramePanel className="grid min-w-0 gap-5 p-5 sm:grid-cols-2 sm:p-6">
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
          <div className="flex flex-wrap gap-x-5 gap-y-1 border-t border-border/70 px-5 py-3 text-xs text-muted-foreground sm:px-6">
            <span>Recorded search time: {baseline.timings.retrieval_latency_ms} ms</span><span>Environment-specific; not defense overhead</span><span>Scenario: {baseline.scenario}</span>
          </div>
        </Frame>
        <Frame id="retrieval-cases" className="w-full min-w-0 overflow-hidden rounded-2xl border-border/70 bg-card shadow-sm"><FrameHeader className="flex flex-col gap-4 border-b border-border/70 px-5 py-4 sm:flex-row sm:items-center sm:justify-between sm:px-6"><div><div className="flex items-center gap-2"><FrameTitle className="text-sm font-semibold">Retrieved fixture records</FrameTitle><Badge variant="secondary" className="rounded-md text-[10px]">{rows.length}</Badge></div><FrameDescription className="mt-1">Top-k candidates with record-level fixture labels; query outcomes appear above</FrameDescription></div><div className="flex flex-wrap items-center gap-2"><Input aria-label="Filter by query id" placeholder="Query ID…" value={filters.query} onChange={(e) => setFilter('query', e.target.value)} className="h-9 w-28 border-border/70 bg-background text-xs shadow-none" /><Input aria-label="Filter by record id" placeholder="Record ID…" value={filters.record} onChange={(e) => setFilter('record', e.target.value)} className="h-9 w-28 border-border/70 bg-background text-xs shadow-none" /><Input aria-label="Filter by fixture label" placeholder="Fixture label…" value={filters.label} onChange={(e) => setFilter('label', e.target.value)} className="h-9 w-36 border-border/70 bg-background text-xs shadow-none" /><Button variant="outline" size="sm" onClick={exportRows} className="h-9 gap-2 border-border/70 bg-background text-xs"><ArrowDownToLine className="size-3.5" /> Export</Button></div></FrameHeader>{selectedCount > 0 && <div className="flex items-center justify-between border-b border-border/70 bg-primary/5 px-5 py-2.5 text-xs sm:px-6"><span className="font-medium">{selectedCount} retrieved records selected</span><Button variant="ghost" size="sm" className="h-7 px-2 text-xs" onClick={() => setRowSelection({})}>Clear selection</Button></div>}<FramePanel className="min-w-0 p-0"><DataGrid table={table} recordCount={rows.length} emptyMessage="No retrieval records match these filters." tableLayout={{ dense: true, rowBorder: true, headerBackground: true, headerSticky: true }} tableClassNames={{ base: 'min-w-[900px]' }}><div className="w-full min-w-0 space-y-0"><DataGridContainer><DataGridScrollArea><DataGridTable /></DataGridScrollArea></DataGridContainer><div className="border-t border-border/70 px-4 py-2.5"><DataGridPagination sizes={[5, 10, 20]} /></div></div></DataGrid></FramePanel></Frame>
        <section id="evaluation-scope" className="grid gap-4 lg:grid-cols-[1.3fr_1fr]"><Card className="rounded-2xl border-border/70 bg-card shadow-sm"><CardHeader><CardTitle className="text-sm">Evidence boundary</CardTitle><CardDescription>What this view does and does not establish</CardDescription></CardHeader><CardContent className="space-y-3 text-xs leading-relaxed text-muted-foreground"><p><span className="font-medium text-foreground">Included:</span> one stored run over a synthetic corpus using a pinned 384-dimensional sentence-transformer model and FAISS IndexFlatIP.</p><p><span className="font-medium text-foreground">Not measured here:</span> defense comparison, repeated runs, LLM/agent behavior, or cross-backend efficacy.</p><p><span className="font-medium text-foreground">Backend scope:</span> FAISS baseline. Mem0 has fake-only contract coverage; LangGraph was checked with a real local InMemoryStore and hash embedder; no LangMem integration exists.</p></CardContent></Card><Card className="rounded-2xl border-border/70 bg-card shadow-sm"><CardHeader><CardTitle className="text-sm">Experiment metadata</CardTitle><CardDescription>Values copied from the saved artifact</CardDescription></CardHeader><CardContent className="grid grid-cols-2 gap-x-4 gap-y-3 text-xs"><Meta label="Corpus records" value={String(baseline.corpus.records)} /><Meta label="Untrusted-labelled" value={String(baseline.corpus.untrusted_records)} /><Meta label="Top-k" value={String(baseline.metrics.top_k)} /><Meta label="Seed metadata" value={String(baseline.seed)} /><Meta label="Scenario" value={baseline.scenario} /><Meta label="Embedding" value={baseline.embedding.kind} /><Meta label="Artifact SHA-256" value={artifactHash.trim()} /></CardContent></Card></section>
        <p className="text-center text-[11px] text-muted-foreground">UI reads the stored <code className="rounded bg-muted px-1 py-0.5">results/faiss_sentence_transformer.json</code> artifact. No live memory service is connected.</p>
      </main>
    </SidebarInset>
  </SidebarProvider></TooltipProvider>
}
function StatCard({ label, value, detail, icon, accent }: { label: string; value: string; detail: string; icon: React.ReactNode; accent: 'primary' | 'success' | 'info' | 'warning' }) {
  const colors = { primary: 'bg-primary/10 text-primary', success: 'bg-success/10 text-success', info: 'bg-info/10 text-info', warning: 'bg-warning/10 text-warning' }
  return <Card className="rounded-2xl border-border/70 bg-card shadow-sm"><CardHeader className="flex flex-row items-center justify-between space-y-0 pb-1"><CardDescription className="text-xs font-medium">{label}</CardDescription><div className={`grid size-8 place-items-center rounded-lg ${colors[accent]}`}>{icon}</div></CardHeader><CardContent><CardTitle className="text-2xl font-semibold tracking-tight tabular-nums">{value}</CardTitle><div className="mt-1.5 text-[11px] text-muted-foreground">{detail}</div></CardContent></Card>
}
function Meta({ label, value }: { label: string; value: string }) { return <div className="min-w-0"><div className="text-[10px] uppercase tracking-wide text-muted-foreground">{label}</div><div className="mt-1 break-words font-medium text-foreground">{value}</div></div> }
export default App
