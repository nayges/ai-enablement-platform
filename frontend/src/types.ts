export interface Persona { id: string; name: string; role: string; title: string }
export interface Meta { app: string; mode: 'demo' | 'production'; ai_provider: string; disclaimer: string; organizations: { id: string; name: string; industry: string; personas: Persona[] }[] }
export interface Me { id: string; name: string; role: string; email: string; title: string; org_id: string; org_name: string }
export interface Roi { annual_benefit: number; first_year_cost: number; first_year_net: number; roi_pct: number | null; payback_months: number | null }
export interface Check { id: number; policy_key: string; item_key: string; text: string; required_for: string; status: string; note: string }
export interface UseCase {
  id: number; title: string; description: string; status: string; impact: number; effort: number; risk_level: string
  team_id: number | null; team: string | null; annual_hours_saved: number; hourly_cost: number; implementation_cost: number
  annual_run_cost: number; roi: Roi; quadrant: string; priority_score: number; guardrails: { total: number; done: number; items: Check[] }
}
export interface Matrix { items: UseCase[]; quadrants: Record<string, number>; total_annual_benefit: number }
export interface Weekly { week_start: string; active_users: number; sessions: number; hours_saved: number; adoption_rate: number }
export interface Funnel { stage: string; count: number }
export interface Adoption {
  headcount: number; weekly: Weekly[]; funnel: Funnel[]; pilot_to_production_rate: number | null; total_hours_saved: number
  active_users_latest: number; active_users_change: number | null
  by_team: { team: string; headcount: number; sessions_4w: number; hours_saved_4w: number; active_users: number; adoption_rate: number }[]
}
export interface TrainingSummary { employees: number; enrollments: number; completed: number; completion_rate: number }
export interface Dashboard {
  organization: { id: string; name: string; industry: string; employees: number }
  readiness: { overall: number; level: string; dimension_scores: Record<string, number>; assessed_on: string } | null
  use_cases: { total: number; quadrants: Record<string, number>; total_annual_benefit: number; top: UseCase[] }
  training: TrainingSummary
  adoption: Pick<Adoption, 'active_users_latest' | 'active_users_change' | 'total_hours_saved' | 'pilot_to_production_rate' | 'funnel' | 'weekly' | 'headcount'>
}
export interface Questionnaire { version: string; scale: string[]; dimensions: { key: string; label: string; questions: { key: string; text: string }[] }[] }
export interface Readiness { id?: number; overall: number; level: string; dimension_scores: Record<string, number>; recommendations: { dimension: string; score: number; action: string }[]; assessed_on?: string }
export interface Heatmap { skills: { key: string; label: string }[]; rows: { team_id: number; team: string; employees: number; gaps: Record<string, number> }[]; org_average_gap: Record<string, number>; largest_gap: string | null }
export interface Path { id: number; title: string; description: string; target_roles: string[]; modules: { key: string; title: string; minutes: number }[]; skill_awards: Record<string, number>; total_minutes: number; enrolled: number; completed: number; completion_rate: number }
export interface Enrollment { id: number; employee_id: number; employee: string; path_id: number; path: string; status: string; completed_modules: string[]; total_modules: number; progress: number }
export interface Employee { id: number; name: string; team: string; job_role: string; total_gap: number }
export interface Prompt { id: number; slug: string; title: string; category: string; created_by: string | null; current_version: number; versions_count: number; rating_avg: number | null; rating_count: number; body: string; variables: string[]; versions?: { version: number; body: string; changelog: string; created_by: string | null }[] }
export interface Team { id: number; name: string; headcount: number }
export interface AuditEvent { id: number; actor_id: string | null; action: string; entity_type: string; entity_id: string; at: string; detail: Record<string, unknown> }
export interface BriefAction { priority: 'high' | 'medium'; area: string; action: string }
export interface ExecutiveBrief {
  organization: { id: string; name: string; industry: string; employees: number }
  generated_at: string; window_weeks: number
  readiness: { overall: number; level: string; assessed_on: string; dimension_scores: Record<string, number>; weakest_dimensions: { dimension: string; score: number }[] } | null
  portfolio: {
    total: number; by_status: Record<string, number>; total_annual_benefit: number
    blocked_for_pilot: { id: number; title: string; status: string; risk_level: string; blocker_count: number; gates: string[] }[]
    top_priorities: { id: number; title: string; status: string; risk_level: string; quadrant: string; priority_score: number; annual_benefit: number; roi_pct: number | null; open_blockers: number }[]
  }
  skills: { largest_gap: string | null; org_average_gap: Record<string, number>; training: TrainingSummary; teams_by_gap: { team: string; employees: number; average_gap: number }[] }
  adoption: { headcount: number; active_users_latest: number; active_users_change: number | null; latest_adoption_rate: number; total_hours_saved: number; pilot_to_production_rate: number | null; funnel: Funnel[] }
  recommended_actions: BriefAction[]
}
