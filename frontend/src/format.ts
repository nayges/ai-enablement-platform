export const money = (n: number) => n.toLocaleString('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 0 })
export const num = (n: number) => n.toLocaleString('en-US')
export const label = (s: string) => s.replace(/_/g, ' ').replace(/^./, (c) => c.toUpperCase())
export const STATUS_CLS: Record<string, string> = {
  intake: 'bg-slate-100 text-slate-700', evaluating: 'bg-amber-100 text-amber-800', pilot: 'bg-violet-100 text-violet-800',
  production: 'bg-emerald-100 text-emerald-800', rejected: 'bg-rose-100 text-rose-800',
}
export const RISK_CLS: Record<string, string> = { low: 'bg-emerald-100 text-emerald-800', medium: 'bg-amber-100 text-amber-800', high: 'bg-rose-100 text-rose-800' }
export const QUAD_COLORS: Record<string, string> = { quick_win: '#10b981', strategic_bet: '#6366f1', fill_in: '#f59e0b', deprioritize: '#94a3b8' }
