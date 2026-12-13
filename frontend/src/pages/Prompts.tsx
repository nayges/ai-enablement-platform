import { useState } from 'react'
import { api } from '../api'
import { ErrorBox, Loading, PageHeader, Section } from '../components/ui'
import { can, useApp, useLoad } from '../state'

function Stars({ value, onRate }: { value: number | null; onRate?: (n: number) => void }) {
  return <span className="inline-flex" aria-label={`Rating ${value ?? 'none'}`}>{[1, 2, 3, 4, 5].map((n) => (
    <button key={n} type="button" disabled={!onRate} data-testid={onRate ? `star-${n}` : undefined} aria-label={`Rate ${n}`} onClick={() => onRate?.(n)}
      className={`text-lg leading-none ${value && n <= Math.round(value) ? 'text-amber-500' : 'text-slate-300'}`}>★</button>))}</span>
}

export default function Prompts() {
  const { me } = useApp()
  const [q, setQ] = useState('')
  const list = useLoad(() => api.prompts(q), [q])
  const [selId, setSelId] = useState<number | null>(null)
  const detail = useLoad(() => (selId ? api.prompt(selId) : Promise.resolve(null)), [selId])
  const [values, setValues] = useState<Record<string, string>>({})
  const [rendered, setRendered] = useState('')
  const [draft, setDraft] = useState({ body: '', changelog: '' })
  const [creating, setCreating] = useState({ title: '', category: 'general', body: '' })
  const [error, setError] = useState('')
  const writer = can(me, 'admin', 'lead', 'contributor')
  const act = async (fn: () => Promise<unknown>) => { setError(''); try { await fn(); list.reload(); detail.reload() } catch (e) { setError((e as Error).message) } }
  const d = detail.data
  return (
    <>
      <PageHeader title="Prompt & template library" subtitle="Versioned, rated templates with {{variables}}. Every change creates a new version." />
      <ErrorBox message={error} />
      <div className="grid gap-6 lg:grid-cols-5">
        <div className="space-y-4 lg:col-span-2">
          <Section title="Templates" actions={<input aria-label="Search prompts" className="input w-40" placeholder="Search…" value={q} onChange={(e) => setQ(e.target.value)} />}>
            {list.loading && !list.data ? <Loading /> : (
              <ul className="divide-y divide-slate-100 text-sm" data-testid="prompt-list">{list.data?.map((p) => (
                <li key={p.id}><button className={`w-full py-2 text-left hover:bg-slate-50 ${selId === p.id ? 'bg-indigo-50' : ''}`} data-testid={`prompt-${p.slug}`} onClick={() => { setSelId(p.id); setRendered(''); setValues({}) }}>
                  <div className="flex justify-between gap-2"><span className="font-medium text-slate-900">{p.title}</span><span className="text-xs text-slate-500">v{p.current_version}</span></div>
                  <div className="flex items-center gap-2 text-xs text-slate-500"><span className="badge bg-slate-100 text-slate-700">{p.category}</span><Stars value={p.rating_avg} />{p.rating_avg ?? '—'} ({p.rating_count})</div>
                </button></li>))}</ul>)}
          </Section>
          {writer && <Section title="New template">
            <div className="space-y-2">
              <input aria-label="Template title" className="input" placeholder="Title" value={creating.title} onChange={(e) => setCreating({ ...creating, title: e.target.value })} />
              <input aria-label="Template category" className="input" placeholder="Category" value={creating.category} onChange={(e) => setCreating({ ...creating, category: e.target.value })} />
              <textarea aria-label="Template body" className="input" rows={3} placeholder="Body with {{variables}}" value={creating.body} onChange={(e) => setCreating({ ...creating, body: e.target.value })} />
              <button className="btn-primary" data-testid="create-prompt" onClick={() => act(async () => { const p = await api.createPrompt(creating); setSelId(p.id); setCreating({ title: '', category: 'general', body: '' }) })}>Create</button>
            </div>
          </Section>}
        </div>
        <div className="lg:col-span-3">
          {!d ? <Section title="Select a template"><p className="text-sm text-slate-500">Pick a template to see versions, rate it and fill in its variables.</p></Section> : (
            <Section title={d.title} subtitle={`Version ${d.current_version} of ${d.versions_count} · ${d.category}`}>
              <pre data-testid="prompt-body" className="whitespace-pre-wrap rounded-lg bg-slate-100 p-3 text-sm">{d.body}</pre>
              <div className="mt-3 flex items-center gap-2 text-sm">Your rating: <Stars value={d.rating_avg} onRate={(n) => act(() => api.rate(d.id, n))} /><span data-testid="rating-avg">{d.rating_avg ?? '—'}</span> avg</div>
              {d.variables.length > 0 && <div className="mt-4 space-y-2">
                <h3 className="text-sm font-semibold text-slate-900">Fill variables</h3>
                {d.variables.map((v) => <input key={v} aria-label={`Value for ${v}`} data-testid={`var-${v}`} className="input" placeholder={v} value={values[v] ?? ''} onChange={(e) => setValues({ ...values, [v]: e.target.value })} />)}
                <button className="btn-secondary" data-testid="render" onClick={() => act(async () => setRendered((await api.render(d.id, values)).text))}>Render</button>
                {rendered && <pre data-testid="rendered" className="whitespace-pre-wrap rounded-lg bg-emerald-50 p-3 text-sm text-emerald-800">{rendered}</pre>}
              </div>}
              {writer && <div className="mt-4 space-y-2">
                <h3 className="text-sm font-semibold text-slate-900">Publish a new version</h3>
                <textarea aria-label="New version body" className="input" rows={3} value={draft.body} placeholder="Updated body" onChange={(e) => setDraft({ ...draft, body: e.target.value })} />
                <input aria-label="Changelog" className="input" value={draft.changelog} placeholder="What changed?" onChange={(e) => setDraft({ ...draft, changelog: e.target.value })} />
                <button className="btn-primary" data-testid="add-version" onClick={() => act(async () => { await api.addVersion(d.id, draft.body, draft.changelog); setDraft({ body: '', changelog: '' }) })}>Save version</button>
              </div>}
              <h3 className="mt-5 text-sm font-semibold text-slate-900">Version history</h3>
              <ol className="mt-2 space-y-2 text-sm" data-testid="versions">{d.versions?.map((v) => <li key={v.version} className="rounded border border-slate-100 p-2"><strong>v{v.version}</strong> · {v.changelog}<div className="truncate text-xs text-slate-500">{v.body}</div></li>)}</ol>
            </Section>)}
        </div>
      </div>
    </>
  )
}
