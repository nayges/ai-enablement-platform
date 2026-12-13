import { useState } from 'react'
import { api } from '../api'
import { ErrorBox, PageHeader, Section, Spinner } from '../components/ui'
import { useApp } from '../state'

const SUGGESTIONS = ['What should we improve first in our readiness?', 'Which use cases should we prioritize?', 'Where is our biggest skill gap?', 'Which prompt template is rated best?', 'Any open guardrail risks?']

export default function Assistant() {
  const { meta } = useApp()
  const [msgs, setMsgs] = useState<{ who: 'you' | 'assistant'; text: string; meta?: string }[]>([])
  const [text, setText] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const ask = async (m: string) => {
    if (!m.trim()) return
    setBusy(true); setError(''); setMsgs((x) => [...x, { who: 'you', text: m }]); setText('')
    try {
      const r = await api.chat(m)
      setMsgs((x) => [...x, { who: 'assistant', text: r.answer, meta: `${r.provider}${r.fallback ? ' (fallback)' : ''}` }])
    } catch (e) { setError((e as Error).message) } finally { setBusy(false) }
  }
  return (
    <>
      <PageHeader title="AI enablement assistant" subtitle={`Answers from your organization's aggregated data · provider: ${meta?.ai_provider ?? '…'}`} />
      <Section title="Ask a question">
        <div className="mb-3 flex flex-wrap gap-2">{SUGGESTIONS.map((s) => <button key={s} className="btn-secondary px-3 py-1 text-xs" onClick={() => ask(s)} disabled={busy}>{s}</button>)}</div>
        <div className="space-y-3" data-testid="chat-log">
          {msgs.map((m, i) => (
            <div key={i} className={`max-w-3xl rounded-lg px-4 py-2 text-sm ${m.who === 'you' ? 'ml-auto bg-indigo-600 text-white' : 'bg-slate-100 text-slate-800'}`} data-testid={m.who === 'assistant' ? 'assistant-answer' : undefined}>
              {m.text}{m.meta && <div className="mt-1 text-xs text-slate-500">via {m.meta}</div>}
            </div>))}
          {busy && <div className="text-sm text-slate-500"><Spinner /> Thinking…</div>}
        </div>
        <ErrorBox message={error} />
        <form className="mt-4 flex gap-2" onSubmit={(e) => { e.preventDefault(); ask(text) }}>
          <input aria-label="Message" data-testid="chat-input" className="input" maxLength={2000} value={text} onChange={(e) => setText(e.target.value)} placeholder="Ask about readiness, use cases, skills, prompts or guardrails…" />
          <button className="btn-primary" disabled={busy} data-testid="chat-send">Send</button>
        </form>
      </Section>
    </>
  )
}
