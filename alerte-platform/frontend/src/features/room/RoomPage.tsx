import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { Gavel, Maximize2, Megaphone, Minimize2, MessagesSquare, MonitorPlay, Pause, Play, Radio, ScrollText, SkipForward, Square, TriangleAlert, Zap, type LucideIcon } from 'lucide-react'
import { api } from '@/api/client'
import { keys } from '@/api/keys'
import { useApiMutation, useApiQuery } from '@/api/hooks'
import type { CommandKind } from '@/api/types'
import type { CommandResult, Exercise, InboxItem } from '@/api/loose'
import { NoAiBanner } from '@/app/AppShell'
import { useAuth } from '@/app/auth'
import { Badge, Button, ConfirmDialog, Dialog, Field, Input, Mono, QueryState, Select, StatusBadge, Textarea, useToast } from '@/components/ui'
import { errorMessage } from '@/lib/errors'
import { useQueryClient } from '@tanstack/react-query'
import { DecisionTraceDialog } from './DecisionTrace'
import { FlowPlayer, startStory } from './flow/FlowPlayer'
import { Debrief } from './Debrief'
import { RoomAlerts } from './RoomAlerts'
import { AudienceQR } from '@/features/present/AudienceQR'
import { PublicAlertPanel } from '@/features/citizen/PublicAlertPanel'
import { BoardPanel, SeatCards, SignalsPanel, Timeline } from './RoomPanels'
import { OutcomeBadge, VerifiedBadge } from './parts'
import type { DecisionItem } from './state'
import { useExerciseStream } from './useExerciseStream'

const ALLOWED: Record<string, string[]> = {
  pause: ['running'], resume: ['paused', 'interrupted'], step: ['running', 'paused'], stop: ['running', 'paused'], surprise: ['running', 'paused'], speed: ['running'],
}

export function RoomPage() {
  const { exerciseId = '' } = useParams()
  const q = useApiQuery<Exercise>(keys.exercise(exerciseId), `/exercises/${exerciseId}`, { refetchInterval: 5000 })
  return <QueryState q={q} what="(/exercises)">{(ex) => <RoomView ex={ex} />}</QueryState>
}

function RoomView({ ex }: { ex: Exercise }) {
  const { t } = useTranslation()
  const toast = useToast()
  const qc = useQueryClient()
  const { role } = useAuth()
  const { state, status, error, seed } = useExerciseStream(ex.id)
  const [trace, setTrace] = useState<DecisionItem | null>(null)
  const [seatOpen, setSeatOpen] = useState<string | null>(null)
  const [stopAsk, setStopAsk] = useState(false)
  const [surprise, setSurprise] = useState(false)
  const [qrSeat, setQrSeat] = useState<string | null>(null)
  const [warn, setWarn] = useState(false)
  const [extend, setExtend] = useState('')
  const exState = state.exerciseState ?? ex.state
  const flowRef = useRef<HTMLDivElement>(null)
  const [full, setFull] = useState(false)
  const toggleFull = () => {
    if (document.fullscreenElement) void document.exitFullscreen()
    else void flowRef.current?.requestFullscreen?.()
  }
  useEffect(() => {
    const h = () => setFull(!!document.fullscreenElement)
    document.addEventListener('fullscreenchange', h)
    return () => document.removeEventListener('fullscreenchange', h)
  }, [])
  const canControl = role === 'owner' || role === 'member'

  useEffect(() => { if (ex.seats) seed(ex.seats.map((s) => ({ code: s.code, controller: s.controller, human_name: s.human_name }))) }, [ex.seats, seed])
  useEffect(() => { if (state.exerciseState) void qc.invalidateQueries({ queryKey: keys.exercise(ex.id) }) }, [state.exerciseState, qc, ex.id])

  const cmd = useApiMutation((v: { kind: CommandKind; args?: Record<string, unknown> }) => api.post<CommandResult>(`/exercises/${ex.id}/commands`, v), {
    invalidate: [keys.exercise(ex.id)], onError: (e) => toast.push(errorMessage(e, t), 'danger'),
  })
  const seats = useMemo(() => Object.values(state.seats).sort((a, b) => a.code.localeCompare(b.code)), [state.seats])
  const cap = Number(ex.settings.max_llm_calls ?? 0)
  const used = Math.max(ex.llm_calls_used, state.llmCalls)
  const ok = (k: string) => ALLOWED[k]?.includes(exState) && canControl
  const live = status === 'open' ? 'ok' : status === 'ended' ? 'neutral' : status === 'error' ? 'danger' : 'warn'
  const hasAudit = role === 'owner' || role === 'member'

  const isLive = status === 'open' && ['running', 'paused'].includes(exState)
  const lastBySeat = new Map(state.decisions.map((d) => [d.seat, d]))
  const latest = [...lastBySeat.values()]
  const verified = latest.filter((d) => d.status === 'recorded' && d.author !== 'fallback').length
  const refused = latest.length - verified
  const budgetPct = cap ? Math.min(100, Math.round((used / cap) * 100)) : 0
  // pause due au plafond d'appels : la reprise sans extension remettrait aussitôt l'exercice en pause
  const budgetReached = exState === 'paused' && state.errors[state.errors.length - 1]?.component === 'budget'
  // Raccourcis : Espace = pause / reprise, F = plein écran (jamais pendant une saisie ou dans une fenêtre).
  useEffect(() => {
    const h = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement
      if (e.ctrlKey || e.metaKey || e.altKey || el.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT', 'BUTTON'].includes(el.tagName) || document.querySelector('[role="dialog"]')) return
      if (e.key === ' ') {
        if (ALLOWED.pause.includes(exState) && canControl) { e.preventDefault(); cmd.mutate({ kind: 'pause' }) }
        else if (ALLOWED.resume.includes(exState) && canControl && !budgetReached) { e.preventDefault(); cmd.mutate({ kind: 'resume' }) }
      } else if (e.key === 'f' || e.key === 'F') { e.preventDefault(); toggleFull() }
    }
    window.addEventListener('keydown', h)
    return () => window.removeEventListener('keydown', h)
  })

  return (
    <>
      <NoAiBanner aiMode={ex.ai_mode} />
      {/* Poste de commande : titre, horloge, budget, commandes */}
      <header className="panel rise mb-6 overflow-hidden">
        <div className="flex flex-wrap items-center gap-6 p-5 sm:p-6">
          <div className="min-w-0 flex-1">
            <p className="mb-2 flex flex-wrap items-center gap-2 text-sm">
              <span className="rounded-full bg-surface2 px-2.5 py-0.5 font-mono font-semibold">{ex.code}</span>
              <StatusBadge status={exState} />{ex.substate === 'waiting_human' && <Badge tone="warn">{t('room.waitingHuman')}</Badge>}
              {status !== 'ended' && <Badge tone={live}>{t(`room.stream.${status}`)}</Badge>}
            </p>
            <h1 className="text-2xl font-extrabold sm:text-[1.75rem]">{ex.title}</h1>
          </div>
          <dl className="flex items-center gap-4">
            <div className="flex items-center gap-3 rounded-2xl bg-navy px-5 py-3 text-white shadow-[var(--shadow-md)]">
              <span className={`live-dot ${isLive ? 'is-live text-[var(--accent)]' : 'text-white/40'}`} aria-hidden />
              <div><dt className="text-[11px] font-semibold text-white/60">{t('room.clock')}</dt>
                <dd className="font-mono text-2xl leading-tight font-bold tabular"><strong>{state.simTime ?? '—'}</strong></dd></div>
            </div>
            <div className="flex items-center gap-3">
              <Ring pct={budgetPct} danger={budgetPct > 85} />
              <div><dt className="text-[11px] font-semibold text-muted">{t('room.budget')}</dt>
                <dd className="text-sm"><strong className="font-mono text-lg tabular">{used}{cap ? `/${cap}` : ''}</strong> <span className="text-muted">{t('room.calls')}</span></dd></div>
            </div>
          </dl>
        </div>
        <div className="flex flex-wrap items-center gap-2 border-t border-line bg-surface2/50 px-5 py-3" role="group" aria-label={t('room.commands')}>
          <div className="inline-flex items-center gap-1 rounded-xl border border-line bg-surface p-1 shadow-[var(--shadow)]">
            <Button size="sm" variant="ghost" disabled={!ok('pause')} onClick={() => cmd.mutate({ kind: 'pause' })} icon={<Pause className="h-4 w-4" aria-hidden />}>{t('room.cmd.pause')}</Button>
            <Button size="sm" variant={ok('resume') ? 'primary' : 'ghost'} disabled={!ok('resume')} onClick={() => cmd.mutate(budgetReached && Number(extend) > 0 ? { kind: 'resume', args: { extend_budget: Number(extend) } } : { kind: 'resume' })} icon={<Play className="h-4 w-4" aria-hidden />}>{t('room.cmd.resume')}</Button>
            <Button size="sm" variant="ghost" disabled={!ok('step') || (exState === 'running' && ex.pace !== 'manual')} title={exState === 'running' && ex.pace !== 'manual' ? t('room.stepManualOnly') : undefined} onClick={() => cmd.mutate({ kind: 'step' })} icon={<SkipForward className="h-4 w-4" aria-hidden />}>{t('room.cmd.step')}</Button>
          </div>
          {budgetReached && ok('resume') && (
            <label className="flex items-center gap-1 text-xs text-muted" title={t('room.extendBudgetHint')}>{t('room.extendBudget')}
              <Input type="number" min={0} max={100000} className="!w-20 !min-h-8 !py-1" value={extend} onChange={(e) => setExtend(e.target.value)} />
            </label>
          )}
          <label className="sr-only" htmlFor="pace">{t('exercises.pace')}</label>
          <Select id="pace" className="!w-auto !min-h-9 !py-1" disabled={!ok('speed')} value={ex.pace} onChange={(e) => cmd.mutate({ kind: 'speed', args: { pace: e.target.value } })}>
            <option value="manual">{t('exercises.paces.manual')}</option><option value="auto">{t('exercises.paces.auto')}</option><option value="auto_delay">{t('exercises.paces.auto_delay')}</option>
          </Select>
          <Button size="sm" disabled={!ok('surprise')} onClick={() => setSurprise(true)} icon={<Zap className="h-4 w-4" aria-hidden />}>{t('room.cmd.surprise')}</Button>
          <Button size="sm" variant="danger" disabled={!ok('stop')} onClick={() => setStopAsk(true)} icon={<Square className="h-4 w-4" aria-hidden />}>{t('room.cmd.stop')}</Button>
          <span className="ml-auto flex flex-wrap items-center gap-2">
            {hasAudit && <Link to={`/audit/${ex.id}`} className="inline-flex items-center gap-1.5 rounded-[10px] px-3 py-1.5 text-sm hover:bg-surface hover:no-underline"><ScrollText className="h-4 w-4" aria-hidden />{t('nav.audit')}</Link>}
            <Link to={`/present/${ex.id}`} className="inline-flex items-center gap-1.5 rounded-[10px] px-3 py-1.5 text-sm hover:bg-surface hover:no-underline"><MonitorPlay className="h-4 w-4" aria-hidden />{t('room.present.open')}</Link>
            {canControl && <button type="button" onClick={() => setWarn(true)} className="inline-flex items-center gap-1.5 rounded-[10px] bg-accent px-3.5 py-1.5 text-sm font-semibold text-white shadow-[var(--shadow)] hover:brightness-110"><Megaphone className="h-4 w-4" aria-hidden />{t('room.alertPublic')}</button>}
          </span>
        </div>
        {error && status !== 'open' && <p role="status" className="border-t border-line px-5 py-2 text-xs text-muted">{error}</p>}
      </header>
      {state.errors.length > 0 && (
        <details role="alert" className="mb-4 rounded-xl border border-[color-mix(in_srgb,var(--danger)_30%,var(--border))] bg-dangersoft/50 px-4 py-2.5 text-sm">
          <summary className="cursor-pointer font-medium text-danger">{t('room.techErrors', { count: state.errors.length })}</summary>
          <div className="mt-2 flex flex-col gap-1">{state.errors.slice(-3).map((e) => <p key={e.seq}><Badge tone="danger">{e.component}</Badge> {e.message}</p>)}</div>
        </details>
      )}
      <RoomAlerts ex={ex} exState={exState} seats={seats} events={state.events} canControl={canControl}
        onShowQr={setQrSeat} onResume={() => cmd.mutate({ kind: 'resume' })}
        onGiveToAgent={(seat) => cmd.mutate({ kind: 'seat_switch', args: { seat, controller: 'agent', reason: 'facilitator' } }, { onSuccess: () => toast.push(t('room.seatSwitched')) })} />
      {/* Indicateurs */}
      {['completed', 'stopped'].includes(exState) && <Debrief state={state} stopped={exState === 'stopped'} onStory={() => { flowRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' }); startStory() }} />}
      <dl className="mb-6 grid grid-cols-2 gap-4 lg:grid-cols-4">
        <Kpi icon={Radio} tone="brand" label={t('room.summary.injects')} value={state.injects.length} />
        <Kpi icon={Gavel} tone="ok" label={t('room.summary.decisions')} value={latest.length}
          detail={latest.length > 0 && <span className="mt-2 flex h-1.5 overflow-hidden rounded-full bg-surface2" role="img" aria-label={`${verified} ${t('room.summary.verified')}, ${refused} ${t('room.summary.refused')}`}><span className="bg-ok" style={{ width: `${(100 * verified) / latest.length}%` }} /><span className="bg-danger" style={{ width: `${(100 * refused) / latest.length}%` }} /></span>}
          sub={<><span className="text-ok">{verified} {t('room.summary.verified')}</span> · <span className={refused ? 'text-danger' : ''}>{refused} {t('room.summary.refused')}</span></>} />
        <Kpi icon={MessagesSquare} tone="info" label={t('room.summary.messages')} value={state.board.length} />
        <Kpi icon={TriangleAlert} tone={state.signals.length ? 'danger' : 'neutral'} label={t('room.summary.signals')} value={state.signals.length} />
      </dl>
      <div ref={flowRef} className="relative [&:fullscreen]:overflow-auto [&:fullscreen]:bg-bg [&:fullscreen]:p-6">
        <FlowPlayer events={state.events} seats={seats.map((x) => x.code)} live={isLive} title={ex.title} onSeat={setSeatOpen}
          actions={<button type="button" onClick={toggleFull} className="hidden items-center gap-1.5 rounded-lg border border-line bg-surface px-2.5 py-1 text-xs font-semibold text-muted shadow-[var(--shadow)] hover:text-ink md:inline-flex">
                    {full ? <Minimize2 className="h-3.5 w-3.5" aria-hidden /> : <Maximize2 className="h-3.5 w-3.5" aria-hidden />}{full ? t('room.exitFull') : t('room.fullscreen')} <kbd>F</kbd>
                  </button>} />
      </div>
      <p className="-mt-4 mb-6 text-xs text-muted">{t('room.shortcuts')} <kbd>{t('room.spaceKey')}</kbd> {t('room.cmd.pause').toLocaleLowerCase()}/{t('room.cmd.resume').toLocaleLowerCase()} · <kbd>F</kbd> {t('room.fullscreen').toLocaleLowerCase()} · <kbd>Ctrl K</kbd> {t('palette.search').toLocaleLowerCase()}</p>
      <div className="mb-6 grid gap-6 lg:grid-cols-[21rem_minmax(0,1fr)]">
        <Timeline injects={state.injects} current={['completed', 'stopped'].includes(exState) ? null : state.currentInject} />
        <SeatCards seats={seats} decisions={state.decisions} onSeat={setSeatOpen} onDecision={setTrace} />
      </div>
      <div className="mb-6 grid gap-6 lg:grid-cols-[minmax(0,1.5fr)_minmax(0,1fr)]">
        <BoardPanel board={state.board} />
        <SignalsPanel signals={state.signals} canSeeAudit={hasAudit} />
      </div>
      <p className="sr-only-live" aria-live="polite" role="log">{state.announcements.slice(-1)[0] ?? ''}</p>
      <DecisionTraceDialog decision={trace} events={state.events} onClose={() => setTrace(null)} exerciseId={ex.id} />
      {seatOpen && <SeatDialog ex={ex} code={seatOpen} state={state.decisions} onTrace={(d) => { setSeatOpen(null); setTrace(d) }} onClose={() => setSeatOpen(null)} canControl={canControl} running={['running', 'paused'].includes(exState)} />}
      {warn && <PublicAlertPanel ex={ex} fixed onClose={() => setWarn(false)} />}
      {qrSeat && <AudienceQR ex={ex} initialSeat={qrSeat} fixed onClose={() => setQrSeat(null)} />}
      {surprise && <SurpriseDialog exId={ex.id} seats={seats.map((s) => s.code)} onClose={() => setSurprise(false)} />}
      <ConfirmDialog open={stopAsk} onClose={() => setStopAsk(false)} danger title={t('room.cmd.stop')} message={t('room.stopConfirm')} confirmLabel={t('room.cmd.stop')} onConfirm={() => { cmd.mutate({ kind: 'stop' }); setStopAsk(false) }} />
    </>
  )
}

function SurpriseDialog({ exId, seats, onClose }: { exId: string; seats: string[]; onClose: () => void }) {
  const { t } = useTranslation()
  const toast = useToast()
  const [v, setV] = useState({ title: '', body: '', fault_mode: 'none' })
  const [rec, setRec] = useState<string[]>([])
  const send = useApiMutation(() => api.post(`/exercises/${exId}/commands`, { kind: 'surprise', args: { ...v, recipients: rec } }), {
    invalidate: [keys.exercise(exId)], onSuccess: () => { toast.push(t('room.surpriseSent')); onClose() }, onError: (e) => toast.push(errorMessage(e, t), 'danger'),
  })
  return (
    <Dialog open onClose={onClose} title={t('room.cmd.surprise')} footer={<><Button onClick={onClose}>{t('common.cancel')}</Button><Button variant="primary" disabled={!v.title || !v.body || !rec.length} loading={send.isPending} onClick={() => send.mutate(undefined)}>{t('room.sendSurprise')}</Button></>}>
      <div className="flex flex-col gap-3">
        <Field label={t('scenarios.title_')} required><Input data-autofocus value={v.title} onChange={(e) => setV({ ...v, title: e.target.value })} /></Field>
        <Field label={t('scenarios.body')} required><Textarea value={v.body} onChange={(e) => setV({ ...v, body: e.target.value })} /></Field>
        <fieldset><legend className="mb-1 text-sm font-medium">{t('scenarios.recipients')}</legend>
          <div className="flex flex-wrap gap-3">{seats.map((s) => <label key={s} className="inline-flex items-center gap-1 text-sm"><input type="checkbox" className="h-4 w-4" checked={rec.includes(s)} onChange={(e) => setRec(e.target.checked ? [...rec, s] : rec.filter((x) => x !== s))} />{s}</label>)}</div>
        </fieldset>
        <p className="text-xs text-muted">{t('room.surpriseHint')}</p>
      </div>
    </Dialog>
  )
}

function SeatDialog({ ex, code, state, onTrace, onClose, canControl, running }: { ex: Exercise; code: string; state: DecisionItem[]; onTrace: (d: DecisionItem) => void; onClose: () => void; canControl: boolean; running: boolean }) {
  const { t } = useTranslation()
  const toast = useToast()
  const inbox = useApiQuery<InboxItem[]>(keys.ledger(ex.id, { inbox: code }), `/exercises/${ex.id}/inbox`, { query: { seat: code }, enabled: canControl })
  const [name, setName] = useState('')
  const switchCtl = useApiMutation((v: { controller: string; human_name?: string }) => api.post(`/exercises/${ex.id}/commands`, { kind: 'seat_switch', args: { seat: code, ...v } }), {
    invalidate: [keys.exercise(ex.id)], onSuccess: () => { toast.push(t('room.seatSwitched')); onClose() }, onError: (e) => toast.push(errorMessage(e, t), 'danger'),
  })
  const mine = state.filter((d) => d.seat === code)
  return (
    <Dialog open wide onClose={onClose} title={t('room.seatTitle', { seat: code })}>
      <section className="mb-4"><h3 className="mb-1 font-semibold">{t('room.decisions')}</h3>
        {mine.length === 0 ? <p className="text-sm text-muted">{t('room.noDecisionYet')}</p> : <ul className="flex flex-col gap-2">{mine.map((d) => (
          <li key={d.decisionId} className="rounded border border-line p-2 text-sm"><p className="flex flex-wrap items-center gap-1"><VerifiedBadge d={d} /><OutcomeBadge outcome={d.outcome} /><span className="text-xs text-muted">{d.simTime} · {t('room.round')} {d.round}</span></p><p>{d.action}</p><Button size="sm" onClick={() => onTrace(d)}>{t('room.showTrace')}</Button></li>
        ))}</ul>}
      </section>
      {canControl && <section className="mb-4"><h3 className="mb-1 font-semibold">{t('room.inbox')}</h3>
        <QueryState q={inbox} what="(/inbox)">{(items) => items.length === 0 ? <p className="text-sm text-muted">{t('room.emptyInbox')}</p> : <ul className="flex flex-col gap-1 text-sm">{items.map((i) => <li key={i.item_id} className="rounded border border-line p-2"><Badge tone="neutral">{i.source}</Badge> <strong>{String(i.title ?? '')}</strong> {String(i.body ?? i.text ?? '')}</li>)}</ul>}</QueryState>
      </section>}
      {canControl && running && (
        <section><h3 className="mb-1 font-semibold">{t('room.takeControl')}</h3>
          <p className="mb-2 text-xs text-muted">{t('room.takeControlHint')} <Mono>seat_switch</Mono></p>
          <div className="flex flex-wrap items-end gap-2">
            <Button onClick={() => switchCtl.mutate({ controller: 'agent' })}>{t('room.giveToAgent')}</Button>
            <Field label={t('exercises.humanName')} className="w-48"><Input value={name} onChange={(e) => setName(e.target.value)} /></Field>
            <Button variant="primary" disabled={!name.trim()} onClick={() => switchCtl.mutate({ controller: 'human', human_name: name })}>{t('room.giveToHuman')}</Button>
          </div>
        </section>
      )}
    </Dialog>
  )
}

const KPI_TONE = { brand: 'bg-brandsoft text-brand', ok: 'bg-oksoft text-ok', info: 'bg-infosoft text-info', danger: 'bg-dangersoft text-danger', neutral: 'bg-surface2 text-muted' } as const
function Kpi({ icon: Icon, tone, label, value, sub, detail }: { icon: LucideIcon; tone: keyof typeof KPI_TONE; label: string; value: number; sub?: ReactNode; detail?: ReactNode }) {
  return (
    <div className="panel rise flex items-start gap-4 p-4">
      <span aria-hidden className={`grid h-11 w-11 shrink-0 place-items-center rounded-xl ${KPI_TONE[tone]}`}><Icon className="h-5 w-5" /></span>
      <div className="min-w-0 flex-1">
        <dt className="text-xs font-semibold text-muted">{label}</dt>
        <dd><span className="text-2xl font-extrabold tabular">{value}</span>{sub && <span className="ml-2 text-xs">{sub}</span>}{detail}</dd>
      </div>
    </div>
  )
}

/** Anneau de progression (budget d'appels au modèle). */
function Ring({ pct, danger }: { pct: number; danger: boolean }) {
  const r = 18, c = 2 * Math.PI * r
  return (
    <svg viewBox="0 0 44 44" className="h-11 w-11 -rotate-90" aria-hidden>
      <circle cx="22" cy="22" r={r} fill="none" stroke="var(--border)" strokeWidth="5" />
      <circle cx="22" cy="22" r={r} fill="none" stroke={danger ? 'var(--danger)' : 'var(--brand)'} strokeWidth="5" strokeLinecap="round" strokeDasharray={`${(c * pct) / 100} ${c}`} className="transition-all duration-700" />
    </svg>
  )
}
