import { useState, type ReactNode } from 'react'
import { ArticleRef } from '@/components/ArticleRef'
import { Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { ArrowRight, Hourglass } from 'lucide-react'
import { Badge, EmptyState, Select, useEnumLabel } from '@/components/ui'
import { cn } from '@/lib/cn'
import { BOARD_TYPES, OutcomeBadge, SIGNAL_TONE, VerifiedBadge } from './parts'
import type { BoardItem, DecisionItem, InjectItem, SeatLive, SignalItem } from './state'

function PanelTitle({ children, count }: { children: ReactNode; count?: number }) {
  return (
    <h2 className="mb-4 flex items-center gap-2 text-base font-bold">
      {children}
      {count !== undefined && <span className="rounded-full bg-surface2 px-2 py-0.5 text-xs font-semibold text-muted tabular">{count}</span>}
    </h2>
  )
}

/** Fil chronologique des événements (injects) : ligne verticale, point lumineux pour l'événement en cours. */
export function Timeline({ injects, current }: { injects: InjectItem[]; current: string | null }) {
  const { t } = useTranslation()
  return (
    <section aria-label={t('room.timeline')} className="panel p-5">
      <PanelTitle count={injects.length}>{t('room.timeline')}</PanelTitle>
      {injects.length === 0 ? <p className="text-sm text-muted">{t('room.noInjects')}</p> : (
        <ol className="flex flex-col">
          {injects.map((i) => {
            const isCur = i.ref === current
            return (
              <li key={i.ref} aria-current={isCur ? 'step' : undefined} className={cn('grid grid-cols-[4.5rem_minmax(0,1fr)] gap-3 rounded-xl px-2 py-2.5 text-sm', isCur ? 'bg-accentsoft' : 'hover:bg-surface2')}>
                <span className={cn('font-mono text-xs leading-5 font-semibold', isCur ? 'text-accent' : 'text-accent/80')}>{isCur && <span className="live-dot is-live mr-1" aria-hidden />}{i.simTime}</span>
                <div className="min-w-0">
                  <p className="font-semibold"><span className="sr-only">{i.simTime} — {i.title}</span><span aria-hidden>{i.title}</span>{isCur && <> <Badge tone="info">{t('room.current')}</Badge></>}</p>
                  {i.body && <p className="mt-0.5 line-clamp-2 text-xs text-muted">{i.body}</p>}
                  <p className="mt-1.5 flex flex-wrap gap-1">{i.recipients.length ? i.recipients.map((r) => <span key={r} className="rounded-md bg-surface2 px-1.5 py-0.5 font-mono text-[11px] font-semibold">{r}</span>) : '—'}</p>
                  {(i.surprise || (i.faultMode && i.faultMode !== 'none')) && (
                    <p className="mt-1 flex flex-wrap gap-1">
                      {i.surprise && <Badge tone="warn">{t('room.surprise')}</Badge>}
                      {i.faultMode && i.faultMode !== 'none' && <Badge tone="warn">{t('scenarios.fault')}: {i.faultMode}</Badge>}
                    </p>
                  )}
                </div>
              </li>
            )
          })}
        </ol>
      )}
    </section>
  )
}

function decisionTone(d: DecisionItem | undefined): 'ok' | 'danger' | 'warn' | 'none' {
  if (!d) return 'none'
  if (d.author === 'fallback') return 'warn'
  return d.status === 'recorded' ? 'ok' : 'danger'
}
const STRIPE = { ok: 'bg-ok', danger: 'bg-danger', warn: 'bg-warn', none: 'bg-line' }

/** Une carte par institution : qui la tient, sa dernière décision et la base légale citée (vérifiée ou refusée). */
export function SeatCards({ seats, decisions, onSeat, onDecision }: { seats: SeatLive[]; decisions: DecisionItem[]; onSeat: (code: string) => void; onDecision: (d: DecisionItem) => void }) {
  const { t } = useTranslation()
  return (
    <section aria-label={t('room.seats')} className="panel p-5">
      <PanelTitle count={seats.length}>{t('room.seats')}</PanelTitle>
      {seats.length === 0 ? <EmptyState title={t('room.noSeats')} /> : (
        <ul className="flex flex-col">
          {seats.map((s) => {
            const last = [...decisions].reverse().find((d) => d.seat === s.code)
            const tone = s.awaitingHuman ? 'warn' : decisionTone(last)
            return (
              <li key={s.code} className="grid grid-cols-[9rem_minmax(0,1fr)] gap-4 rounded-xl px-2 py-3 hover:bg-surface2/70">
                <div className="flex flex-col items-start gap-1">
                  <span className="flex items-center gap-2"><span className="relative grid h-9 w-9 place-items-center rounded-xl bg-brandsoft text-[10px] font-extrabold text-brand" aria-hidden>{s.code.slice(0, 4)}<span className={cn('absolute -right-0.5 -bottom-0.5 h-3 w-3 rounded-full border-2 border-surface', STRIPE[tone])} /></span>
                    <button type="button" className="font-semibold text-ink hover:text-brand hover:underline" onClick={() => onSeat(s.code)} aria-label={t('room.openSeat', { seat: s.code })}>{s.code}</button></span>
                  <span className="text-xs text-muted">{s.controller === 'human' ? `${t('exercises.ctrl.human')}${s.humanName ? ` · ${s.humanName}` : ''}` : s.controller ? t(`exercises.ctrl.${s.controller}`, s.controller) : '—'}</span>
                </div>
                <div className="min-w-0 text-sm">
                  {s.awaitingHuman && <p className="mb-1 flex items-center gap-1 font-medium text-warn"><Hourglass className="h-4 w-4" aria-hidden />{t('room.awaitingHuman')}</p>}
                  {last ? (
                    <>
                      <p className="line-clamp-2 text-[0.95rem] font-medium">{last.action}</p>
                      <p className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1">
                        <VerifiedBadge d={last} /><OutcomeBadge outcome={last.outcome} />
                        {last.legalBasis.length === 0 ? <span className="text-xs text-muted">{t('room.noCitation')}</span> : last.legalBasis.slice(0, 3).map((b, k) => {
                          const ok = b.check === 'pass' || b.pass === true
                          return <ArticleRef key={`${b.chunk_id}-${k}`} article={b.article || null} quote={b.quote} ok={ok} />
                        })}
                        <button type="button" className="ml-auto rounded-lg border border-line px-2 py-1 text-xs font-semibold text-brand hover:bg-brandsoft" onClick={() => onDecision(last)}>{t('room.showTrace')}</button>
                      </p>
                    </>
                  ) : <p className="text-muted">{t('room.noDecisionYet')}</p>}
                </div>
              </li>
            )
          })}
        </ul>
      )}
    </section>
  )
}

const BOARD_TONE: Record<string, 'warn' | 'danger' | 'info' | 'ok' | 'neutral'> = { OBJECTION: 'warn', GAP_FLAG: 'danger', REQUEST: 'info', DECISION: 'ok', INFO: 'neutral' }

/** Tableau de coordination : fil de messages entre institutions, filtrable par type et par tour. */
export function BoardPanel({ board }: { board: BoardItem[] }) {
  const { t } = useTranslation()
  const enumLabel = useEnumLabel()
  const [types, setTypes] = useState<Set<string>>(new Set(BOARD_TYPES))
  const [round, setRound] = useState('')
  const rounds = [...new Set(board.map((b) => b.round).filter((r): r is number => r !== null))].sort()
  const shown = board.filter((b) => types.has(b.type) && (!round || String(b.round) === round))
  return (
    <section aria-label={t('room.board')} className="panel p-5">
      <PanelTitle count={board.length}>{t('room.board')}</PanelTitle>
      <div className="mb-3 flex flex-wrap items-end gap-2">
        <fieldset className="flex flex-wrap gap-1.5 text-xs"><legend className="sr-only">{t('room.filterTypes')}</legend>
          {BOARD_TYPES.map((ty) => (
            <label key={ty} className={cn('inline-flex cursor-pointer items-center gap-1 rounded-full border px-2 py-0.5 font-semibold', types.has(ty) ? 'border-line bg-surface text-ink' : 'border-transparent text-muted line-through')}>
              <input type="checkbox" className="h-3.5 w-3.5 accent-[var(--brand)]" checked={types.has(ty)} onChange={(e) => { const n = new Set(types); if (e.target.checked) n.add(ty); else n.delete(ty); setTypes(n) }} />{enumLabel(ty)}
            </label>
          ))}
        </fieldset>
        <label className="text-xs text-muted">{t('room.round')} <Select className="!inline-block !w-auto !min-h-7 !py-0" value={round} onChange={(e) => setRound(e.target.value)}><option value="">{t('common.all')}</option>{rounds.map((r) => <option key={r} value={r}>{r}</option>)}</Select></label>
      </div>
      {shown.length === 0 ? <p className="text-sm text-muted">{t('room.noMessages')}</p> : (
        <ul className="flex max-h-[32rem] flex-col overflow-y-auto pr-1">
          {shown.map((b) => (
            <li key={b.msgId} className="mb-2 rounded-xl bg-surface2/70 p-3 text-sm">
              <p className="flex flex-wrap items-center gap-1.5 font-mono text-xs">
                <span className="text-ink">{b.from}</span><ArrowRight className="h-3 w-3 text-muted" aria-label={t('room.to')} /><span className="text-ink">{b.to}</span>
                <Badge tone={BOARD_TONE[b.type] ?? 'neutral'}>{enumLabel(b.type)}</Badge>
                {b.round !== null && <span className="text-muted">· {t('room.round')} {b.round}</span>}
                {b.replyStatus && <Badge tone="neutral">{enumLabel(b.replyStatus)}</Badge>}
              </p>
              <p className="mt-1">{b.body}</p>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}

/** Signaux du moteur de coordination : indices de lacunes, pas encore des constats. */
export function SignalsPanel({ signals, canSeeAudit }: { signals: SignalItem[]; canSeeAudit: boolean }) {
  const { t } = useTranslation()
  return (
    <section aria-label={t('room.signals')} className="panel p-5">
      <PanelTitle count={signals.length}>{t('room.signals')}</PanelTitle>
      <p className="mb-3 text-xs text-muted">{t('room.signalsHint')}</p>
      {signals.length === 0 ? <p className="text-sm text-muted">{canSeeAudit ? t('room.noSignals') : t('room.signalsHidden')}</p> : (
        <ul className="flex flex-col gap-1.5">
          {signals.map((s) => (
            <li key={s.seq} className="mb-2 flex flex-wrap items-center gap-1.5 rounded-xl bg-surface2/70 p-2.5 text-sm">
              <Badge tone={SIGNAL_TONE[s.signal] ?? 'neutral'}>{t(`room.signalNames.${s.signal}`, s.signal)}</Badge>
              {s.scripted && <Badge tone="warn">{t('common.noAiShort')}</Badge>}
              {s.actionCode && <code className="text-xs">{s.actionCode}</code>} {s.injectRef && <span className="text-xs text-muted">({s.injectRef})</span>}
              {s.gapId && <Link to={`/gaps/${s.gapId}`} className="ml-auto text-xs">{t('room.openGap')}</Link>}
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
