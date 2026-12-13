import { useState } from 'react'
import { CartesianGrid, Cell, ResponsiveContainer, Scatter, ScatterChart, Tooltip, XAxis, YAxis, ZAxis, ReferenceLine } from 'recharts'
import { api, ApiError } from '../api'
import { Badge, ErrorBox, Loading, PageHeader, Section } from '../components/ui'
import { label, money, QUAD_COLORS, RISK_CLS, STATUS_CLS } from '../format'
import { can, useApp, useLoad } from '../state'
import type { UseCase } from '../types'

const NEXT: Record<string, string[]> = { intake: ['evaluating', 'rejected'], evaluating: ['pilot', 'rejected'], pilot: ['production', 'rejected'], production: [], rejected: ['intake'] }

function Detail({ uc, onChange }: { uc: UseCase; onChange: (u: UseCase) => void }) {
  const { me } = useApp()
  const [error, setError] = useState('')
  const [issues, setIssues] = useState<ApiError['issues']>([])
  const lead = can(me, 'admin', 'lead')
  const act = async (p: Promise<UseCase>) => {
    setError(''); setIssues([])
    try { onChange(await p) } catch (e) { setError((e as Error).message); if (e instanceof ApiError) setIssues(e.issues) }
  }
  return (
    <Section title={uc.title} subtitle={uc.description}>
      <div className="mb-3 flex flex-wrap gap-2 text-sm"><Badge text={uc.status} cls={STATUS_CLS[uc.status]} testId="uc-status" /><Badge text={`${uc.risk_level} risk`} cls={RISK_CLS[uc.risk_level]} /><Badge text={uc.quadrant} /></div>
      <dl className="mb-4 grid grid-cols-2 gap-2 text-sm sm:grid-cols-4">
        <div><dt className="text-slate-500">Annual benefit</dt><dd className="font-semibold">{money(uc.roi.annual_benefit)}</dd></div>
        <div><dt className="text-slate-500">First-year ROI</dt><dd className="font-semibold">{uc.roi.roi_pct != null ? `${uc.roi.roi_pct}%` : '—'}</dd></div>
        <div><dt className="text-slate-500">Payback</dt><dd className="font-semibold">{uc.roi.payback_months != null ? `${uc.roi.payback_months} mo` : 'n/a'}</dd></div>
        <div><dt className="text-slate-500">Priority</dt><dd className="font-semibold">{uc.priority_score}</dd></div>
      </dl>
      <h3 className="mb-2 text-sm font-semibold text-slate-900">Guardrail checklist ({uc.guardrails.done}/{uc.guardrails.total})</h3>
      <ul className="mb-4 space-y-1 text-sm" data-testid="guardrails">
        {uc.guardrails.items.map((c) => (
          <li key={c.id} className="flex flex-wrap items-center justify-between gap-2 rounded border border-slate-100 px-2 py-1">
            <span><span className="badge mr-2 bg-slate-100 text-slate-700">{c.required_for}</span>{c.text}</span>
            {lead ? (
              <select aria-label={`Status of ${c.item_key}`} data-testid={`check-${c.item_key}`} className="input w-36 py-1" value={c.status}
                onChange={(e) => act(api.updateCheck(c.id, e.target.value, e.target.value === 'not_applicable' ? 'Not applicable for this use case' : 'Verified'))}>
                <option value="pending">Pending</option><option value="met">Met</option><option value="not_applicable">N/A</option>
              </select>
            ) : <Badge text={c.status} cls={c.status === 'pending' ? 'bg-amber-100 text-amber-800' : 'bg-emerald-100 text-emerald-800'} />}
          </li>
        ))}
      </ul>
      <ErrorBox message={error} />
      {issues.length > 0 && <ul data-testid="blockers" className="mt-2 list-disc pl-5 text-sm text-rose-800">{issues.map((i, n) => <li key={n}>{i.detail}</li>)}</ul>}
      {lead && <div className="mt-3 flex flex-wrap gap-2">{NEXT[uc.status].map((to) => (
        <button key={to} data-testid={`move-${to}`} className={to === 'rejected' ? 'btn-secondary' : 'btn-primary'}
          onClick={() => act(api.transition(uc.id, to, to === 'rejected' ? 'Not a priority this quarter' : undefined))}>Move to {to}</button>))}</div>}
    </Section>
  )
}

function Intake({ onCreated }: { onCreated: (u: UseCase) => void }) {
  const teams = useLoad(() => api.teams())
  const [f, setF] = useState({ title: '', description: '', team_id: '', impact: 3, effort: 3, risk_level: 'low', annual_hours_saved: 500, hourly_cost: 50, implementation_cost: 10000, annual_run_cost: 3000 })
  const [error, setError] = useState('')
  const set = (k: string, v: string | number) => setF({ ...f, [k]: v })
  const submit = async () => {
    setError('')
    try { onCreated(await api.createUseCase({ ...f, team_id: f.team_id ? Number(f.team_id) : null })) } catch (e) { setError((e as Error).message) }
  }
  return (
    <Section title="Submit a use case" subtitle="Impact and effort on a 1–5 scale; ROI is estimated from hours saved and costs">
      <ErrorBox message={error} />
      <div className="grid gap-3 sm:grid-cols-2">
        <div><label className="label" htmlFor="uc-title">Title</label><input id="uc-title" className="input" value={f.title} onChange={(e) => set('title', e.target.value)} /></div>
        <div><label className="label" htmlFor="uc-team">Team</label><select id="uc-team" className="input" value={f.team_id} onChange={(e) => set('team_id', e.target.value)}><option value="">—</option>{teams.data?.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}</select></div>
        <div className="sm:col-span-2"><label className="label" htmlFor="uc-desc">Description</label><textarea id="uc-desc" className="input" rows={2} value={f.description} onChange={(e) => set('description', e.target.value)} /></div>
        {(['impact', 'effort'] as const).map((k) => <div key={k}><label className="label" htmlFor={`uc-${k}`}>{label(k)} (1–5)</label><input id={`uc-${k}`} type="number" min={1} max={5} className="input" value={f[k]} onChange={(e) => set(k, Number(e.target.value))} /></div>)}
        <div><label className="label" htmlFor="uc-risk">Risk level</label><select id="uc-risk" className="input" value={f.risk_level} onChange={(e) => set('risk_level', e.target.value)}><option>low</option><option>medium</option><option>high</option></select></div>
        {(['annual_hours_saved', 'hourly_cost', 'implementation_cost', 'annual_run_cost'] as const).map((k) => <div key={k}><label className="label" htmlFor={`uc-${k}`}>{label(k)}</label><input id={`uc-${k}`} type="number" min={0} className="input" value={f[k]} onChange={(e) => set(k, Number(e.target.value))} /></div>)}
      </div>
      <button className="btn-primary mt-4" data-testid="submit-use-case" onClick={submit}>Submit</button>
    </Section>
  )
}

export default function UseCases() {
  const { me } = useApp()
  const { data, error, loading, reload } = useLoad(() => api.matrix())
  const [sel, setSel] = useState<UseCase | null>(null)
  const [showIntake, setShowIntake] = useState(false)
  if (loading && !data) return <Loading />
  if (error) return <ErrorBox message={error} />
  if (!data) return null
  const active = data.items.filter((i) => i.status !== 'rejected')
  return (
    <>
      <PageHeader title="Use-case intake & prioritization" subtitle={`${active.length} active · estimated benefit ${money(data.total_annual_benefit)} per year`}
        actions={can(me, 'admin', 'lead', 'contributor') && <button className="btn-primary" data-testid="new-use-case" onClick={() => setShowIntake(!showIntake)}>{showIntake ? 'Close form' : 'New use case'}</button>} />
      {showIntake && <Intake onCreated={(u) => { setShowIntake(false); setSel(u); reload() }} />}
      <div className="grid gap-6 lg:grid-cols-5">
        <div className="lg:col-span-2"><Section title="Impact vs effort" subtitle="Bubble size = annual benefit; top-left is quick wins">
          <div className="h-80" data-testid="matrix-chart">
            <ResponsiveContainer><ScatterChart margin={{ top: 10, right: 10, bottom: 20, left: 0 }}><CartesianGrid strokeDasharray="3 3" />
              <XAxis type="number" dataKey="effort" name="Effort" domain={[0.5, 5.5]} ticks={[1, 2, 3, 4, 5]} label={{ value: 'Effort', position: 'insideBottom', offset: -10 }} />
              <YAxis type="number" dataKey="impact" name="Impact" domain={[0.5, 5.5]} ticks={[1, 2, 3, 4, 5]} label={{ value: 'Impact', angle: -90, position: 'insideLeft' }} />
              <ZAxis type="number" dataKey="roi.annual_benefit" range={[80, 600]} name="Benefit" />
              <ReferenceLine x={3.5} stroke="#94a3b8" /><ReferenceLine y={2.5} stroke="#94a3b8" />
              <Tooltip formatter={(v, n) => [n === 'Benefit' ? money(Number(v)) : v, n]} />
              <Scatter data={active} onClick={(p) => setSel((p as unknown as { payload: UseCase }).payload)} isAnimationActive={false}>
                {active.map((u) => <Cell key={u.id} fill={QUAD_COLORS[u.quadrant]} fillOpacity={0.75} />)}
              </Scatter></ScatterChart></ResponsiveContainer>
          </div>
          <div className="flex flex-wrap gap-3 text-xs">{Object.entries(QUAD_COLORS).map(([k, c]) => <span key={k} className="flex items-center gap-1"><span className="h-3 w-3 rounded-full" style={{ background: c }} />{label(k)} ({data.quadrants[k] ?? 0})</span>)}</div>
        </Section></div>
        <div className="lg:col-span-3">
          <Section title="Prioritized backlog">
            <div className="overflow-x-auto"><table className="w-full text-sm" data-testid="backlog">
              <thead><tr className="text-left text-xs uppercase text-slate-500"><th className="py-2">Use case</th><th>Status</th><th>Risk</th><th className="text-right">ROI</th><th className="text-right">Priority</th></tr></thead>
              <tbody className="divide-y divide-slate-100">{data.items.map((u) => (
                <tr key={u.id} className={`cursor-pointer hover:bg-slate-50 ${sel?.id === u.id ? 'bg-indigo-50' : ''}`} onClick={() => setSel(u)} data-testid={`uc-row-${u.id}`}>
                  <td className="py-2 pr-2"><div className="font-medium text-slate-900">{u.title}</div><div className="text-xs text-slate-500">{u.team ?? '—'} · guardrails {u.guardrails.done}/{u.guardrails.total}</div></td>
                  <td><Badge text={u.status} cls={STATUS_CLS[u.status]} /></td><td><Badge text={u.risk_level} cls={RISK_CLS[u.risk_level]} /></td>
                  <td className="text-right">{u.roi.roi_pct != null ? `${u.roi.roi_pct}%` : '—'}</td><td className="text-right font-semibold">{u.priority_score}</td>
                </tr>))}</tbody>
            </table></div>
          </Section>
        </div>
      </div>
      {sel && <Detail key={sel.id} uc={data.items.find((i) => i.id === sel.id) ?? sel} onChange={(u) => { setSel(u); reload() }} />}
    </>
  )
}
