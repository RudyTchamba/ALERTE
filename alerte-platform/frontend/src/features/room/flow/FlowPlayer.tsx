import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { ChevronLeft, ChevronRight, Clapperboard, Pause, Play, RotateCcw, SkipForward, X } from 'lucide-react'
import type { StreamEvent } from '@/api/sse'
import { Button } from '@/components/ui'
import { cn } from '@/lib/cn'
import { FlowDiagram } from './FlowDiagram'
import { seatVisuals, toSteps, type FlowStep, type StepKind } from './narrate'
import { StepIcon, TONE_BG, TONE_SOFT, TONE_TEXT, useCallout, useSay } from './present'

const SPEEDS = [0.5, 1, 2, 4]
const FILTERS: { key: string; kinds: StepKind[] | null }[] = [
  { key: 'all', kinds: null }, { key: 'decisions', kinds: ['decision', 'citation'] }, { key: 'messages', kinds: ['message', 'inject'] },
  { key: 'searches', kinds: ['search', 'legal'] }, { key: 'alerts', kinds: ['gap', 'error', 'human'] },
]
/** Hauteur d'un repère sur la frise : les moments forts dépassent. */
const TICK_H: Partial<Record<StepKind, string>> = { decision: 'h-5', gap: 'h-5', inject: 'h-4', error: 'h-4', human: 'h-4' }

/** Événement global pour lancer le récit guidé depuis ailleurs (écran de bilan). */
export const STORY_EVENT = 'alerte:story'
export function startStory() { window.dispatchEvent(new Event(STORY_EVENT)) }

/**
 * Moments clés du récit (16 au plus) : tous les événements, lacunes et appels à un humain ;
 * puis les décisions, les refusées d'abord, et au plus une par institution et par événement.
 */
const MAX_MOMENTS = 16
function keyMoments(steps: FlowStep[]): number[] {
  const base: number[] = []
  const decisions: { i: number; ko: boolean }[] = []
  const seen = new Set<string>()
  let inject = 0
  steps.forEach((st, i) => {
    if (st.kind === 'inject') { inject++; base.push(i) }
    else if (st.kind === 'gap' || st.kind === 'human' || (st.kind === 'message' && st.tone === 'danger')) base.push(i)
    else if (st.kind === 'decision') {
      const k = `${inject}:${st.params.seat}`
      if (!seen.has(k)) { seen.add(k); decisions.push({ i, ko: st.tone !== 'ok' }) }
    }
  })
  const room = Math.max(0, MAX_MOMENTS - Math.min(base.length, MAX_MOMENTS))
  const picked = [...decisions].sort((a, b) => Number(b.ko) - Number(a.ko) || a.i - b.i).slice(0, room).map((d) => d.i)
  const out = [...base.slice(0, MAX_MOMENTS), ...picked].sort((a, b) => a - b)
  return out.length ? out : steps.map((_, i) => i).slice(0, MAX_MOMENTS)
}

/** Décisions vérifiées / refusées par institution jusqu'à l'étape idx. */
function decisionCounts(steps: FlowStep[], idx: number) {
  const out: Record<string, { ok: number; ko: number }> = {}
  for (let i = 0; i <= idx && i < steps.length; i++) {
    const st = steps[i]
    if (st.kind !== 'decision') continue
    const seat = String(st.params.seat)
    out[seat] ??= { ok: 0, ko: 0 }
    if (st.tone === 'ok') out[seat].ok++; else out[seat].ko++
  }
  return out
}

export function FlowPlayer({ events, seats, live, title, autoplay = false, loop = false, heading, badge, onSeat, actions }: {
  /** Clic sur une institution du réseau (ouvre sa fiche). */
  onSeat?: (code: string) => void
  events: StreamEvent[]; seats: string[]; live: boolean; title: string
  /** Démarre la lecture dès l'affichage ; `loop` recommence à la fin (démonstration de l'accueil). */
  autoplay?: boolean; loop?: boolean; heading?: string; badge?: string
  /** Boutons ajoutés dans l'en-tête (plein écran…). */
  actions?: ReactNode
}) {
  const { t } = useTranslation()
  const say = useSay()
  const callout = useCallout()
  const steps = useMemo(() => toSteps(events), [events])
  // `cursor === null` : suivre la dernière étape (direct). Sinon : rejeu à la position choisie.
  const [cursor, setCursor] = useState<number | null>(autoplay ? 0 : null)
  const [playing, setPlaying] = useState(autoplay)
  const [speed, setSpeed] = useState(1)
  const [filter, setFilter] = useState('all')
  // Récit guidé : null = arrêté ; -1 = carte de titre ; 0..n-1 = moments clés ; n = carte de fin.
  const [story, setStory] = useState<number | null>(null)
  const moments = useMemo(() => keyMoments(steps), [steps])
  const last = steps.length - 1
  const inStory = story !== null
  const idx = inStory ? (story! < 0 ? -1 : story! >= moments.length ? last : moments[story!]) : cursor === null ? last : Math.min(cursor, last)
  const step = idx >= 0 ? steps[idx] : null
  const visuals = useMemo(() => seatVisuals(steps, idx), [steps, idx])
  const counts = useMemo(() => decisionCounts(steps, idx), [steps, idx])
  const listRef = useRef<HTMLOListElement>(null)

  useEffect(() => {
    if (!playing || cursor === null) return
    const id = window.setTimeout(() => {
      if (cursor < last) setCursor(cursor + 1)
      else if (loop) setCursor(0)
      else setPlaying(false)
    }, (cursor >= last && loop ? 4000 : 2400) / speed)
    return () => window.clearTimeout(id)
  }, [playing, cursor, last, speed, loop])

  // Avance du récit : la carte de titre reste 3 s, chaque moment ~5 s (selon la vitesse), la carte de fin attend.
  useEffect(() => {
    if (story === null || story >= moments.length) return
    const id = window.setTimeout(() => setStory((v) => (v === null ? v : v + 1)), (story < 0 ? 3200 : 5600) / speed)
    return () => window.clearTimeout(id)
  }, [story, moments.length, speed])
  useEffect(() => {
    const h = () => { if (steps.length) { setPlaying(false); setStory(-1) } }
    window.addEventListener(STORY_EVENT, h)
    return () => window.removeEventListener(STORY_EVENT, h)
  }, [steps.length])
  useEffect(() => {
    if (story === null) return
    const h = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setStory(null)
      else if (e.key === 'ArrowRight') setStory((v) => (v === null ? v : Math.min(moments.length, v + 1)))
      else if (e.key === 'ArrowLeft') setStory((v) => (v === null ? v : Math.max(-1, v - 1)))
    }
    window.addEventListener('keydown', h)
    return () => window.removeEventListener('keydown', h)
  }, [story, moments.length])
  const tell = () => { setPlaying(false); setStory(-1) }
  const stopStory = () => { setStory(null); setCursor(idx >= 0 ? idx : null) }

  // Garde l'étape courante visible dans le fil, sans faire défiler la page.
  useEffect(() => {
    const ol = listRef.current
    const li = ol?.querySelector<HTMLElement>('[aria-current="step"]')
    if (ol && li) { const top = li.offsetTop - ol.clientHeight / 2 + li.clientHeight / 2; if (typeof ol.scrollTo === "function") ol.scrollTo({ top, behavior: "smooth" }); else ol.scrollTop = top }
  }, [idx, filter])

  const go = (i: number) => { setStory(null); setPlaying(false); setCursor(Math.max(0, Math.min(last, i))) }
  const replay = () => { setCursor(0); setPlaying(true) }
  const togglePlay = () => {
    if (playing) { setPlaying(false); return }
    if (cursor === null || cursor >= last) setCursor(0)
    setPlaying(true)
  }
  const atEnd = cursor === null
  const kinds = FILTERS.find((f) => f.key === filter)?.kinds ?? null
  const shown = steps.map((st, i) => ({ st, i })).filter(({ st }) => !kinds || kinds.includes(st.kind))
  const countOf = (ks: StepKind[] | null) => (ks ? steps.filter((s) => ks.includes(s.kind)).length : steps.length)
  const pct = last > 0 ? (100 * Math.max(0, idx)) / last : steps.length ? 100 : 0
  const stat = Object.values(visuals).reduce<Record<string, number>>((m, v) => { m[v] = (m[v] ?? 0) + 1; return m }, {})

  return (
    <section aria-label={heading ?? t('room.flow.title')} className="panel mb-6 overflow-hidden">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line px-5 py-3">
        <h2 className="flex items-center gap-2.5 text-base font-bold">
          <span className={cn('live-dot', (live && atEnd) || playing ? 'is-live text-ok' : 'text-brand')} aria-hidden />{heading ?? t('room.flow.title')}
          {badge && <span className="rounded-md border border-warn px-1.5 py-0.5 text-xs font-semibold text-warn">{badge}</span>}
          <span className={cn('rounded-full px-2.5 py-0.5 text-[11px] font-bold', live && atEnd ? 'bg-oksoft text-ok' : 'bg-surface2 text-muted')}>{live && atEnd ? t('room.flow.modeLive') : t('room.flow.modeReplay')}</span>
        </h2>
        <div className="flex items-center gap-2">
          <p className="hidden text-xs text-muted 2xl:block">{live && atEnd ? t('room.flow.liveHint') : t('room.flow.replayHint')}</p>
          <button type="button" onClick={inStory ? stopStory : tell} disabled={!steps.length}
            className={cn('inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1 text-xs font-semibold transition-colors disabled:opacity-40', inStory ? 'bg-navy text-white' : 'border border-line bg-surface text-ink shadow-[var(--shadow)] hover:border-brand/50 hover:text-brand')}>
            {inStory ? <X className="h-3.5 w-3.5" aria-hidden /> : <Clapperboard className="h-3.5 w-3.5" aria-hidden />}{inStory ? t('room.story.stop') : t('room.story.tell')}
          </button>
          {actions}
        </div>
      </div>

      <div className="grid gap-0 xl:grid-cols-[minmax(0,1fr)_25rem]">
        <div className="relative overflow-hidden border-b border-line bg-[radial-gradient(ellipse_at_center,var(--surface)_0%,var(--surface-2)_75%)] xl:border-r xl:border-b-0">
          <div aria-hidden className="bg-dots absolute inset-0 opacity-60" />
          <div className="relative p-2 sm:p-4">
            <FlowDiagram seats={seats} step={step} visuals={visuals} counts={counts} title={title} callout={callout(step)} onSeat={onSeat} />
          </div>
          {inStory && story! < 0 && (
            <div className="absolute inset-0 z-[3] grid place-items-center bg-[color-mix(in_srgb,var(--navy)_88%,transparent)] p-6 text-center text-white backdrop-blur-sm">
              <div className="rise max-w-xl">
                <p className="mb-3 inline-flex items-center gap-2 text-xs font-bold tracking-[0.2em] text-[var(--accent)] uppercase"><Clapperboard className="h-4 w-4" aria-hidden />{t('room.story.eyebrow')}</p>
                <p className="text-3xl leading-tight font-extrabold sm:text-4xl">{title}</p>
                <p className="mt-4 text-white/75">{t('room.story.lead', { n: moments.length, seats: seats.length })}</p>
              </div>
            </div>
          )}
          {inStory && story! >= moments.length && (
            <div className="absolute inset-0 z-[3] grid place-items-center bg-[color-mix(in_srgb,var(--navy)_88%,transparent)] p-6 text-center text-white backdrop-blur-sm">
              <div className="rise max-w-xl">
                <p className="mb-3 text-xs font-bold tracking-[0.2em] text-[var(--accent)] uppercase">{t('room.story.end')}</p>
                <p className="text-2xl font-extrabold sm:text-3xl">{t('room.story.endLead', { d: steps.filter((x) => x.kind === 'decision').length, g: steps.filter((x) => x.kind === 'gap').length })}</p>
                <div className="mt-6 flex justify-center gap-2">
                  <button type="button" onClick={tell} className="inline-flex items-center gap-2 rounded-xl bg-white px-4 py-2 text-sm font-semibold text-ink hover:brightness-95"><RotateCcw className="h-4 w-4" aria-hidden />{t('room.story.again')}</button>
                  <button type="button" onClick={stopStory} className="rounded-xl bg-white/15 px-4 py-2 text-sm font-semibold text-white hover:bg-white/25">{t('room.story.stop')}</button>
                </div>
              </div>
            </div>
          )}
          {inStory && story! >= 0 && story! < moments.length && step && (
            <div className="absolute inset-x-3 bottom-3 z-[3] sm:inset-x-6 sm:bottom-5">
              <div key={story} className="rise mx-auto max-w-3xl overflow-hidden rounded-2xl bg-[color-mix(in_srgb,var(--navy)_92%,transparent)] text-white shadow-[var(--shadow-lg)] backdrop-blur">
                <div className="flex gap-1 px-4 pt-3" aria-hidden>
                  {moments.map((_, k) => <span key={k} className={cn('h-1 flex-1 rounded-full transition-colors', k < story! ? 'bg-white/70' : k === story ? 'bg-[var(--accent)]' : 'bg-white/20')} />)}
                </div>
                <div className="flex items-start gap-3 px-4 pt-3 pb-4">
                  <span className={cn('mt-0.5 grid h-9 w-9 shrink-0 place-items-center rounded-xl', TONE_BG[step.tone])}><StepIcon st={step} className="h-5 w-5 text-white" /></span>
                  <div className="min-w-0">
                    <p className="text-[11px] font-bold tracking-wider text-white/60 uppercase">{t('room.story.chapter', { i: story! + 1, n: moments.length })} · {t(`room.flow.kind.${step.kind}`)}{step.simTime ? ` · ${step.simTime}` : ''}</p>
                    <p aria-live="polite" className="mt-1 text-base leading-snug font-semibold sm:text-lg">{say(step)}</p>
                  </div>
                </div>
                <p className="border-t border-white/10 px-4 py-1.5 text-[11px] text-white/55">{t('room.story.keys')}</p>
              </div>
            </div>
          )}
          {!inStory && !live && atEnd && !playing && steps.length > 0 && (
            <div className="absolute inset-0 z-[2] grid place-items-center bg-[color-mix(in_srgb,var(--bg)_60%,transparent)] backdrop-blur-[3px]">
              <div className="rise flex flex-col items-center gap-3 text-center">
                <button type="button" onClick={replay} aria-label={t('room.flow.replay')} className="grid h-20 w-20 place-items-center rounded-full bg-brand text-brandfg shadow-[var(--shadow-lg)] transition-transform hover:scale-105 active:scale-95">
                  <Play className="ml-1 h-9 w-9" aria-hidden />
                </button>
                <p className="text-lg font-bold">{t('room.flow.replay')}</p>
                <p className="max-w-sm text-sm text-muted">{t('room.flow.replayLead', { n: steps.length })}</p>
                <button type="button" onClick={tell} className="mt-1 inline-flex items-center gap-1.5 rounded-xl border border-line bg-surface px-3.5 py-2 text-sm font-semibold shadow-[var(--shadow)] hover:border-brand/50 hover:text-brand"><Clapperboard className="h-4 w-4" aria-hidden />{t('room.story.tellLong', { n: moments.length })}</button>
              </div>
            </div>
          )}
          <ul className="relative mx-auto mb-3 flex w-fit flex-wrap justify-center gap-x-4 gap-y-1 rounded-full border border-line bg-surface/90 px-4 py-1.5 text-xs text-muted shadow-[var(--shadow)] backdrop-blur" aria-label={t('room.flow.legend')}>
            {([['thinking', 'bg-info'], ['verified', 'bg-ok'], ['refused', 'bg-danger'], ['waiting', 'bg-warn']] as const).map(([k, c]) => (
              <li key={k} className="flex items-center gap-1.5"><span className={cn('h-2.5 w-2.5 rounded-full', c)} aria-hidden />{t(`room.flow.seat.${k}`)}{stat[k] ? <strong className="text-ink tabular">{stat[k]}</strong> : null}</li>
            ))}
          </ul>
        </div>

        <div className="flex min-h-0 flex-col">
          {/* Ce qui se passe maintenant */}
          <div className="border-b border-line p-4" aria-live="polite">
            <div className="mb-2 flex items-center gap-2">
              {step && <span className={cn('inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-bold', TONE_SOFT[step.tone])}><StepIcon st={step} className="h-3.5 w-3.5" />{t(`room.flow.kind.${step.kind}`)}</span>}
              <span className="text-xs font-semibold text-muted">{t('room.flow.now')}</span>
              <span className="ml-auto flex items-center gap-1.5">
                {step?.simTime && <span className="rounded-lg bg-navy px-2 py-0.5 font-mono text-xs font-bold text-white tabular">{step.simTime}</span>}
                {steps.length > 0 && <span className="text-[11px] font-semibold text-muted tabular">{t('room.flow.stepOf', { i: idx + 1, n: steps.length })}</span>}
              </span>
            </div>
            {step ? <p key={step.seq} className="fade-in text-[15px] leading-snug font-semibold">{say(step)}</p> : <p className="text-sm text-muted">{t('room.flow.empty')}</p>}
          </div>

          {/* Commandes */}
          <div className="border-b border-line px-4 pt-3 pb-2" role="group" aria-label={t('room.flow.controls')}>
            <div className="flex items-center gap-1">
              <Button size="sm" variant="ghost" aria-label={t('room.flow.restart')} title={t('room.flow.restart')} disabled={!steps.length} onClick={replay}><RotateCcw className="h-4 w-4" aria-hidden /></Button>
              <Button size="sm" variant="ghost" aria-label={t('room.flow.prev')} title={t('room.flow.prev')} disabled={idx <= 0} onClick={() => go(idx - 1)}><ChevronLeft className="h-5 w-5" aria-hidden /></Button>
              <button type="button" aria-label={playing ? t('room.flow.pause') : t('room.flow.play')} disabled={!steps.length} onClick={togglePlay}
                className="grid h-11 w-11 place-items-center rounded-full bg-brand text-brandfg shadow-[var(--shadow-md)] transition-transform hover:scale-105 active:scale-95 disabled:opacity-40">
                {playing ? <Pause className="h-5 w-5" aria-hidden /> : <Play className="ml-0.5 h-5 w-5" aria-hidden />}
              </button>
              <Button size="sm" variant="ghost" aria-label={t('room.flow.next')} title={t('room.flow.next')} disabled={idx >= last} onClick={() => go(idx + 1)}><ChevronRight className="h-5 w-5" aria-hidden /></Button>
              <Button size="sm" variant="ghost" aria-label={t('room.flow.toEnd')} title={t('room.flow.toEnd')} disabled={atEnd} onClick={() => { setPlaying(false); setCursor(null) }}><SkipForward className="h-4 w-4" aria-hidden /></Button>
              <div role="radiogroup" aria-label={t('room.flow.speed')} className="ml-auto flex rounded-lg bg-surface2 p-0.5">
                {SPEEDS.map((v) => (
                  <button key={v} type="button" role="radio" aria-checked={speed === v} onClick={() => setSpeed(v)}
                    className={cn('rounded-md px-1.5 py-0.5 font-mono text-[11px] font-bold transition-colors', speed === v ? 'bg-surface text-brand shadow-[var(--shadow)]' : 'text-muted hover:text-ink')}>×{v}</button>
                ))}
              </div>
            </div>
            {/* Frise : un repère coloré par étape ; le curseur natif reste dessus (clavier, lecteurs d'écran). */}
            <div className="relative mt-3 h-7">
              <div className="absolute inset-x-0 top-1/2 h-1 -translate-y-1/2 rounded-full bg-surface2" />
              <div className="absolute top-1/2 left-0 h-1 -translate-y-1/2 rounded-full bg-brand/60 transition-[width] duration-300" style={{ width: `${pct}%` }} />
              {steps.map((st, i) => (
                <span key={st.seq} aria-hidden className={cn('absolute top-1/2 w-[3px] -translate-x-1/2 -translate-y-1/2 rounded-full transition-opacity', TICK_H[st.kind] ?? 'h-2.5', TONE_BG[st.tone], i > idx && 'opacity-35')}
                  style={{ left: `${last > 0 ? (100 * i) / last : 50}%` }} />
              ))}
              <span aria-hidden className="absolute top-1/2 h-4 w-4 -translate-x-1/2 -translate-y-1/2 rounded-full border-[3px] border-surface bg-brand shadow-[var(--shadow-md)] transition-[left] duration-300" style={{ left: `${pct}%` }} />
              <label className="sr-only" htmlFor="flow-scrub">{t('room.flow.position')}</label>
              <input id="flow-scrub" type="range" min={0} max={Math.max(0, last)} value={Math.max(0, idx)} disabled={steps.length < 2}
                onChange={(e) => go(Number(e.target.value))} className="absolute inset-0 h-full w-full cursor-pointer opacity-0" />
            </div>
            <div className="flex justify-between font-mono text-[10.5px] text-muted"><span>{steps[0]?.simTime ?? ''}</span><span>{steps[last]?.simTime ?? ''}</span></div>
          </div>

          {/* Filtres du fil */}
          <div className="flex gap-1 overflow-x-auto border-b border-line px-3 py-2" role="group" aria-label={t('room.flow.filter')}>
            {FILTERS.map((f) => {
              const n = countOf(f.kinds)
              return (
                <button key={f.key} type="button" aria-pressed={filter === f.key} onClick={() => setFilter(f.key)} disabled={n === 0 && f.key !== 'all'}
                  className={cn('inline-flex shrink-0 items-center gap-1 rounded-full px-2.5 py-1 text-xs font-semibold transition-colors disabled:opacity-40',
                    filter === f.key ? 'bg-ink text-surface' : 'text-muted hover:bg-surface2 hover:text-ink')}>
                  {t(`room.flow.filters.${f.key}`)}<span className={cn('tabular', filter === f.key ? 'opacity-70' : 'opacity-60')}>{n}</span>
                </button>
              )
            })}
          </div>

          {/* Le fil de l'histoire, groupé par heure simulée */}
          <ol ref={listRef} className="relative h-80 overflow-y-auto px-3 py-2 xl:h-[21rem]" aria-label={t('room.flow.story')}>
            {shown.length === 0 && <li className="py-8 text-center text-sm text-muted">{t('room.flow.empty')}</li>}
            {shown.map(({ st, i }, k) => {
              const prev = shown.slice(0, k).reverse().find((x) => x.st.simTime)?.st.simTime ?? null
              const head = st.simTime && st.simTime !== prev ? st.simTime : null
              return (
                <li key={st.seq} aria-current={i === idx ? 'step' : undefined}>
                  {head && <p className="sticky top-0 z-[1] -mx-3 mb-1 bg-surface/95 px-3 pt-2 pb-1 font-mono text-[11px] font-bold text-accent backdrop-blur">{head}</p>}
                  <button type="button" onClick={() => go(i)}
                    className={cn('group relative flex w-full gap-2.5 rounded-xl py-1.5 pr-2 pl-1.5 text-left text-[13px] transition-all',
                      i === idx ? 'bg-brandsoft/70 ring-1 ring-brand/30' : 'hover:bg-surface2', i > idx && 'opacity-50 hover:opacity-100')}>
                    <span className={cn('mt-0.5 grid h-6 w-6 shrink-0 place-items-center rounded-lg', TONE_SOFT[st.tone])}><StepIcon st={st} className={cn('h-3.5 w-3.5', TONE_TEXT[st.tone])} /></span>
                    <span className={cn('line-clamp-2 leading-snug', i === idx ? 'font-semibold text-ink' : 'text-ink')}>{say(st)}</span>
                  </button>
                </li>
              )
            })}
          </ol>
        </div>
      </div>
    </section>
  )
}
