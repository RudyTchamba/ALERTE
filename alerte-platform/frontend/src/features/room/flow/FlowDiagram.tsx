import { createElement, type ComponentType } from 'react'
import { useTranslation } from 'react-i18next'
import { BookOpenText, Landmark, MessagesSquare, Radio, Scale, SearchCheck } from 'lucide-react'
import { cn } from '@/lib/cn'
import { BOARD, GAPS, LEGAL, SCENARIO, kbOf, type FlowStep, type SeatVisual, type StepTone } from './narrate'
import { stepIconOf } from './present'

const W = 1000
const H = 600
const CX = 500
const CY = 300
const RX = 330
const RY = 200

interface Pt { x: number; y: number }
type Icon = ComponentType<{ className?: string; x?: number; y?: number; width?: number; height?: number; color?: string }>

/**
 * Disposition « constellation » : la coordination au centre, les institutions sur un anneau,
 * leurs documents en satellite vers l'extérieur ; scénario, détecteur de lacunes et conseiller dans les coins.
 */
export function layout(seats: string[]): Record<string, Pt> {
  const pos: Record<string, Pt> = {
    [SCENARIO]: { x: 105, y: 62 }, [GAPS]: { x: 895, y: 62 }, [LEGAL]: { x: 105, y: 545 }, [BOARD]: { x: CX, y: CY },
  }
  const n = Math.max(seats.length, 1)
  seats.forEach((code, i) => {
    const a = -Math.PI / 2 + (i * 2 * Math.PI) / n + (n % 2 ? 0 : Math.PI / n)
    const ux = Math.cos(a), uy = Math.sin(a)
    pos[code] = { x: CX + RX * ux, y: CY + RY * uy }
    // Satellite « documents » toujours en haut, côté extérieur : il ne chevauche jamais le nom de l'institution.
    pos[kbOf(code)] = { x: pos[code].x + (ux < -0.05 ? -42 : 42), y: pos[code].y - 28 }
  })
  for (const k of Object.keys(pos)) pos[k] = { x: Math.min(W - 40, Math.max(40, pos[k].x)), y: Math.min(H - 40, Math.max(34, pos[k].y)) }
  return pos
}

function seg(a: Pt, b: Pt): string {
  const mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2
  const dx = b.x - a.x, dy = b.y - a.y
  return `Q ${mx - dy * 0.14} ${my + dx * 0.14} ${b.x} ${b.y}`
}
function pathD(nodes: string[], pos: Record<string, Pt>): string | null {
  const pts = nodes.map((n) => pos[n]).filter(Boolean)
  if (pts.length < 2) return null
  return `M ${pts[0].x} ${pts[0].y} ` + pts.slice(1).map((p, i) => seg(pts[i], p)).join(' ')
}

export const TONE_VAR: Record<StepTone, string> = {
  brand: 'var(--brand)', ok: 'var(--ok)', danger: 'var(--danger)', warn: 'var(--warn)', info: 'var(--info)', neutral: 'var(--text-muted)',
}
const SEAT_COLOR: Record<SeatVisual, string> = {
  idle: 'var(--border)', thinking: 'var(--info)', verified: 'var(--ok)', refused: 'var(--danger)', unrecorded: 'var(--danger)', waiting: 'var(--warn)',
}

const ic = (I: Icon, x: number, y: number, s: number, color: string) => createElement(I, { x, y, width: s, height: s, color })

/** Institution : pastille ronde, anneau d'état, compteur de décisions, nom et état dessous. */
function SeatNode({ p, code, status, sub, dim, active, tone, count }: { p: Pt; code: string; status: SeatVisual; sub: string; dim: boolean; active: boolean; tone: string; count?: { ok: number; ko: number } }) {
  const c = SEAT_COLOR[status]
  const n = (count?.ok ?? 0) + (count?.ko ?? 0)
  return (
    <g transform={`translate(${p.x} ${p.y})`} className={cn('flow-dim', dim && 'is-dim')}>
      {active && <circle r={44} fill={tone} opacity={0.12} className="flow-halo" />}
      {status === 'thinking' && <circle r={37} fill="none" stroke={c} strokeWidth={2.5} strokeDasharray="6 7" className="flow-spin" />}
      {status === 'waiting' && <circle r={37} fill="none" stroke={c} strokeWidth={2.5} className="flow-halo" />}
      {(status === 'verified' || status === 'refused' || status === 'unrecorded') && <circle r={37} fill="none" stroke={c} strokeWidth={2} opacity={0.45} />}
      <circle r={30} fill="var(--surface)" stroke={active ? tone : c === 'var(--border)' ? 'var(--border)' : c} strokeWidth={active ? 3 : 2} className="flow-node-shape" />
      {ic(Landmark, -10, -10, 20, status === 'idle' ? 'var(--text-muted)' : c)}
      {n > 0 && (
        <g transform="translate(22 -24)">
          <circle r={10} fill={count!.ko ? 'var(--danger)' : 'var(--ok)'} stroke="var(--surface)" strokeWidth={2} />
          <text textAnchor="middle" y={4} fontSize={11} fontWeight={800} fill="#fff">{n}</text>
        </g>
      )}
      <text textAnchor="middle" y={50} fill="var(--text)" fontSize={14} fontWeight={800} fontFamily="var(--font-sans)">{code}</text>
      <g transform="translate(0 66)">
        <circle cx={-sub.length * 2.9 - 6} cy={-4} r={3.5} fill={status === 'idle' ? 'var(--text-muted)' : c} opacity={status === 'idle' ? 0.5 : 1} />
        <text textAnchor="middle" fill="var(--text-muted)" fontSize={11.5} fontWeight={600} fontFamily="var(--font-sans)">{sub}</text>
      </g>
    </g>
  )
}

/** Documents d'une institution : petit satellite, qui s'allume quand elle y cherche. */
function DocsNode({ p, from, active, dim, tone }: { p: Pt; from: Pt; active: boolean; dim: boolean; tone: string }) {
  return (
    <g className={cn('flow-dim', dim && 'is-dim')}>
      <line x1={from.x} y1={from.y} x2={p.x} y2={p.y} stroke={active ? tone : 'var(--border)'} strokeWidth={active ? 2 : 1} strokeDasharray="2 3" />
      <g transform={`translate(${p.x} ${p.y})`}>
        {active && <circle r={20} fill={tone} opacity={0.18} className="flow-halo" />}
        <circle r={13} fill={active ? tone : 'var(--surface)'} stroke={active ? tone : 'var(--border)'} strokeWidth={1.5} />
        {ic(BookOpenText, -7, -7, 14, active ? '#fff' : 'var(--text-muted)')}
      </g>
    </g>
  )
}

/** Acteur fixe (scénario, détecteur, conseiller) : pilule avec pastille colorée. */
function ActorNode({ p, icon, label, sub, color, active, dim, tone }: { p: Pt; icon: Icon; label: string; sub: string; color: string; active: boolean; dim: boolean; tone: string }) {
  const w = 168, h = 50
  return (
    <g transform={`translate(${p.x - w / 2} ${p.y - h / 2})`} className={cn('flow-dim', dim && 'is-dim')}>
      {active && <rect x={-6} y={-6} width={w + 12} height={h + 12} rx={31} fill={tone} opacity={0.14} className="flow-halo" />}
      <rect width={w} height={h} rx={25} fill="var(--surface)" stroke={active ? tone : 'var(--border)'} strokeWidth={active ? 2.5 : 1.5} />
      <circle cx={25} cy={25} r={17} fill={color} />
      {ic(icon, 16, 16, 18, '#fff')}
      <text x={50} y={22} fill="var(--text)" fontSize={13} fontWeight={800} fontFamily="var(--font-sans)">{label}</text>
      <text x={50} y={38} fill="var(--text-muted)" fontSize={11} fontFamily="var(--font-sans)">{sub}</text>
    </g>
  )
}

/** Hub de coordination : cœur du réseau, anneaux concentriques qui tournent lentement. */
function Hub({ active, tone, label, sub }: { active: boolean; tone: string; label: string; sub: string }) {
  return (
    <g transform={`translate(${CX} ${CY})`}>
      <circle r={120} fill="url(#flow-hub)" />
      <circle r={86} fill="none" stroke="var(--brand)" strokeOpacity={0.18} strokeDasharray="2 8" className="flow-spin-slow" />
      {active && <circle r={56} fill={tone} opacity={0.16} className="flow-halo" />}
      <circle r={44} fill="var(--surface)" stroke={active ? tone : 'var(--brand)'} strokeWidth={active ? 3 : 2} />
      <circle r={36} fill="var(--brand-soft)" />
      {ic(MessagesSquare as Icon, -13, -13, 26, 'var(--brand)')}
      <text textAnchor="middle" y={64} fill="var(--text)" fontSize={13} fontWeight={800} letterSpacing={0.5} fontFamily="var(--font-sans)">{label}</text>
      <text textAnchor="middle" y={80} fill="var(--text-muted)" fontSize={11} fontFamily="var(--font-sans)">{sub}</text>
    </g>
  )
}

interface Box { x: number; y: number; w: number; h: number }
const overlap = (a: Box, b: Box) => Math.max(0, Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x)) * Math.max(0, Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y))

/** Emprise de chaque nœud (avec son nom et son état) : la bulle les évite. */
function boxes(pos: Record<string, Pt>, seats: string[]): Record<string, Box> {
  const out: Record<string, Box> = {
    [BOARD]: { x: CX - 60, y: CY - 60, w: 120, h: 150 },
    [SCENARIO]: { x: pos[SCENARIO].x - 90, y: pos[SCENARIO].y - 30, w: 180, h: 60 },
    [GAPS]: { x: pos[GAPS].x - 90, y: pos[GAPS].y - 30, w: 180, h: 60 },
    [LEGAL]: { x: pos[LEGAL].x - 90, y: pos[LEGAL].y - 30, w: 180, h: 60 },
  }
  for (const c of seats) {
    out[c] = { x: pos[c].x - 45, y: pos[c].y - 42, w: 90, h: 116 }
    const k = pos[kbOf(c)]; out[kbOf(c)] = { x: k.x - 15, y: k.y - 15, w: 30, h: 30 }
  }
  return out
}

/** Carte d'annonce : on essaie huit emplacements autour du nœud et on garde celui qui masque le moins le reste du réseau. */
function Callout({ at, focus, all, text, tone, kind, icon }: { at: Pt; focus: string; all: Record<string, Box>; text: string; tone: string; kind: string; icon: Icon }) {
  const w = 300, h = 96
  const own = all[focus] ?? { x: at.x - 40, y: at.y - 40, w: 80, h: 80 }
  const g = 14
  const cands: Box[] = [
    { x: own.x + own.w + g, y: at.y - h / 2, w, h }, { x: own.x - g - w, y: at.y - h / 2, w, h },
    { x: at.x - w / 2, y: own.y + own.h + g, w, h }, { x: at.x - w / 2, y: own.y - g - h, w, h },
    { x: own.x + own.w + g, y: own.y - h + 30, w, h }, { x: own.x - g - w, y: own.y - h + 30, w, h },
    { x: own.x + own.w + g, y: own.y + own.h - 30, w, h }, { x: own.x - g - w, y: own.y + own.h - 30, w, h },
  ].map((c) => ({ ...c, x: Math.min(W - w - 6, Math.max(6, c.x)), y: Math.min(H - h - 6, Math.max(6, c.y)) }))
  const score = (c: Box) => Object.entries(all).reduce((sum, [id, bx]) => sum + overlap(c, bx) * (id === focus ? 6 : id.startsWith('kb:') ? 0.3 : 1), 0)
    + Math.hypot(c.x + w / 2 - at.x, c.y + h / 2 - at.y) * 2
  const best = cands.reduce((m, c) => (score(c) < score(m) ? c : m), cands[0])
  const { x, y } = best
  const ax = Math.min(x + w, Math.max(x, at.x)), ay = Math.min(y + h, Math.max(y, at.y))
  return (
    <g className="flow-callout">
      <line x1={at.x} y1={at.y} x2={ax} y2={ay} stroke={tone} strokeWidth={1.5} strokeDasharray="3 3" opacity={0.8} />
      <circle cx={ax} cy={ay} r={3.5} fill={tone} />
      <foreignObject x={x} y={y} width={w} height={h}>
        <div className="flex h-full flex-col overflow-hidden rounded-2xl border bg-surface/95 shadow-[var(--shadow-lg)] backdrop-blur" style={{ borderColor: tone }}>
          <div className="flex items-center gap-1.5 px-3 pt-2 text-[10.5px] font-extrabold tracking-wider uppercase" style={{ color: tone }}>
            {createElement(icon, { className: 'h-3.5 w-3.5' })}{kind}
          </div>
          <p className="line-clamp-3 px-3 pt-0.5 pb-2 text-[13px] leading-snug font-semibold text-ink">{text}</p>
        </div>
      </foreignObject>
    </g>
  )
}

export function FlowDiagram({ seats, step, visuals, title, callout, className, onSeat, counts }: {
  seats: string[]; step: FlowStep | null; visuals: Record<string, SeatVisual>; title: string; callout?: string | null; className?: string
  onSeat?: (code: string) => void
  /** Décisions par institution jusqu'à l'étape affichée (pastille sur le nœud). */
  counts?: Record<string, { ok: number; ko: number }>
}) {
  const { t } = useTranslation()
  const pos = layout(seats)
  const tone = step ? TONE_VAR[step.tone] : 'var(--brand)'
  const isOn = (id: string) => !!step && (step.focus === id || step.paths.some((pp) => pp.includes(id)))
  // Focus : ce qui ne participe pas à l'étape s'efface (sans étape, tout reste net).
  const dim = (id: string) => !!step && step.paths.length + (step.focus ? 1 : 0) > 0 && !isOn(id)
  const seatSub = (v: SeatVisual | undefined) => t(`room.flow.seat.${v ?? 'idle'}`)

  return (
    <svg viewBox={`0 0 ${W} ${H}`} role={onSeat ? 'group' : 'img'} aria-label={title} className={cn('select-none', className ?? 'h-auto w-full')}>
      <defs>
        <radialGradient id="flow-hub" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stopColor="var(--brand)" stopOpacity="0.2" /><stop offset="100%" stopColor="var(--brand)" stopOpacity="0" />
        </radialGradient>
        <filter id="flow-glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="4" /></filter>
      </defs>

      {/* Orbite des institutions et rayons vers la coordination. */}
      <ellipse cx={CX} cy={CY} rx={RX} ry={RY} fill="none" stroke="var(--border)" strokeDasharray="2 6" opacity={0.8} />
      {seats.map((c) => <line key={c} x1={CX} y1={CY} x2={pos[c].x} y2={pos[c].y} stroke="var(--border)" strokeWidth={1} opacity={dim(c) ? 0.25 : 0.7} />)}

      {/* Trajets de l'étape : halo, trait animé, comètes, onde à l'arrivée. */}
      {step && step.paths.map((pp, i) => {
        const d = pathD(pp, pos)
        if (!d) return null
        const dur = pp.length > 2 ? 1.6 : 1.1
        const end = pos[pp[pp.length - 1]]
        return (
          <g key={`${step.seq}-${i}`}>
            <path d={d} fill="none" stroke={tone} strokeWidth={9} strokeLinecap="round" opacity={0.18} filter="url(#flow-glow)" />
            <path d={d} fill="none" stroke={tone} strokeWidth={2.5} strokeLinecap="round" className="flow-trail" />
            {[0, 0.33, 0.66].map((b, k) => (
              <circle key={k} r={k === 0 ? 6 : 4} fill={tone} opacity={k === 0 ? 1 : 0.55} className="flow-pulse">
                <animateMotion dur={`${dur}s`} begin={`${b * dur}s`} repeatCount="indefinite" path={d} />
              </circle>
            ))}
            {end && <circle cx={end.x} cy={end.y} r={10} fill="none" stroke={tone} strokeWidth={2} className="flow-ripple" />}
          </g>
        )
      })}

      <Hub active={isOn(BOARD)} tone={tone} label={t('room.flow.node.board')} sub={t('room.flow.node.boardSub')} />
      <ActorNode p={pos[SCENARIO]} icon={Radio as Icon} label={t('room.flow.node.scenario')} sub={t('room.flow.node.scenarioSub')} color="var(--brand)" active={isOn(SCENARIO)} dim={dim(SCENARIO)} tone={tone} />
      <ActorNode p={pos[GAPS]} icon={SearchCheck as Icon} label={t('room.flow.node.gaps')} sub={t('room.flow.node.gapsSub')} color="var(--danger)" active={isOn(GAPS)} dim={dim(GAPS)} tone={tone} />
      <ActorNode p={pos[LEGAL]} icon={Scale as Icon} label={t('room.flow.node.legal')} sub={t('room.flow.node.legalSub')} color="var(--navy)" active={isOn(LEGAL)} dim={dim(LEGAL)} tone={tone} />

      {seats.map((c) => <DocsNode key={`k-${c}`} p={pos[kbOf(c)]} from={pos[c]} active={isOn(kbOf(c))} dim={dim(kbOf(c)) && dim(c)} tone={tone} />)}
      {seats.map((c) => {
        const node = <SeatNode p={pos[c]} code={c} status={visuals[c] ?? 'idle'} sub={seatSub(visuals[c])} dim={dim(c)} active={isOn(c)} tone={tone} count={counts?.[c]} />
        return onSeat ? (
          <g key={c} role="button" tabIndex={0} aria-label={t('room.openSeat', { seat: c })} className="flow-node cursor-pointer outline-none" onClick={() => onSeat(c)}
            onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); onSeat(c) } }}>{node}</g>
        ) : <g key={c}>{node}</g>
      })}

      {step && callout && step.focus && pos[step.focus] && (
        <Callout key={`c-${step.seq}`} at={pos[step.focus]} focus={step.focus} all={boxes(pos, seats)} text={callout} tone={tone} kind={t(`room.flow.kind.${step.kind}`)} icon={stepIconOf(step) as Icon} />
      )}
    </svg>
  )
}
