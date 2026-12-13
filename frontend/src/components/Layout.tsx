import { useEffect, useState, type ReactNode } from 'react'
import { NavLink, useLocation } from 'react-router-dom'
import { useApp } from '../state'

const NAV = [
  { to: '/', label: 'Overview', id: 'overview', end: true, icon: 'M3 13h8V3H3v10zm0 8h8v-6H3v6zm10 0h8V11h-8v10zm0-18v6h8V3h-8z' },
  { to: '/readiness', label: 'Readiness', id: 'readiness', icon: 'M12 2l9 5v10l-9 5-9-5V7l9-5zm0 4.3L7 9v6l5 2.8 5-2.8V9l-5-2.7z' },
  { to: '/use-cases', label: 'Use cases', id: 'use-cases', icon: 'M4 4h7v7H4V4zm9 0h7v7h-7V4zM4 13h7v7H4v-7zm9 0h7v7h-7v-7z' },
  { to: '/training', label: 'Skills & training', id: 'training', icon: 'M12 3L1 9l11 6 9-4.9V17h2V9L12 3zM5 13.2v4L12 21l7-3.8v-4L12 17l-7-3.8z' },
  { to: '/prompts', label: 'Prompt library', id: 'prompts', icon: 'M6 2h9l5 5v15H6V2zm8 1.5V8h4.5L14 3.5zM8 12h8v2H8v-2zm0 4h8v2H8v-2z' },
  { to: '/adoption', label: 'Adoption analytics', id: 'adoption', icon: 'M3 20h18v2H3v-2zm2-8h3v6H5v-6zm5-5h3v11h-3V7zm5 3h3v8h-3v-8z' },
  { to: '/assistant', label: 'AI assistant', id: 'assistant', icon: 'M4 4h16v12H7l-3 3V4zm4 5v2h2V9H8zm4 0v2h2V9h-2z' },
]

export function ThemeToggle() {
  const { theme, setTheme } = useApp()
  const next = theme === 'dark' ? 'light' : 'dark'
  return (
    <button type="button" data-testid="theme-toggle" aria-label={`Switch to ${next} mode`} aria-pressed={theme === 'dark'}
      onClick={() => setTheme(next)} className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-700 hover:bg-slate-50">
      {theme === 'dark' ? 'Light' : 'Dark'}
    </button>
  )
}

function Sidebar({ onNavigate }: { onNavigate?: () => void }) {
  const { meta, me } = useApp()
  return (
    <div className="flex h-full flex-col gap-5 bg-slate-900 py-5 text-slate-200">
      <div className="flex items-center gap-2 px-5 font-semibold text-white">
        <img src="/favicon.svg" alt="" className="h-7 w-7" />
        <span className="leading-tight">AI Enablement<br />Platform</span>
      </div>
      <nav aria-label="Main" className="flex flex-1 flex-col gap-0.5 px-2">
        {NAV.map((n) => (
          <NavLink key={n.to} to={n.to} end={n.end} onClick={onNavigate} data-testid={`nav-${n.id}`}
            className={({ isActive }) => `flex items-center gap-3 rounded-lg px-3 py-2 text-sm ${isActive ? 'bg-indigo-600 font-medium text-white' : 'text-slate-300 hover:bg-slate-800 hover:text-white'}`}>
            <svg viewBox="0 0 24 24" className="h-5 w-5" fill="currentColor" aria-hidden><path d={n.icon} /></svg>{n.label}
          </NavLink>
        ))}
      </nav>
      <div className="space-y-1 px-5 text-xs text-slate-400">
        <div>Org: <span data-testid="org-name" className="font-medium text-slate-200">{me?.org_name ?? '—'}</span></div>
        <div>Signed in: <span data-testid="whoami" className="font-medium text-slate-200">{me ? `${me.name} (${me.role})` : '—'}</span></div>
        <div>AI provider: {meta?.ai_provider ?? '…'}</div>
      </div>
    </div>
  )
}

export function Layout({ children }: { children: ReactNode }) {
  const { meta, metaError, signOut } = useApp()
  const [open, setOpen] = useState(false)
  const loc = useLocation()
  useEffect(() => setOpen(false), [loc.pathname])
  return (
    <div className="flex min-h-screen text-slate-800">
      <aside className="hidden w-60 shrink-0 bg-slate-900 lg:block"><div className="sticky top-0 h-screen overflow-y-auto"><Sidebar /></div></aside>
      {open && (
        <div className="fixed inset-0 z-40 lg:hidden" role="dialog" aria-modal="true" aria-label="Navigation">
          <button className="absolute inset-0 bg-slate-900/60" aria-label="Close menu" onClick={() => setOpen(false)} />
          <div className="absolute inset-y-0 left-0 w-72 max-w-[85%] shadow-xl"><Sidebar onNavigate={() => setOpen(false)} /></div>
        </div>
      )}
      <div className="min-w-0 flex-1 overflow-x-clip">
        <header className="sticky top-0 z-30 flex items-center gap-3 border-b border-slate-200 bg-white/90 px-4 py-2.5 backdrop-blur sm:px-6">
          <button className="rounded-lg p-2 text-slate-700 hover:bg-slate-100 lg:hidden" aria-label="Open menu" data-testid="menu-button" onClick={() => setOpen(true)}>
            <svg viewBox="0 0 24 24" className="h-6 w-6" fill="currentColor" aria-hidden><path d="M3 6h18v2H3V6zm0 5h18v2H3v-2zm0 5h18v2H3v-2z" /></svg>
          </button>
          <span className="truncate font-semibold text-slate-900 lg:hidden">AI Enablement</span>
          <div className="ml-auto flex items-center gap-2">
            {meta && <span className={`badge hidden sm:inline-block ${meta.mode === 'demo' ? 'bg-amber-100 text-amber-800' : 'bg-emerald-100 text-emerald-800'}`}>{meta.mode === 'demo' ? 'Demo mode' : 'Production'}</span>}
            <ThemeToggle />
            <button className="btn-secondary px-3 py-1.5" data-testid="sign-out" onClick={signOut}>Sign out</button>
          </div>
        </header>
        {meta?.mode === 'demo' && (
          <div data-testid="demo-banner" className="border-b border-amber-200 bg-amber-50 px-4 py-2 text-center text-xs text-amber-900 sm:text-sm">
            <strong>Demo mode</strong> — every organization, person and number is <strong>synthetic</strong>. The assistant uses a deterministic mock provider unless configured.
          </div>
        )}
        {metaError && <div role="alert" className="bg-rose-50 px-4 py-2 text-center text-sm text-rose-800">API unavailable: {metaError}</div>}
        <main className="mx-auto max-w-7xl space-y-6 px-4 py-6 sm:px-6 sm:py-8">{children}</main>
        <footer className="border-t border-slate-200 px-4 py-6 text-center text-xs text-slate-500">{meta?.disclaimer}</footer>
      </div>
    </div>
  )
}
