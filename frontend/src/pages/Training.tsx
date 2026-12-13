import { useState } from 'react'
import { api } from '../api'
import { ErrorBox, Kpi, Loading, PageHeader, Section } from '../components/ui'
import { can, useApp, useLoad } from '../state'

function cellColor(gap: number) {
  if (gap <= 0.25) return 'bg-emerald-100 text-emerald-800'
  if (gap <= 0.75) return 'bg-lime-100 text-lime-800'
  if (gap <= 1.25) return 'bg-amber-100 text-amber-800'
  if (gap <= 1.75) return 'bg-orange-100 text-orange-800'
  return 'bg-rose-100 text-rose-800'
}

export default function Training() {
  const { me } = useApp()
  const hm = useLoad(() => api.heatmap())
  const paths = useLoad(() => api.paths())
  const ens = useLoad(() => api.enrollments())
  const emps = useLoad(() => api.employees())
  const sum = useLoad(() => api.trainingSummary())
  const [emp, setEmp] = useState('')
  const [path, setPath] = useState('')
  const [error, setError] = useState('')
  const writer = can(me, 'admin', 'lead', 'contributor')
  const reloadAll = () => { hm.reload(); paths.reload(); ens.reload(); sum.reload() }
  const act = async (p: Promise<unknown>) => { setError(''); try { await p; reloadAll() } catch (e) { setError((e as Error).message) } }
  if (hm.loading && !hm.data) return <Loading />
  if (hm.error) return <ErrorBox message={hm.error} />
  return (
    <>
      <PageHeader title="Skills & training" subtitle="Role-based skill targets, learning paths and completion. Completing a path raises the skills it awards." />
      <ErrorBox message={error} />
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <Kpi label="Learners tracked" value={sum.data?.employees ?? '—'} />
        <Kpi label="Enrollments" value={sum.data?.enrollments ?? '—'} />
        <Kpi testId="kpi-completion" label="Completion rate" value={sum.data ? `${sum.data.completion_rate}%` : '—'} />
        <Kpi label="Largest gap" value={hm.data?.skills.find((s) => s.key === hm.data?.largest_gap)?.label ?? '—'} />
      </div>
      <Section title="Skills-gap heatmap" subtitle="Average levels below the role target (0 = on target, 2+ = large gap)">
        <div className="overflow-x-auto"><table className="w-full border-separate border-spacing-1 text-sm" data-testid="heatmap">
          <thead><tr><th className="text-left text-xs uppercase text-slate-500">Team</th>{hm.data?.skills.map((s) => <th key={s.key} className="text-xs font-medium text-slate-500">{s.label}</th>)}</tr></thead>
          <tbody>{hm.data?.rows.map((r) => (
            <tr key={r.team_id}><td className="pr-2 font-medium text-slate-900">{r.team} <span className="text-xs text-slate-500">({r.employees})</span></td>
              {hm.data?.skills.map((s) => <td key={s.key} className={`rounded text-center font-semibold ${cellColor(r.gaps[s.key])}`} title={`${r.team} · ${s.label}`}>{r.gaps[s.key].toFixed(2)}</td>)}</tr>))}
            <tr><td className="pr-2 text-xs font-semibold uppercase text-slate-500">Org average</td>{hm.data?.skills.map((s) => <td key={s.key} className="text-center text-xs font-semibold">{hm.data?.org_average_gap[s.key].toFixed(2)}</td>)}</tr>
          </tbody></table></div>
      </Section>
      <div className="grid gap-6 lg:grid-cols-2">
        <Section title="Learning paths">
          <ul className="space-y-3" data-testid="paths">{paths.data?.map((p) => (
            <li key={p.id} className="rounded-lg border border-slate-200 p-3 text-sm">
              <div className="flex justify-between gap-2"><strong className="text-slate-900">{p.title}</strong><span className="text-xs text-slate-500">{p.total_minutes} min · {p.modules.length} modules</span></div>
              <div className="text-xs text-slate-500">For {p.target_roles.join(', ')} · awards {Object.entries(p.skill_awards).map(([k, v]) => `${k} L${v}`).join(', ')}</div>
              <div className="mt-2 h-2 rounded bg-slate-100"><div className="h-2 rounded bg-indigo-500" style={{ width: `${p.completion_rate}%` }} /></div>
              <div className="mt-1 text-xs text-slate-500">{p.completed}/{p.enrolled} completed ({p.completion_rate}%)</div>
            </li>))}</ul>
          {writer && <div className="mt-4 flex flex-wrap items-end gap-2">
            <div><label className="label" htmlFor="enroll-emp">Learner</label><select id="enroll-emp" className="input" value={emp} onChange={(e) => setEmp(e.target.value)}><option value="">Choose…</option>{emps.data?.map((e) => <option key={e.id} value={e.id}>{e.name} · {e.team} · {e.job_role}</option>)}</select></div>
            <div><label className="label" htmlFor="enroll-path">Path</label><select id="enroll-path" className="input" value={path} onChange={(e) => setPath(e.target.value)}><option value="">Choose…</option>{paths.data?.map((p) => <option key={p.id} value={p.id}>{p.title}</option>)}</select></div>
            <button className="btn-primary" data-testid="enroll" disabled={!emp || !path} onClick={() => act(api.enroll(Number(emp), Number(path)))}>Enroll</button>
          </div>}
        </Section>
        <Section title="Enrollments" subtitle="In progress first">
          <ul className="max-h-[28rem] divide-y divide-slate-100 overflow-y-auto text-sm" data-testid="enrollments">
            {[...(ens.data ?? [])].sort((a, b) => (a.status === b.status ? b.id - a.id : a.status === 'in_progress' ? -1 : 1)).map((e) => {
              const p = paths.data?.find((x) => x.id === e.path_id)
              const next = p?.modules.find((m) => !e.completed_modules.includes(m.key))
              return (
                <li key={e.id} className="flex items-center justify-between gap-2 py-2">
                  <span className="min-w-0"><span className="font-medium text-slate-900">{e.employee}</span><br /><span className="text-xs text-slate-500">{e.path} · {e.progress}%</span></span>
                  {e.status === 'completed' ? <span className="badge bg-emerald-100 text-emerald-800">completed</span>
                    : writer && next && <button className="btn-secondary px-2 py-1 text-xs" data-testid={`complete-${e.id}`} onClick={() => act(api.completeModule(e.id, next.key))}>Complete “{next.title}”</button>}
                </li>)
            })}
          </ul>
        </Section>
      </div>
    </>
  )
}
