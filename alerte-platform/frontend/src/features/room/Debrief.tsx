import { Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { ArrowRight, Clapperboard, FileText, Flag, Gavel, Landmark, MessagesSquare, SearchCheck, TriangleAlert } from 'lucide-react'
import { cn } from '@/lib/cn'
import type { RoomState } from './state'

/** Bilan de fin d'exercice : ce qu'il faut retenir en un regard, et la suite logique (lacunes, rapport, récit). */
export function Debrief({ state, stopped, onStory }: { state: RoomState; stopped: boolean; onStory: () => void }) {
  const { t } = useTranslation()
  const decisions = state.decisions
  const verified = decisions.filter((d) => d.status === 'recorded' && d.author !== 'fallback').length
  const refused = decisions.length - verified
  const pct = decisions.length ? Math.round((100 * verified) / decisions.length) : 0
  // Institution la plus sollicitée : événements reçus + messages + décisions.
  const load: Record<string, number> = {}
  const bump = (c: string | null | undefined) => { if (c) load[c] = (load[c] ?? 0) + 1 }
  state.injects.forEach((i) => i.recipients.forEach(bump))
  state.board.forEach((b) => { bump(b.from); bump(b.to) })
  decisions.forEach((d) => bump(d.seat))
  const busiest = Object.entries(load).filter(([c]) => state.seats[c]).sort((a, b) => b[1] - a[1])[0]
  const silent = Object.keys(state.seats).filter((c) => !decisions.some((d) => d.seat === c))
  const span = [state.injects[0]?.simTime, state.simTime].filter(Boolean)

  const stats = [
    { icon: Flag, label: t('room.debrief.events'), value: state.injects.length, tone: 'text-brand bg-brandsoft' },
    { icon: Gavel, label: t('room.debrief.decisions'), value: decisions.length, tone: 'text-ok bg-oksoft', sub: t('room.debrief.verifiedPct', { pct }) },
    { icon: MessagesSquare, label: t('room.debrief.messages'), value: state.board.length, tone: 'text-info bg-infosoft' },
    { icon: TriangleAlert, label: t('room.debrief.signals'), value: state.signals.length, tone: state.signals.length ? 'text-danger bg-dangersoft' : 'text-muted bg-surface2' },
  ]
  return (
    <section aria-labelledby="debrief-title" className="rise mb-6 overflow-hidden rounded-3xl border border-line bg-surface shadow-[var(--shadow-md)]">
      <div className="relative overflow-hidden bg-gradient-to-br from-[var(--navy)] to-[#1d2f63] px-6 py-6 text-white sm:px-8">
        <div aria-hidden className="absolute -top-16 -right-10 h-56 w-56 rounded-full bg-white/5" />
        <div aria-hidden className="absolute -right-24 bottom-[-6rem] h-64 w-64 rounded-full bg-[var(--accent)]/15" />
        <p className="relative mb-1 text-xs font-bold tracking-[0.18em] text-[var(--accent)] uppercase">{stopped ? t('room.debrief.eyebrowStopped') : t('room.debrief.eyebrow')}</p>
        <h2 id="debrief-title" className="relative text-2xl font-extrabold text-white sm:text-3xl">{t('room.debrief.title')}</h2>
        {span.length > 0 && <p className="relative mt-1 font-mono text-sm text-white/70">{span.join(' → ')}</p>}
      </div>
      <div className="grid gap-6 p-6 sm:p-8 lg:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)]">
        <div>
          <dl className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            {stats.map(({ icon: Icon, label, value, tone, sub }, k) => (
              <div key={label} className="rise rounded-2xl border border-line p-4" style={{ ['--d' as string]: `${k * 70}ms` }}>
                <span className={cn('mb-3 grid h-9 w-9 place-items-center rounded-xl', tone)}><Icon className="h-5 w-5" aria-hidden /></span>
                <dd className="text-3xl font-extrabold tabular">{value}</dd>
                <dt className="text-xs font-medium text-muted">{label}</dt>
                {sub && <p className="mt-1 text-[11px] font-semibold text-ok">{sub}</p>}
              </div>
            ))}
          </dl>
          {decisions.length > 0 && (
            <div className="mt-4">
              <div className="flex h-2.5 overflow-hidden rounded-full bg-surface2" role="img" aria-label={`${verified} ${t('room.summary.verified')}, ${refused} ${t('room.summary.refused')}`}>
                <span className="bg-ok transition-[width] duration-700" style={{ width: `${pct}%` }} /><span className="bg-danger" style={{ width: `${100 - pct}%` }} />
              </div>
              <p className="mt-1.5 flex justify-between text-xs"><span className="font-semibold text-ok">{verified} {t('room.summary.verified')}</span><span className={cn('font-semibold', refused ? 'text-danger' : 'text-muted')}>{refused} {t('room.summary.refused')}</span></p>
            </div>
          )}
        </div>
        <div className="flex flex-col gap-3">
          {busiest && (
            <div className="flex items-center gap-3 rounded-2xl bg-surface2/70 p-4">
              <span className="grid h-11 w-11 shrink-0 place-items-center rounded-xl bg-brand text-brandfg"><Landmark className="h-5 w-5" aria-hidden /></span>
              <p className="text-sm"><span className="block text-xs text-muted">{t('room.debrief.busiest')}</span><strong className="text-base">{busiest[0]}</strong> <span className="text-muted">· {t('room.debrief.busiestN', { n: busiest[1] })}</span></p>
            </div>
          )}
          {silent.length > 0 && (
            <p className="rounded-2xl bg-warnsoft/70 p-4 text-sm"><span className="mb-0.5 block text-xs font-semibold text-warn">{t('room.debrief.silent')}</span>{silent.join(' · ')}</p>
          )}
          <div className="mt-auto flex flex-wrap gap-2 pt-1">
            <Link to="/gaps" className="inline-flex items-center gap-1.5 rounded-xl bg-brand px-4 py-2.5 text-sm font-semibold text-brandfg no-underline shadow-[var(--shadow)] hover:no-underline hover:brightness-110"><SearchCheck className="h-4 w-4" aria-hidden />{t('room.debrief.gaps')}<ArrowRight className="h-4 w-4" aria-hidden /></Link>
            <button type="button" onClick={onStory} className="inline-flex items-center gap-1.5 rounded-xl border border-line px-3.5 py-2.5 text-sm font-semibold hover:border-brand/50 hover:text-brand"><Clapperboard className="h-4 w-4" aria-hidden />{t('room.story.tell')}</button>
            <Link to="/reports" className="inline-flex items-center gap-1.5 rounded-xl border border-line px-3.5 py-2.5 text-sm font-semibold text-ink no-underline hover:border-brand/50 hover:text-brand hover:no-underline"><FileText className="h-4 w-4" aria-hidden />{t('room.debrief.report')}</Link>
          </div>
        </div>
      </div>
    </section>
  )
}
