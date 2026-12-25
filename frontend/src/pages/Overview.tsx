import { useState } from 'react'
import { Area, AreaChart, Bar, BarChart, CartesianGrid, PolarAngleAxis, PolarGrid, PolarRadiusAxis, Radar, RadarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api } from '../api'
import { Badge, ErrorBox, Kpi, Loading, PageHeader, Section, Spinner } from '../components/ui'
import { label, money, num, STATUS_CLS } from '../format'
import { useLoad } from '../state'

type ExportFormat = 'json' | 'csv'

export default function Overview() {
  const { data: d, error, loading } = useLoad(() => api.dashboard())
  const brief = useLoad(() => api.executiveBrief())
  const [exporting, setExporting] = useState<ExportFormat | null>(null)
  const [exportError, setExportError] = useState('')
  const exportBrief = async (format: ExportFormat) => {
    setExporting(format)
    setExportError('')
    try {
      await api.exportExecutiveBrief(format)
    } catch (e) {
      setExportError(e instanceof Error ? e.message : 'Export failed')
    } finally {
      setExporting(null)
    }
  }
  if (loading && !d) return <Loading />
  if (error) return <ErrorBox message={error} />
  if (!d) return null
  const radar = d.readiness ? Object.entries(d.readiness.dimension_scores).map(([k, v]) => ({ dim: label(k), score: v })) : []
  const actions = brief.data?.recommended_actions ?? []
  return (
    <>
      <PageHeader title={d.organization.name} subtitle={`${d.organization.industry} · ${num(d.organization.employees)} employees · AI enablement overview`}
        actions={
          <div className="flex flex-wrap gap-2">
            {(['json', 'csv'] as ExportFormat[]).map((f) => (
              <button key={f} className="btn-secondary" data-testid={`export-brief-${f}`} disabled={exporting !== null} onClick={() => exportBrief(f)}>
                {exporting === f && <Spinner />}Export {f.toUpperCase()}
              </button>
            ))}
          </div>
        } />
      {exportError && <ErrorBox message={exportError} />}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <Kpi testId="kpi-readiness" label="Readiness" value={d.readiness ? `${d.readiness.overall}/100` : '—'} hint={d.readiness?.level} />
        <Kpi testId="kpi-active" label="Weekly active users" value={num(d.adoption.active_users_latest)} hint={d.adoption.active_users_change != null ? `${d.adoption.active_users_change >= 0 ? '+' : ''}${d.adoption.active_users_change} vs 4 weeks ago` : undefined} />
        <Kpi testId="kpi-hours" label="Hours saved (12 wk)" value={num(d.adoption.total_hours_saved)} />
        <Kpi testId="kpi-p2p" label="Pilot → production" value={d.adoption.pilot_to_production_rate != null ? `${d.adoption.pilot_to_production_rate}%` : '—'} hint={`${d.use_cases.total} use cases · ${money(d.use_cases.total_annual_benefit)}/yr est.`} />
      </div>
      <div className="grid gap-6 lg:grid-cols-2">
        <Section title="Readiness by dimension" subtitle={d.readiness ? `Assessed ${d.readiness.assessed_on}` : 'No assessment yet'}>
          <div className="h-72" data-testid="overview-radar">
            <ResponsiveContainer><RadarChart data={radar}><PolarGrid /><PolarAngleAxis dataKey="dim" /><PolarRadiusAxis domain={[0, 100]} tick={false} />
              <Radar dataKey="score" stroke="#4f46e5" fill="#6366f1" fillOpacity={0.35} isAnimationActive={false} /><Tooltip /></RadarChart></ResponsiveContainer>
          </div>
        </Section>
        <Section title="Weekly active users" subtitle="All teams, last 12 weeks">
          <div className="h-72"><ResponsiveContainer><AreaChart data={d.adoption.weekly}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="week_start" tickFormatter={(v: string) => v.slice(5)} /><YAxis />
            <Tooltip /><Area dataKey="active_users" name="Active users" stroke="#4f46e5" fill="#c7d2fe" isAnimationActive={false} /></AreaChart></ResponsiveContainer></div>
        </Section>
        <Section title="Use-case pipeline">
          <div className="h-64"><ResponsiveContainer><BarChart data={d.adoption.funnel}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="stage" tickFormatter={label} /><YAxis allowDecimals={false} />
            <Tooltip /><Bar dataKey="count" fill="#10b981" isAnimationActive={false} /></BarChart></ResponsiveContainer></div>
        </Section>
        <Section title="Top priorities" subtitle="Highest priority score (impact, ROI and effort)">
          <ul className="divide-y divide-slate-100" data-testid="top-priorities">
            {d.use_cases.top.map((u) => (
              <li key={u.id} className="flex items-center justify-between gap-3 py-2 text-sm">
                <span className="min-w-0 truncate font-medium text-slate-900">{u.title}</span>
                <span className="flex shrink-0 items-center gap-2"><Badge text={u.status} cls={STATUS_CLS[u.status]} /><span className="w-10 text-right font-semibold">{u.priority_score}</span></span>
              </li>
            ))}
          </ul>
          <p className="mt-3 text-xs text-slate-500">Training: {d.training.completed}/{d.training.enrollments} enrollments completed ({d.training.completion_rate}%).</p>
        </Section>
      </div>
      <Section title="Recommended enablement actions" subtitle="Prioritized from readiness, guardrails, skills, adoption and the pipeline">
        <div data-testid="recommended-actions">
          {brief.loading && !brief.data ? <p className="text-sm text-slate-500" role="status">Loading recommendations…</p>
            : brief.error ? <ErrorBox message={brief.error} />
            : actions.length === 0 ? <p className="text-sm text-slate-500">No recommended actions right now.</p>
            : (
              <ol className="divide-y divide-slate-100">
                {actions.map((a, i) => (
                  <li key={`${a.area}-${i}`} className="flex items-start gap-3 py-2 text-sm">
                    <Badge text={a.priority} cls={a.priority === 'high' ? 'bg-rose-100 text-rose-800' : 'bg-amber-100 text-amber-800'} />
                    <span className="min-w-0"><span className="font-medium text-slate-900">{label(a.area)}:</span> <span className="text-slate-700">{a.action}</span></span>
                  </li>
                ))}
              </ol>
            )}
        </div>
      </Section>
    </>
  )
}
