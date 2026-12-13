import { Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api } from '../api'
import { ErrorBox, Kpi, Loading, PageHeader, Section } from '../components/ui'
import { label, num } from '../format'
import { useLoad } from '../state'

export default function Adoption() {
  const { data: a, error, loading } = useLoad(() => api.adoption())
  if (loading && !a) return <Loading />
  if (error) return <ErrorBox message={error} />
  if (!a) return null
  const last = a.weekly[a.weekly.length - 1]
  return (
    <>
      <PageHeader title="Adoption analytics" subtitle="Weekly aggregates per team (no prompts or user content are stored)." />
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <Kpi testId="adoption-active" label="Active users (last week)" value={num(a.active_users_latest)} hint={`${last?.adoption_rate ?? 0}% of ${a.headcount} in tracked teams`} />
        <Kpi label="Sessions (last week)" value={num(last?.sessions ?? 0)} />
        <Kpi label="Hours saved (12 wk)" value={num(a.total_hours_saved)} />
        <Kpi label="Pilot → production" value={a.pilot_to_production_rate != null ? `${a.pilot_to_production_rate}%` : '—'} />
      </div>
      <div className="grid gap-6 lg:grid-cols-2">
        <Section title="Active users & adoption rate">
          <div className="h-72" data-testid="chart-active"><ResponsiveContainer><LineChart data={a.weekly}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="week_start" tickFormatter={(v: string) => v.slice(5)} />
            <YAxis yAxisId="l" /><YAxis yAxisId="r" orientation="right" unit="%" /><Tooltip /><Legend />
            <Line yAxisId="l" dataKey="active_users" name="Active users" stroke="#4f46e5" isAnimationActive={false} />
            <Line yAxisId="r" dataKey="adoption_rate" name="Adoption %" stroke="#10b981" isAnimationActive={false} /></LineChart></ResponsiveContainer></div>
        </Section>
        <Section title="Time saved per week (hours)">
          <div className="h-72"><ResponsiveContainer><BarChart data={a.weekly}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="week_start" tickFormatter={(v: string) => v.slice(5)} /><YAxis /><Tooltip />
            <Bar dataKey="hours_saved" name="Hours saved" fill="#6366f1" isAnimationActive={false} /></BarChart></ResponsiveContainer></div>
        </Section>
        <Section title="Usage by team (last 4 weeks)">
          <div className="h-72" data-testid="chart-teams"><ResponsiveContainer><BarChart data={a.by_team} layout="vertical" margin={{ left: 40 }}><CartesianGrid strokeDasharray="3 3" /><XAxis type="number" /><YAxis type="category" dataKey="team" width={120} /><Tooltip /><Legend />
            <Bar dataKey="sessions_4w" name="Sessions" fill="#4f46e5" isAnimationActive={false} /><Bar dataKey="hours_saved_4w" name="Hours saved" fill="#10b981" isAnimationActive={false} /></BarChart></ResponsiveContainer></div>
        </Section>
        <Section title="Pilots to production" subtitle="Use cases by stage">
          <div className="h-72"><ResponsiveContainer><BarChart data={a.funnel}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="stage" tickFormatter={label} /><YAxis allowDecimals={false} /><Tooltip />
            <Bar dataKey="count" name="Use cases" fill="#f59e0b" isAnimationActive={false} /></BarChart></ResponsiveContainer></div>
        </Section>
      </div>
    </>
  )
}
