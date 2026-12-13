import { useEffect, useState } from 'react'
import { Line, LineChart, PolarAngleAxis, PolarGrid, PolarRadiusAxis, Radar, RadarChart, ResponsiveContainer, Tooltip, XAxis, YAxis, CartesianGrid, Legend } from 'recharts'
import { api } from '../api'
import { ErrorBox, Kpi, Loading, PageHeader, Section } from '../components/ui'
import { label } from '../format'
import { can, useApp, useLoad } from '../state'
import type { Readiness as R } from '../types'

export default function Readiness() {
  const { me } = useApp()
  const q = useLoad(() => api.questionnaire())
  const hist = useLoad(() => api.readinessHistory())
  const [answers, setAnswers] = useState<Record<string, number>>({})
  const [preview, setPreview] = useState<R | null>(null)
  const [msg, setMsg] = useState('')
  const [error, setError] = useState('')
  const latest = hist.data?.[hist.data.length - 1]
  useEffect(() => { if (latest && !Object.keys(answers).length) setAnswers((latest as R & { answers?: Record<string, number> }).answers ?? {}) }, [latest, answers])
  useEffect(() => {
    const total = q.data?.dimensions.reduce((n, d) => n + d.questions.length, 0) ?? 0
    if (!total || Object.keys(answers).length < total) return
    api.readinessPreview(answers).then(setPreview).catch((e) => setError(e.message))
  }, [answers, q.data])
  if (q.loading || hist.loading) return <Loading />
  if (q.error || hist.error) return <ErrorBox message={q.error || hist.error} />
  const shown = preview ?? latest
  const prev = hist.data && hist.data.length > 1 ? hist.data[hist.data.length - 2] : null
  const radar = shown ? Object.keys(shown.dimension_scores).map((k) => ({ dim: label(k), current: shown.dimension_scores[k], previous: prev?.dimension_scores[k] ?? 0 })) : []
  const save = async () => {
    setError(''); setMsg('')
    try { const r = await api.saveReadiness(answers); setMsg(`Saved: ${r.overall}/100 (${r.level})`); hist.reload() } catch (e) { setError((e as Error).message) }
  }
  return (
    <>
      <PageHeader title="AI readiness assessment" subtitle={`5 dimensions × 4 questions · questionnaire v${q.data?.version}. Scores update live as you answer.`} />
      <ErrorBox message={error} />
      {msg && <div role="status" data-testid="readiness-saved" className="rounded-lg bg-emerald-50 px-4 py-2 text-sm text-emerald-800">{msg}</div>}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <Kpi testId="readiness-overall" label={preview ? 'Overall (live preview)' : 'Overall (latest)'} value={shown ? `${shown.overall}/100` : '—'} hint={shown?.level} />
        {prev && <Kpi label="Previous assessment" value={`${prev.overall}/100`} hint={prev.assessed_on} />}
      </div>
      <div className="grid gap-6 lg:grid-cols-2">
        <Section title="Readiness radar" subtitle="Current vs previous assessment">
          <div className="h-80" data-testid="readiness-radar"><ResponsiveContainer><RadarChart data={radar}><PolarGrid /><PolarAngleAxis dataKey="dim" /><PolarRadiusAxis domain={[0, 100]} tick={false} />
            <Radar name="Previous" dataKey="previous" stroke="#94a3b8" fill="#94a3b8" fillOpacity={0.15} isAnimationActive={false} />
            <Radar name="Current" dataKey="current" stroke="#4f46e5" fill="#6366f1" fillOpacity={0.35} isAnimationActive={false} /><Legend /><Tooltip /></RadarChart></ResponsiveContainer></div>
        </Section>
        <Section title="Recommended next steps" subtitle="From the two weakest dimensions">
          <ul className="space-y-3" data-testid="recommendations">
            {shown?.recommendations.map((r) => <li key={r.dimension} className="rounded-lg border border-slate-200 p-3 text-sm"><strong>{label(r.dimension)} · {r.score}</strong><br />{r.action}</li>)}
          </ul>
          {hist.data && hist.data.length > 1 && <div className="mt-4 h-40"><ResponsiveContainer><LineChart data={hist.data}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="assessed_on" /><YAxis domain={[0, 100]} /><Tooltip /><Line dataKey="overall" stroke="#4f46e5" isAnimationActive={false} /></LineChart></ResponsiveContainer></div>}
        </Section>
      </div>
      <Section title="Questionnaire" actions={can(me, 'admin', 'lead') ? <button className="btn-primary" data-testid="save-readiness" onClick={save}>Save assessment</button> : <span className="text-xs text-slate-500">Leads and admins can save assessments</span>}>
        <div className="grid gap-6 md:grid-cols-2">
          {q.data?.dimensions.map((d) => (
            <fieldset key={d.key} className="space-y-2"><legend className="mb-1 font-semibold text-slate-900">{d.label}</legend>
              {d.questions.map((item) => (
                <label key={item.key} className="flex items-center justify-between gap-3 text-sm">
                  <span>{item.text}</span>
                  <select className="input w-40" data-testid={`q-${item.key}`} value={answers[item.key] ?? ''} onChange={(e) => setAnswers({ ...answers, [item.key]: Number(e.target.value) })}>
                    <option value="" disabled>Choose…</option>
                    {q.data?.scale.map((s, i) => <option key={s} value={i}>{i} · {s}</option>)}
                  </select>
                </label>
              ))}
            </fieldset>
          ))}
        </div>
      </Section>
    </>
  )
}
