import type { Adoption, AuditEvent, Dashboard, Employee, Enrollment, Heatmap, Matrix, Me, Meta, Path, Prompt, Questionnaire, Readiness, Team, TrainingSummary, UseCase, ExecutiveBrief } from './types'

export class ApiError extends Error {
  status: number
  issues: { gate?: string; detail: string }[]
  constructor(status: number, message: string, issues: ApiError['issues'] = []) { super(message); this.status = status; this.issues = issues }
}

export const TOKEN_KEY = 'enablement_token'
export const token = () => sessionStorage.getItem(TOKEN_KEY)

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers: Record<string, string> = {}
  if (init.body) headers['Content-Type'] = 'application/json'
  const t = token()
  if (t) headers.Authorization = `Bearer ${t}`
  let res: Response
  try {
    res = await fetch(path, { ...init, headers })
  } catch {
    throw new ApiError(0, 'Cannot reach the API server. Is the backend running?')
  }
  if (!res.ok) {
    let body: { detail?: string; issues?: ApiError['issues']; errors?: { loc: string[]; msg: string }[] } = {}
    try { body = await res.json() } catch { /* non-JSON */ }
    if (res.status === 401 && t) { sessionStorage.removeItem(TOKEN_KEY); window.dispatchEvent(new Event('auth-expired')) }
    const detail = body.errors?.length ? `${body.detail}: ${body.errors.map((e) => `${e.loc.slice(1).join('.')} ${e.msg}`).join('; ')}` : body.detail
    throw new ApiError(res.status, detail ?? `Request failed (${res.status})`, body.issues ?? [])
  }
  return res.json() as Promise<T>
}
const send = <T>(method: string, path: string, body: unknown = {}) => request<T>(path, { method, body: JSON.stringify(body) })

interface TokenOut { access_token: string; user: Me }
export const api = {
  meta: () => request<Meta>('/api/meta'),
  demoLogin: (user_id: string) => send<TokenOut>('POST', '/api/auth/demo-login', { user_id }),
  login: (email: string, password: string) => send<TokenOut>('POST', '/api/auth/login', { email, password }),
  me: () => request<Me>('/api/auth/me'),
  dashboard: () => request<Dashboard>('/api/dashboard'),
  questionnaire: () => request<Questionnaire>('/api/readiness/questionnaire'),
  readinessPreview: (answers: Record<string, number>) => send<Readiness>('POST', '/api/readiness/preview', { answers }),
  saveReadiness: (answers: Record<string, number>) => send<Readiness>('POST', '/api/readiness/assessments', { answers }),
  readinessHistory: () => request<(Readiness & { assessed_on: string })[]>('/api/readiness/assessments'),
  teams: () => request<Team[]>('/api/teams'),
  matrix: () => request<Matrix>('/api/use-cases/matrix'),
  useCase: (id: number) => request<UseCase>(`/api/use-cases/${id}`),
  createUseCase: (body: unknown) => send<UseCase>('POST', '/api/use-cases', body),
  transition: (id: number, to: string, reason?: string) => send<UseCase>('POST', `/api/use-cases/${id}/transition`, { to, reason: reason || null }),
  updateCheck: (id: number, status: string, note?: string) => send<UseCase>('PATCH', `/api/guardrail-checks/${id}`, { status, note: note || null }),
  heatmap: () => request<Heatmap>('/api/training/skills-gap'),
  paths: () => request<Path[]>('/api/training/paths'),
  enrollments: () => request<Enrollment[]>('/api/training/enrollments'),
  employees: () => request<Employee[]>('/api/training/employees'),
  trainingSummary: () => request<TrainingSummary>('/api/training/summary'),
  enroll: (employee_id: number, path_id: number) => send<unknown>('POST', '/api/training/enrollments', { employee_id, path_id }),
  completeModule: (id: number, module_key: string) => send<unknown>('POST', `/api/training/enrollments/${id}/complete-module`, { module_key }),
  prompts: (q = '') => request<Prompt[]>(`/api/prompts?${new URLSearchParams(q ? { q } : {})}`),
  prompt: (id: number) => request<Prompt>(`/api/prompts/${id}`),
  createPrompt: (body: unknown) => send<Prompt>('POST', '/api/prompts', body),
  addVersion: (id: number, body: string, changelog: string) => send<Prompt>('POST', `/api/prompts/${id}/versions`, { body, changelog }),
  rate: (id: number, stars: number) => send<Prompt>('POST', `/api/prompts/${id}/rate`, { stars }),
  render: (id: number, values: Record<string, string>) => send<{ version: number; text: string }>('POST', `/api/prompts/${id}/render`, { values }),
  adoption: () => request<Adoption>('/api/analytics/adoption'),
  chat: (message: string) => send<{ answer: string; provider: string; fallback: boolean }>('POST', '/api/assistant/chat', { message }),
  audit: () => request<AuditEvent[]>('/api/audit'),
  executiveBrief: (weeks = 12) => request<ExecutiveBrief>(`/api/analytics/executive-brief?weeks=${weeks}`),
  exportExecutiveBrief: async (format: 'json' | 'csv', weeks = 12) => {
    const headers: Record<string, string> = {}
    const t = token()
    if (t) headers.Authorization = `Bearer ${t}`
    let res: Response
    try {
      res = await fetch(`/api/analytics/executive-brief/export?${new URLSearchParams({ format, weeks: String(weeks) })}`, { headers })
    } catch {
      throw new ApiError(0, 'Cannot reach the API server. Is the backend running?')
    }
    if (!res.ok) {
      if (res.status === 401 && t) { sessionStorage.removeItem(TOKEN_KEY); window.dispatchEvent(new Event('auth-expired')) }
      let detail = ''
      try { detail = (await res.json()).detail ?? '' } catch { /* non-JSON */ }
      throw new ApiError(res.status, detail || `Export failed (${res.status})`)
    }
    const blob = await res.blob()
    const name = /filename="([^"]+)"/.exec(res.headers.get('Content-Disposition') ?? '')?.[1] ?? `enablement-brief.${format}`
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = name
    document.body.appendChild(link)
    link.click()
    link.remove()
    URL.revokeObjectURL(url)
  },
}
