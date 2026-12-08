import { useState, type ComponentType, type ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { ArrowRight, BellOff, BellRing, Clock, MonitorPlay, Users } from 'lucide-react'
import { keys } from '@/api/keys'
import { useApiQuery, useExercises } from '@/api/hooks'
import type { Exercise, PublicAlerts, Ready } from '@/api/loose'
import type { Gap } from '@/api/types'
import { useAuth } from '@/app/auth'
import { useSetup } from '@/app/useSetup'
import { Badge, QueryState, StatusBadge } from '@/components/ui'
import { ExerciseStepper, STAGES, StageBar, stageOf } from '@/components/ExerciseStepper'
import { AnalyseIllustration, EmptyIllustration, HazardCover, HeroIllustration, PlayIllustration, PrepareIllustration, hazardOf } from '@/components/illustrations'
import { cn } from '@/lib/cn'
import { fmtDateTime } from '@/lib/format'
import { ApiError } from '@/api/client'
import { humanDelay } from '@/features/citizen/siren'

export function exercisePath(e: Pick<Exercise, 'id' | 'state'>): string {
  return ['running', 'paused', 'interrupted', 'completed', 'stopped', 'archived'].includes(e.state) ? `/room/${e.id}` : `/studio/exercises/${e.id}`
}

const byRecent = (a: Exercise, b: Exercise) => (b.started_at ?? '').localeCompare(a.started_at ?? '') || b.code.localeCompare(a.code)

function AiModeBadge({ mode }: { mode: string }) {
  const { t } = useTranslation()
  return mode === 'ai' ? <Badge tone="info">IA</Badge> : <Badge tone="warn">{mode === 'cassette' ? t('common.replayShort', 'REPLAY') : t('common.noAiShort')}</Badge>
}

type GapStats = { total: number; pending: number }
export function gapStats(gaps: Gap[] | undefined): Map<string, GapStats> {
  const m = new Map<string, GapStats>()
  for (const g of gaps ?? []) {
    if (g.validation_status === 'rejected') continue
    const s = m.get(g.exercise_id) ?? { total: 0, pending: 0 }
    s.total += 1
    if (g.validation_status === 'proposed') s.pending += 1
    m.set(g.exercise_id, s)
  }
  return m
}

/** Où mène l'action principale d'un exercice, selon son avancement. */
function nextPath(e: Exercise, stage: number): string {
  if (stage <= 1) return `/studio/exercises/${e.id}`
  if (stage === 2) return `/room/${e.id}`
  if (stage === 3) return '/gaps'
  return '/reports'
}

/* ---------- Bandeau d'accueil ---------- */
function Hero() {
  const { t } = useTranslation()
  const { workspace } = useAuth()
  return (
    <section aria-labelledby="hero-title" className="rise relative mb-8 overflow-hidden rounded-3xl border border-line bg-surface shadow-[var(--shadow)]">
      <div aria-hidden className="bg-dots absolute inset-0 opacity-60 [mask-image:linear-gradient(90deg,transparent,black_60%)]" />
      <div className="relative grid items-center gap-6 p-6 sm:p-10 lg:grid-cols-[minmax(0,1.1fr)_minmax(0,1fr)]">
        <div>
          <p className="mb-3 inline-flex items-center gap-2 rounded-full bg-accentsoft px-3 py-1 text-xs font-semibold text-accent">
            <span className="live-dot is-live" aria-hidden />{t('home.hello')}{workspace ? ` · ${workspace.name}` : ''}
          </p>
          <h1 id="hero-title" className="max-w-xl text-3xl leading-tight font-extrabold sm:text-[2.6rem]">{t('home.dash.title')}</h1>
          <p className="mt-4 max-w-xl text-base text-muted sm:text-lg">{t('home.dash.lead')}</p>
          <div className="mt-7 flex flex-wrap gap-3">
            <Link to="/studio/exercises?new=1" className="inline-flex min-h-11 items-center gap-2 rounded-xl bg-brand px-5 font-semibold text-brandfg no-underline shadow-[var(--shadow-md)] hover:no-underline hover:brightness-110">
              {t('nav.newExercise')}<ArrowRight className="h-4 w-4" aria-hidden />
            </Link>
            <Link to="/present" className="inline-flex min-h-11 items-center gap-2 rounded-xl border border-line bg-surface px-5 font-semibold text-ink no-underline hover:bg-surface2 hover:no-underline">
              <MonitorPlay className="h-4 w-4" aria-hidden />{t('room.present.open')}
            </Link>
          </div>
        </div>
        <HeroIllustration className="mx-auto hidden w-full max-w-md lg:block" />
      </div>
    </section>
  )
}

/* ---------- Reprendre : l'exercice qui demande une action maintenant ---------- */
function ContinueCard({ ex, stats }: { ex: Exercise; stats: GapStats | undefined }) {
  const { t } = useTranslation()
  const stage = stageOf(ex.state, stats?.pending, stats?.total)
  return (
    <section aria-labelledby="continue-title" className="rise mb-10" style={{ ['--d' as string]: '80ms' }}>
      <h2 id="continue-title" className="mb-3 text-lg font-bold">{t('home.dash.continue')}</h2>
      <div className="panel grid overflow-hidden md:grid-cols-[18rem_minmax(0,1fr)]">
        <div className="relative min-h-36">
          <HazardCover hazard={hazardOf(ex.title)} className="absolute inset-0 h-full w-full" />
          <span className="absolute top-3 left-3 rounded-full bg-black/35 px-2.5 py-1 font-mono text-xs font-semibold text-white backdrop-blur">{ex.code}</span>
        </div>
        <div className="flex flex-col gap-5 p-6">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div className="min-w-0">
              <p className="text-xl font-bold">{ex.title}</p>
              <p className="mt-1 flex flex-wrap items-center gap-3 text-sm text-muted">
                <StatusBadge status={ex.state} /><AiModeBadge mode={ex.ai_mode} />
                {ex.seats && <span className="inline-flex items-center gap-1"><Users className="h-4 w-4" aria-hidden />{t('home.dash.seats', { n: ex.seats.length })}</span>}
                {stats && stats.total > 0 && <span>{t('home.dash.gaps', { n: stats.total })} · {t('home.dash.toReview', { n: stats.pending })}</span>}
              </p>
            </div>
            <Link to={nextPath(ex, stage)} className="inline-flex items-center gap-2 rounded-xl bg-brand px-4 py-2.5 text-sm font-semibold text-brandfg no-underline shadow-[var(--shadow)] hover:no-underline hover:brightness-110">
              {t(`home.dash.continueCta.${STAGES[stage]}`)}<ArrowRight className="h-4 w-4" aria-hidden />
            </Link>
          </div>
          <ExerciseStepper stage={stage} />
        </div>
      </div>
    </section>
  )
}

/* ---------- Comment ça marche : trois étapes illustrées et cliquables ---------- */
function HowItWorks() {
  const { t } = useTranslation()
  const { next } = useSetup()
  const steps: { k: 'prepare' | 'play' | 'analyze'; to: string; art: ComponentType<{ className?: string }> }[] = [
    { k: 'prepare', to: next?.to ?? '/studio/countries', art: PrepareIllustration },
    { k: 'play', to: '/room', art: PlayIllustration },
    { k: 'analyze', to: '/gaps', art: AnalyseIllustration },
  ]
  return (
    <section aria-labelledby="how-title" className="mb-10">
      <h2 id="how-title" className="mb-3 text-lg font-bold">{t('home.dash.how')}</h2>
      <ol className="grid gap-4 md:grid-cols-3">
        {steps.map(({ k, to, art: Art }, i) => (
          <li key={k} className="rise" style={{ ['--d' as string]: `${120 + i * 70}ms` }}>
            <Link to={to} className="panel group flex h-full flex-col gap-3 p-5 text-ink no-underline hover:no-underline">
              <Art className="h-28 w-full" />
              <p className="flex items-center gap-2 text-base font-bold"><span className="grid h-6 w-6 place-items-center rounded-full bg-brand text-xs text-brandfg">{i + 1}</span>{t(`nav.${k}`)}</p>
              <p className="text-sm text-muted">{t(`home.how.${k}`)}</p>
              {k === 'prepare' && next && <p className="rounded-lg bg-accentsoft px-3 py-2 text-xs font-medium text-accent">{t('journey.setup.nowTitle')} : {t(`journey.setup.steps.${next.id}.action`)}</p>}
              <span className="mt-auto inline-flex items-center gap-1 text-sm font-semibold text-brand">{t(`home.dash.stepCta.${k}`)}<ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" aria-hidden /></span>
            </Link>
          </li>
        ))}
      </ol>
    </section>
  )
}

/* ---------- Galerie d'exercices, filtrable ---------- */
type Filter = 'all' | 'live' | 'ready' | 'done'
const IN_FILTER: Record<Filter, (s: string) => boolean> = {
  all: () => true,
  live: (s) => ['running', 'paused', 'interrupted'].includes(s),
  ready: (s) => ['draft', 'ready'].includes(s),
  done: (s) => ['completed', 'stopped', 'archived'].includes(s),
}

export function ExerciseCard({ e, stats, i, bare = false }: { e: Exercise; stats: GapStats | undefined; i: number; bare?: boolean }) {
  const Tag = bare ? 'div' : 'li'
  const { t } = useTranslation()
  const live = ['running', 'paused'].includes(e.state)
  return (
    <Tag className="rise h-full" style={{ ['--d' as string]: `${Math.min(i, 8) * 40}ms` }}>
      <Link to={exercisePath(e)} className="panel group flex h-full flex-col overflow-hidden text-ink no-underline hover:no-underline">
        <div className="relative h-24">
          <HazardCover hazard={hazardOf(e.title)} className="absolute inset-0 h-full w-full transition-transform duration-500 group-hover:scale-105" />
          <span className="absolute top-2.5 left-2.5 rounded-full bg-black/35 px-2 py-0.5 font-mono text-xs font-semibold text-white backdrop-blur">{e.code}</span>
          {live && <span className="absolute top-2.5 right-2.5 inline-flex items-center gap-1.5 rounded-full bg-white/90 px-2 py-0.5 text-xs font-bold text-ok"><span className="live-dot is-live" aria-hidden />LIVE</span>}
        </div>
        <div className="flex flex-1 flex-col gap-3 p-4">
          <p className="line-clamp-2 font-semibold group-hover:text-brand">{e.title}</p>
          <StageBar stage={stageOf(e.state, stats?.pending, stats?.total)} />
          <p className="mt-auto flex items-center justify-between gap-2 text-xs text-muted">
            <span className="flex items-center gap-1.5"><StatusBadge status={e.state} /><AiModeBadge mode={e.ai_mode} /></span>
            <span>{stats && stats.total > 0 ? t('home.dash.gaps', { n: stats.total }) : fmtDateTime(e.started_at)}</span>
          </p>
        </div>
      </Link>
    </Tag>
  )
}

function Gallery({ rows, stats }: { rows: Exercise[]; stats: Map<string, GapStats> }) {
  const { t } = useTranslation()
  const [f, setF] = useState<Filter>('all')
  const shown = [...rows].sort(byRecent).filter((e) => IN_FILTER[f](e.state))
  return (
    <section aria-labelledby="gallery-title" className="mb-10">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <h2 id="gallery-title" className="text-lg font-bold">{t('home.dash.gallery')} <span className="font-normal text-muted">({rows.length})</span></h2>
        <div role="group" aria-label={t('common.filter')} className="inline-flex rounded-xl border border-line bg-surface p-1 shadow-[var(--shadow)]">
          {(Object.keys(IN_FILTER) as Filter[]).map((k) => (
            <button key={k} type="button" aria-pressed={f === k} onClick={() => setF(k)}
              className={cn('rounded-lg px-3 py-1.5 text-sm font-semibold transition-colors', f === k ? 'bg-brand text-brandfg' : 'text-muted hover:text-ink')}>
              {t(`home.dash.filter.${k}`)} <span className="opacity-70">{rows.filter((e) => IN_FILTER[k](e.state)).length}</span>
            </button>
          ))}
        </div>
      </div>
      {shown.length === 0
        ? <div className="panel flex flex-col items-center gap-2 p-10 text-center text-muted"><EmptyIllustration className="h-20" /><p>{t('home.dash.none')}</p></div>
        : <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">{shown.slice(0, 12).map((e, i) => <ExerciseCard key={e.id} e={e} stats={stats.get(e.id)} i={i} />)}</ul>}
    </section>
  )
}

/* ---------- Bilan d'un exercice terminé : alerte à la population et pires lacunes ---------- */
export function LastExercise({ ex }: { ex: Exercise }) {
  const { t } = useTranslation()
  const alerts = useApiQuery<PublicAlerts>(['public-alerts', ex.id], `/exercises/${ex.id}/public-alerts`)
  const gaps = useApiQuery<Gap[]>(keys.gaps({}), '/gaps')
  const mine = (gaps.data ?? []).filter((g) => g.exercise_id === ex.id && g.validation_status !== 'rejected')
  const top = [...mine].sort((a, b) => b.severity - a.severity).slice(0, 3)
  const a = alerts.data
  const delay = a?.first_alert?.delay_minutes
  const verdict = a?.verdict
  const bad = verdict === 'silent' || (verdict === 'alerted' && delay != null && delay > 60)
  const VIcon = verdict === 'silent' ? BellOff : verdict === 'alerted' ? BellRing : Clock
  const SEV: Record<number, string> = { 3: 'bg-dangersoft text-danger', 2: 'bg-warnsoft text-warn', 1: 'bg-infosoft text-info' }
  return (
    <section aria-labelledby="last-title" className="mb-10">
      <h2 id="last-title" className="mb-3 text-lg font-bold">{t('home.last.eyebrow')} · <span className="text-muted">{ex.code}</span></h2>
      <div className="grid gap-4 md:grid-cols-[minmax(0,1fr)_minmax(0,1.5fr)]">
        <div className={cn('panel flex items-start gap-4 p-5', bad && 'border-[color-mix(in_srgb,var(--danger)_35%,var(--border))]')}>
          <span aria-hidden className={cn('grid h-12 w-12 shrink-0 place-items-center rounded-2xl', bad ? 'bg-dangersoft text-danger' : 'bg-oksoft text-ok')}><VIcon className="h-6 w-6" /></span>
          <div className="min-w-0">
            <p className="eyebrow mb-1">{t('home.last.alertTitle')}</p>
            {alerts.isPending ? <p className="text-muted">…</p> : !a ? <p className="text-muted">—</p> : (
              <>
                <p className={cn('text-2xl leading-tight font-extrabold', bad ? 'text-danger' : 'text-ink')}>
                  {verdict === 'alerted' ? (delay != null ? humanDelay(delay, t) : t('home.last.alerted')) : t(`home.last.verdict.${verdict}`)}
                </p>
                <p className="mt-1 text-sm text-muted">
                  {verdict === 'alerted' ? t('home.last.alertedBy', { who: a.first_alert?.institution ?? '—' }) : t(`home.last.verdictHint.${verdict}`)}
                </p>
                {a.alerts.some((x) => x.status === 'blocked') && <p className="mt-1 text-sm font-medium text-warn">{t('home.last.blocked', { n: a.alerts.filter((x) => x.status === 'blocked').length })}</p>}
              </>
            )}
          </div>
        </div>
        <div className="panel p-5">
          <div className="mb-2 flex items-baseline justify-between gap-2">
            <p className="eyebrow">{t('home.last.gapsTitle', { n: mine.length })}</p>
            <Link to="/gaps" className="text-sm">{t('home.last.seeGaps')} →</Link>
          </div>
          {gaps.isPending ? <p className="text-muted">…</p> : top.length === 0 ? <p className="text-sm text-muted">{t('home.last.noGaps')}</p> : (
            <ul className="flex flex-col gap-2">
              {top.map((g) => (
                <li key={g.id} className="flex items-start gap-3 text-sm">
                  <span className={cn('mt-px shrink-0 rounded-md px-1.5 py-0.5 font-mono text-xs font-bold', SEV[g.severity] ?? 'bg-surface2 text-muted')}>{g.code}</span>
                  <span className="min-w-0">{g.title}</span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </section>
  )
}

/** État du système en une ligne ; le détail s'ouvre au besoin. */
function ProviderStatus() {
  const { t } = useTranslation()
  const q = useApiQuery<Ready>(keys.ready, '/ready')
  let summary: ReactNode
  let rows: ReactNode = null
  if (q.isPending) summary = <Badge tone="neutral">{t('home.checking')}</Badge>
  else if (q.isError) {
    const e = q.error
    summary = <Badge tone="danger">{e instanceof ApiError && e.status === 503 ? t('home.notReady') : t('home.unreachable')}</Badge>
  } else {
    const checks = Object.entries(q.data.checks)
    const down = checks.filter(([, v]) => v.ok === false).length
    const embedder = (q.data.checks.knowledge as { embedder?: { configured?: boolean } } | undefined)?.embedder
    summary = <Badge tone={down ? 'danger' : 'ok'}>{down ? `${down} ${t('home.down')}` : t('home.up')}</Badge>
    rows = (
      <ul className="mt-3 grid gap-2 text-sm sm:grid-cols-2 lg:grid-cols-4">
        {checks.map(([k, v]) => (
          <li key={k} className="flex items-center justify-between gap-2 rounded-lg bg-surface2 px-3 py-2">
            <span>{t(`home.checks.${k}`, k)}</span>
            <Badge tone={v.ok === false ? 'danger' : 'ok'}>{v.ok === false ? t('home.down') : t('home.up')}</Badge>
          </li>
        ))}
        {embedder && (
          <li className="flex items-center justify-between gap-2 rounded-lg bg-surface2 px-3 py-2">
            <span>{embedder.configured ? t('home.checks.hybrid') : t('home.checks.lexical')}</span>
            <Badge tone={embedder.configured ? 'ok' : 'warn'}>{embedder.configured ? t('home.up') : t('home.down')}</Badge>
          </li>
        )}
      </ul>
    )
  }
  return (
    <details className="panel mb-6 px-5 py-3 text-sm">
      <summary className="flex cursor-pointer items-center gap-2 font-medium"><span id="sys-title">{t('home.system')}</span>{summary}</summary>
      {rows}
    </details>
  )
}

export function HomePage() {
  const { t } = useTranslation()
  const { workspace } = useAuth()
  const q = useExercises<Exercise>()
  const gaps = useApiQuery<Gap[]>(keys.gaps({}), '/gaps')
  const stats = gapStats(gaps.data)
  const sorted = [...(q.data ?? [])].sort(byRecent)
  // L'exercice qui demande une action : en cours, sinon prêt à lancer, sinon en préparation, sinon le dernier joué.
  const featured = sorted.find((e) => IN_FILTER.live(e.state)) ?? sorted.find((e) => e.state === 'ready') ?? sorted.find((e) => e.state === 'draft') ?? sorted.find((e) => e.started_at)
  const lastDone = sorted.find((e) => IN_FILTER.done(e.state))
  return (
    <>
      <p className="sr-only">{t('home.title', { name: workspace?.name ?? '' })}</p>
      <Hero />
      {featured && <ContinueCard ex={featured} stats={stats.get(featured.id)} />}
      <HowItWorks />
      {lastDone && <LastExercise ex={lastDone} />}
      <QueryState q={q} what="(/exercises)">{(rows) => <Gallery rows={rows} stats={stats} />}</QueryState>
      <ProviderStatus />
    </>
  )
}
