import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { api } from '@/api/client'
import { keys } from '@/api/keys'
import { useApiMutation, useApiQuery } from '@/api/hooks'
import type { Agent, Inject, Institution, SeatIn } from '@/api/types'
import type { CommandResult, Exercise, InviteResult, Readiness, ReadinessCheck } from '@/api/loose'
import { NoAiBanner } from '@/app/AppShell'
import { ArrowLeft, Bot, Check, CircleAlert, FileCode2, Plus, Radio, RefreshCw, Rocket, Trash2, TriangleAlert, User, Users, Workflow, X } from 'lucide-react'
import { Button, Input, OneTimeSecret, QueryState, Select, StatusBadge, useToast } from '@/components/ui'
import { ExerciseStepper, stageOf } from '@/components/ExerciseStepper'
import { AnalyseIllustration, HazardCover, PlayIllustration, hazardOf } from '@/components/illustrations'
import { errorMessage } from '@/lib/errors'

type SeatRow = { code: string; institution_id: string; agent_id: string; controller: 'agent' | 'human' | 'scripted'; human_name: string }

export function ExercisePage() {
  const { exerciseId = '' } = useParams()
  const q = useApiQuery<Exercise>(keys.exercise(exerciseId), `/exercises/${exerciseId}`)
  return (
    <QueryState q={q} what="(/exercises)">
      {(ex) => <ExerciseView ex={ex} />}
    </QueryState>
  )
}

function ExerciseView({ ex }: { ex: Exercise }) {
  const { t } = useTranslation()
  const toast = useToast()
  const navigate = useNavigate()
  const editable = ex.state === 'draft' || ex.state === 'ready'
  const insts = useApiQuery<Institution[]>(keys.institutions(undefined, false), '/institutions')
  const agents = useApiQuery<Agent[]>(keys.agents(false), '/agents')
  const injects = useApiQuery<Inject[]>(keys.injects(ex.scenario_id), `/scenarios/${ex.scenario_id}/injects`)
  const readiness = useApiQuery<Readiness>(keys.readiness(ex.id), editable ? `/exercises/${ex.id}/readiness` : null)
  const [rows, setRows] = useState<SeatRow[]>(() => (ex.seats ?? []).map((s) => ({ code: s.code, institution_id: s.institution_id, agent_id: s.agent_id ?? '', controller: s.controller as SeatRow['controller'], human_name: s.human_name ?? '' })))
  const [dirty, setDirty] = useState(false)
  const [invite, setInvite] = useState<InviteResult | null>(null)
  const refresh = [keys.exercise(ex.id), keys.readiness(ex.id), ['exercises']] as const

  const saveSeats = useApiMutation(() => api.put(`/exercises/${ex.id}/seats`, { seats: rows.map((r) => ({ code: r.code, institution_id: r.institution_id, agent_id: r.agent_id || null, controller: r.controller, human_name: r.controller === 'human' ? r.human_name || null : null }) satisfies SeatIn) }), {
    invalidate: refresh, onSuccess: () => { setDirty(false); toast.push(t('common.saved')) }, onError: (e) => toast.push(errorMessage(e, t), 'danger'),
  })
  const inviteM = useApiMutation((code: string) => api.post<InviteResult>(`/exercises/${ex.id}/seats/${encodeURIComponent(code)}/invite`, {}), { onSuccess: setInvite, onError: (e) => toast.push(errorMessage(e, t), 'danger') })
  const markReady = useApiMutation(() => api.post(`/exercises/${ex.id}/ready`), { invalidate: refresh, onSuccess: () => toast.push(t('exercises.markedReady')), onError: (e) => toast.push(errorMessage(e, t), 'danger') })
  const start = useApiMutation(() => api.post<CommandResult>(`/exercises/${ex.id}/commands`, { kind: 'start' }), {
    invalidate: refresh, onSuccess: () => navigate(`/room/${ex.id}`), onError: (e) => toast.push(errorMessage(e, t), 'danger'),
  })
  const del = useApiMutation(() => api.delete(`/exercises/${ex.id}`), { invalidate: [['exercises']], onSuccess: () => navigate('/studio/exercises'), onError: (e) => toast.push(errorMessage(e, t), 'danger') })

  const set = (i: number, patch: Partial<SeatRow>) => { setRows(rows.map((r, j) => (j === i ? { ...r, ...patch } : r))); setDirty(true) }
  const iname = (id: string) => insts.data?.find((x) => x.id === id)?.code ?? ''
  const addAllFromScenario = () => {
    const ids = [...new Set((injects.data ?? []).flatMap((i) => i.recipients))].filter((id) => !rows.some((r) => r.institution_id === id))
    const add = ids.map((id) => ({ code: iname(id) || id.slice(-6), institution_id: id, agent_id: agents.data?.find((a) => a.institution_id === id && !a.archived_at)?.id ?? '', controller: 'agent' as const, human_name: '' }))
    setRows([...rows, ...add]); setDirty(true)
  }
  const blocking = readiness.data?.blocking ?? []
  const warnings = readiness.data?.warnings ?? []

  const stage = stageOf(ex.state)
  const instOf = (id: string) => insts.data?.find((x) => x.id === id)
  const groups = groupChecks(warnings)

  return (
    <>
      <p className="mb-3 text-sm"><Link to="/studio/exercises" className="inline-flex items-center gap-1"><ArrowLeft className="h-4 w-4" aria-hidden />{t('exercises.cockpit.back')}</Link></p>
      <NoAiBanner aiMode={ex.ai_mode} />
      {/* En-tête illustré */}
      <header className="rise relative mb-6 overflow-hidden rounded-3xl shadow-[var(--shadow-md)]">
        <HazardCover wide hazard={hazardOf(ex.title)} className="absolute inset-0 h-full w-full" />
        <div aria-hidden className="absolute inset-0 bg-gradient-to-r from-black/65 via-black/50 to-black/30 sm:from-black/55 sm:via-black/25 sm:to-transparent" />
        <div className="relative flex flex-wrap items-end justify-between gap-4 p-6 text-white sm:p-8">
          <div className="min-w-0">
            <p className="mb-2 flex flex-wrap items-center gap-2 text-sm">
              <span className="rounded-full bg-white/20 px-2.5 py-0.5 font-mono font-semibold backdrop-blur">{ex.code}</span>
              <span className="rounded-full bg-white/90 px-0.5"><StatusBadge status={ex.state} /></span>
              <span className="text-white/80">{t(`exercises.modes.${ex.ai_mode}`, ex.ai_mode)} · {t('exercises.pace')}: {ex.pace}</span>
            </p>
            <h1 className="max-w-3xl text-2xl font-extrabold text-white sm:text-3xl">{ex.title}</h1>
          </div>
          <div className="flex gap-2">
            {!editable && <Link to={`/room/${ex.id}`} className="inline-flex items-center gap-2 rounded-xl bg-white px-4 py-2.5 text-sm font-semibold text-ink no-underline hover:no-underline"><Radio className="h-4 w-4" aria-hidden />{t('exercises.openRoom')}</Link>}
            {ex.state === 'draft' && <Button variant="danger" onClick={() => del.mutate(undefined)}>{t('common.delete')}</Button>}
          </div>
        </div>
      </header>
      <div className="panel rise mb-8 px-6 py-5" style={{ ['--d' as string]: '60ms' }}><ExerciseStepper stage={stage} /></div>

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_23rem]">
        <div className="flex min-w-0 flex-col gap-6">
          {/* Le scénario : une frise des événements */}
          <section aria-labelledby="sc-title" className="panel rise p-6" style={{ ['--d' as string]: '100ms' }}>
            <div className="mb-1 flex flex-wrap items-center justify-between gap-2">
              <h2 id="sc-title" className="flex items-center gap-2 text-lg font-bold"><Workflow className="h-5 w-5 text-brand" aria-hidden />{t('exercises.cockpit.scenarioTitle')}</h2>
              <Link to={`/studio/scenarios/${ex.scenario_id}`} className="text-sm">{t('exercises.cockpit.editScenario')} →</Link>
            </div>
            <p className="mb-4 text-sm text-muted">{t('exercises.cockpit.scenarioLead', { n: injects.data?.length ?? 0 })}</p>
            {(injects.data ?? []).length === 0 ? <p className="text-sm text-muted">{t('exercises.cockpit.noInjects')}</p> : (
              <ol className="relative ml-2 flex flex-col gap-4 border-l-2 border-line pl-6">
                {[...(injects.data ?? [])].sort((x, y) => x.seq - y.seq).map((i) => (
                  <li key={i.id} className="relative">
                    <span aria-hidden className="absolute top-1 -left-[1.95rem] grid h-4 w-4 place-items-center rounded-full border-2 border-accent bg-surface"><span className="h-1.5 w-1.5 rounded-full bg-accent" /></span>
                    <p className="flex flex-wrap items-baseline gap-x-3 gap-y-1"><span className="font-mono text-xs font-semibold text-accent">{i.sim_time}</span><span className="font-semibold">{i.title}</span></p>
                    <p className="mt-1 flex flex-wrap gap-1">{i.recipients.map((r) => <span key={r} className="rounded-md bg-surface2 px-1.5 py-0.5 font-mono text-xs font-semibold">{instOf(r)?.code ?? r.slice(-6)}</span>)}</p>
                  </li>
                ))}
              </ol>
            )}
          </section>

          {/* Autour de la table : une carte par siège */}
          <section id="seats" aria-labelledby="seats-title" className="panel rise p-6" style={{ ['--d' as string]: '140ms' }}>
            <div className="mb-1 flex flex-wrap items-center justify-between gap-2">
              <h2 id="seats-title" className="flex items-center gap-2 text-lg font-bold"><Users className="h-5 w-5 text-brand" aria-hidden />{t('exercises.cockpit.seatsTitle')} <span className="font-normal text-muted">({rows.length})</span></h2>
              {editable && <div className="flex flex-wrap gap-2"><Button size="sm" onClick={addAllFromScenario}>{t('exercises.addFromScenario')}</Button><Button size="sm" icon={<Plus className="h-4 w-4" aria-hidden />} onClick={() => { setRows([...rows, { code: '', institution_id: '', agent_id: '', controller: 'agent', human_name: '' }]); setDirty(true) }}>{t('exercises.addSeat')}</Button></div>}
            </div>
            <p className="mb-4 text-sm text-muted">{t('exercises.cockpit.seatsLead')}</p>
            {rows.length === 0 ? <p className="text-sm text-muted">{t('exercises.noSeats')}</p> : (
              <ul className="grid gap-3 sm:grid-cols-2">
                {rows.map((r, i) => {
                  const inst = instOf(r.institution_id)
                  return (
                    <li key={i} className="rounded-2xl border border-line bg-surface p-4 transition-shadow hover:shadow-[var(--shadow-md)]">
                      <div className="mb-3 flex items-start gap-3">
                        <span aria-hidden className={`grid h-11 w-11 shrink-0 place-items-center rounded-xl text-xs font-extrabold ${AVATAR[r.controller]}`}>{(r.code || '?').slice(0, 4)}</span>
                        <div className="min-w-0 flex-1">
                          <p className="truncate font-semibold">{inst?.name ?? t('exercises.cockpit.unknownInst')}</p>
                          <div className="mt-1 flex gap-2">
                            <Input aria-label={t('common.code')} disabled={!editable} value={r.code} onChange={(e) => set(i, { code: e.target.value })} className="!min-h-8 !w-24 !py-1 font-mono" />
                            <Select aria-label={t('geo.institution')} disabled={!editable} className="!min-h-8 !py-1" value={r.institution_id} onChange={(e) => set(i, { institution_id: e.target.value, agent_id: agents.data?.find((a) => a.institution_id === e.target.value && !a.archived_at)?.id ?? '' })}><option value="">—</option>{insts.data?.map((x) => <option key={x.id} value={x.id}>{x.code}</option>)}</Select>
                          </div>
                        </div>
                      </div>
                      <div role="group" aria-label={t('exercises.controller')} className="mb-3 grid grid-cols-3 rounded-xl bg-surface2 p-1 text-xs font-semibold">
                        {(['agent', 'human', 'scripted'] as const).map((c) => {
                          const Icon = CTRL_ICON[c]
                          return (
                            <button key={c} type="button" disabled={!editable} aria-pressed={r.controller === c} onClick={() => set(i, { controller: c })}
                              className={`flex items-center justify-center gap-1 rounded-lg px-2 py-1.5 transition-colors ${r.controller === c ? 'bg-surface text-ink shadow-[var(--shadow)]' : 'text-muted hover:text-ink'}`}>
                              <Icon className="h-3.5 w-3.5" aria-hidden />{t(`exercises.ctrl.${c}`)}
                            </button>
                          )
                        })}
                      </div>
                      {r.controller === 'human'
                        ? <Input aria-label={t('exercises.humanName')} placeholder={t('exercises.humanName')} disabled={!editable} value={r.human_name} onChange={(e) => set(i, { human_name: e.target.value })} className="!min-h-8 !py-1" />
                        : <Select aria-label={t('agents.title')} disabled={!editable} className="!min-h-8 !py-1" value={r.agent_id} onChange={(e) => set(i, { agent_id: e.target.value })}><option value="">— {t('agents.title')} —</option>{agents.data?.filter((a) => !a.archived_at).map((a) => <option key={a.id} value={a.id}>{a.code}</option>)}</Select>}
                      <div className="mt-3 flex justify-end gap-2">
                        {r.controller === 'human' && !dirty && !['completed', 'stopped', 'archived'].includes(ex.state) && <Button size="sm" onClick={() => inviteM.mutate(r.code)}>{t('exercises.seatLink')}</Button>}
                        {editable && <Button size="sm" variant="ghost" aria-label={`${t('common.delete')} ${r.code}`} onClick={() => { setRows(rows.filter((_, j) => j !== i)); setDirty(true) }} icon={<Trash2 className="h-4 w-4" aria-hidden />} />}
                      </div>
                    </li>
                  )
                })}
              </ul>
            )}
            {invite && <div className="mt-4"><OneTimeSecret value={`${window.location.origin}${invite.link}`} title={t('exercises.seatLinkFor', { seat: invite.seat, name: invite.human_name })}><span className="text-xs text-muted">{t('exercises.seatLinkHint')}</span></OneTimeSecret></div>}
            {editable && dirty && (
              <div className="fade-in sticky bottom-4 mt-4 flex items-center justify-between gap-3 rounded-2xl bg-navy px-4 py-3 text-white shadow-[var(--shadow-lg)]">
                <span className="text-sm font-medium">{t('exercises.cockpit.unsaved')}</span>
                <Button variant="primary" loading={saveSeats.isPending} onClick={() => saveSeats.mutate(undefined)}>{t('exercises.saveSeats')}</Button>
              </div>
            )}
          </section>
        </div>

        {/* Colonne de lancement : ce qui bloque, comment le corriger, puis lancer */}
        <aside className="flex flex-col gap-6 lg:sticky lg:top-36 lg:self-start">
          {editable ? (
            <section aria-labelledby="check-title" className="panel rise overflow-hidden" style={{ ['--d' as string]: '120ms' }}>
              <QueryState q={readiness} what="(/readiness)">
                {(r) => (
                  <div aria-live="polite">
                    <div className={`flex items-center gap-3 px-5 py-4 ${r.ok ? 'bg-oksoft' : 'bg-dangersoft'}`}>
                      <span className={`grid h-10 w-10 place-items-center rounded-full ${r.ok ? 'bg-ok' : 'bg-danger'} text-white`}>{r.ok ? <Check className="h-5 w-5" aria-hidden /> : <X className="h-5 w-5" aria-hidden />}</span>
                      <div>
                        <h2 id="check-title" className="text-sm font-semibold text-muted">{t('exercises.cockpit.checkTitle')}</h2>
                        <p className={`font-bold ${r.ok ? 'text-ok' : 'text-danger'}`}>{r.ok ? t('exercises.cockpit.allGood') : t('exercises.blocked', { n: blocking.length })}</p>
                      </div>
                      <Button size="sm" variant="ghost" className="ml-auto" aria-label={t('exercises.recheck')} onClick={() => void readiness.refetch()} icon={<RefreshCw className="h-4 w-4" aria-hidden />} />
                    </div>
                    <div className="flex flex-col gap-4 p-5">
                      {blocking.length > 0 && (
                        <div>
                          <p className="mb-2 text-xs font-semibold text-danger">{t('exercises.cockpit.blockedTitle')}</p>
                          <ul className="flex flex-col gap-2 text-sm">{blocking.map((c, i) => (
                            <li key={i} className="flex items-start gap-2 rounded-xl bg-dangersoft/60 p-3"><CircleAlert className="mt-0.5 h-4 w-4 shrink-0 text-danger" aria-hidden />
                              <span className="min-w-0 flex-1">{c.message}{c.subject ? ` (${c.subject})` : ''}</span>
                              {fixLink(c.code) && <Link to={fixLink(c.code)!} className="shrink-0 text-xs font-semibold">{t('exercises.cockpit.fix')} →</Link>}</li>
                          ))}</ul>
                        </div>
                      )}
                      {groups.length > 0 && (
                        <div>
                          <p className="mb-2 text-xs font-semibold text-warn">{t('exercises.cockpit.warnTitle')} · {t('exercises.nWarnings', { n: warnings.length })}</p>
                          <ul className="flex flex-col gap-2 text-sm">{groups.map((g) => (
                            <li key={g.code} className="rounded-xl border border-line p-3">
                              <p className="flex items-start gap-2"><TriangleAlert className="mt-0.5 h-4 w-4 shrink-0 text-warn" aria-hidden /><span className="line-clamp-3 min-w-0 flex-1" title={g.message}>{g.message}</span>
                                {fixLink(g.code) && <Link to={fixLink(g.code)!} className="shrink-0 text-xs font-semibold">{t('exercises.cockpit.fix')} →</Link>}</p>
                              {g.subjects.length > 0 && <p className="mt-2 flex flex-wrap gap-1 pl-6">{g.subjects.map((x) => <span key={x} className="rounded-md bg-surface2 px-1.5 py-0.5 font-mono text-xs">{x}</span>)}</p>}
                            </li>
                          ))}</ul>
                        </div>
                      )}
                      <div className="rounded-2xl bg-surface2 p-4 text-center">
                        <PlayIllustration className="mx-auto mb-2 h-20" />
                        <p className="font-bold">{t('exercises.cockpit.launchTitle')}</p>
                        <p className="mb-3 text-xs text-muted">{t('exercises.cockpit.launchLead')}</p>
                        <div className="flex flex-col gap-2">
                          {ex.state === 'draft' && <Button disabled={!r.ok || dirty} loading={markReady.isPending} onClick={() => markReady.mutate(undefined)}>{t('exercises.markReady')}</Button>}
                          <Button variant="primary" disabled={ex.state !== 'ready' || dirty} loading={start.isPending} onClick={() => start.mutate(undefined)} icon={<Rocket className="h-4 w-4" aria-hidden />}>{t('exercises.launch')}</Button>
                        </div>
                        {ex.state === 'draft' && <p className="mt-2 text-xs text-muted">{t('exercises.launchHint')}</p>}
                      </div>
                    </div>
                  </div>
                )}
              </QueryState>
            </section>
          ) : (
            <section className="panel rise p-6 text-center">
              {stage === 2 ? <PlayIllustration className="mx-auto mb-3 h-24" /> : <AnalyseIllustration className="mx-auto mb-3 h-24" />}
              <p className="mb-4 text-lg font-bold">{stage === 2 ? t('exercises.cockpit.liveTitle') : t('exercises.cockpit.doneTitle')}</p>
              <div className="flex flex-col gap-2">
                <Link to={`/room/${ex.id}`} className="rounded-xl bg-brand px-4 py-2.5 text-sm font-semibold text-brandfg no-underline hover:no-underline hover:brightness-110">{t('exercises.cockpit.openRoom')}</Link>
                {stage >= 3 && <Link to="/gaps" className="rounded-xl border border-line px-4 py-2.5 text-sm font-semibold no-underline hover:bg-surface2 hover:no-underline">{t('exercises.cockpit.seeGaps')}</Link>}
              </div>
            </section>
          )}
        </aside>
      </div>
    </>
  )
}

const AVATAR: Record<SeatRow['controller'], string> = { agent: 'bg-brandsoft text-brand', human: 'bg-accentsoft text-accent', scripted: 'bg-surface2 text-muted' }
const CTRL_ICON = { agent: Bot, human: User, scripted: FileCode2 } as const

/** Où corriger un point de vérification, d'après son code. */
function fixLink(code: string): string | null {
  if (code.startsWith('institution.') || code.startsWith('registry.') || code.startsWith('mandate')) return '/studio/countries'
  if (code.startsWith('kb.')) return '/studio/knowledge'
  if (code.startsWith('agent')) return '/studio/agents'
  if (code.startsWith('access') || code.startsWith('grant')) return '/studio/access'
  if (code.startsWith('scenario.inject') || code.startsWith('inject')) return null
  if (code.startsWith('seat.')) return '#seats'
  return null
}

/** Regroupe les avertissements identiques (« 9 institutions sans mandat » plutôt que 9 lignes). */
function groupChecks(checks: ReadinessCheck[]): { code: string; message: string; subjects: string[] }[] {
  const m = new Map<string, { code: string; message: string; subjects: string[] }>()
  for (const c of checks) {
    const g = m.get(c.code) ?? { code: c.code, message: c.message, subjects: [] }
    if (c.subject) g.subjects.push(c.subject)
    m.set(c.code, g)
  }
  return [...m.values()]
}
