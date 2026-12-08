import type { ComponentType, CSSProperties, ReactNode } from 'react'
import { AbsoluteFill, Img, OffthreadVideo, random, Sequence, staticFile, useCurrentFrame } from 'remotion'
import { Bot, Camera, Check, CheckCircle2, FileText, Link2, Lock, ShieldOff, UserCheck, X } from 'lucide-react'
import { C, FPS, MONO } from './theme'
import { PhotoBG } from './geo'
import { AnalyseIllustration, PlayIllustration, PrepareIllustration } from '../app-art/illustrations'
import { PAGE_ART } from '../app-art/pageArt'

export interface Photo { src: string; credit: string }

type Icon = ComponentType<{ size?: number; color?: string; strokeWidth?: number; style?: CSSProperties }>

/** Temps local de la scène, en secondes. */
export const useT = () => useCurrentFrame() / FPS
/** 0 → 1 avec décélération, entre a et a + d secondes. */
export const es = (t: number, a: number, d = 0.6) => { const x = Math.min(1, Math.max(0, (t - a) / d)); return 1 - Math.pow(1 - x, 3) }
const rise = (v: number, y = 26): CSSProperties => ({ opacity: v, transform: `translateY(${(1 - v) * y}px)` })

/** Enveloppe de scène : fondu d'entrée et de sortie. */
export const Scene = ({ dur, out = 0.7, children }: { dur: number; out?: number; children: ReactNode }) => {
  const t = useT()
  return <AbsoluteFill style={{ opacity: Math.min(es(t, 0, 0.7), 1 - es(t, dur - out, out)) }}>{children}</AbsoluteFill>
}

/** Repère de chapitre (en haut à gauche). */
export const Chapter = ({ n, label, color }: { n: string; label: string; color: string }) => {
  const v = es(useT(), 0.2, 0.8)
  return (
    <div style={{ position: 'absolute', left: 90, top: 96, display: 'flex', alignItems: 'center', gap: 14, fontFamily: MONO, fontSize: 18, letterSpacing: 4, color: C.muted, opacity: v }}>
      <span style={{ color, fontWeight: 700 }}>{n}</span><span style={{ width: 40 * v, height: 1, background: color }} />{label}
    </div>
  )
}

/* ───────────────────────── 2 · La crise ───────────────────────── */

export interface CrisisEvent { time: string; title: string; body: string; source: string; icon: Icon; at: number; photo?: Photo }

export const CrisisTimeline = ({ events, color, mood, note }: { events: CrisisEvent[]; color: string; mood: 'flood' | 'cyber'; note: string }) => {
  const t = useT()
  const idx = events.reduce((k, e, i) => (t >= e.at ? i : k), -1)
  const cur = events[Math.max(0, idx)]
  const level = (idx + 1) / events.length
  return (
    <AbsoluteFill>
      {events.map((e, i) => {
        if (!e.photo) return null
        const vin = es(t, e.at - 0.6, 1.2), vout = i < events.length - 1 ? es(t, events[i + 1].at - 0.6, 1.2) : 0
        if (vin === 0 || vout === 1) return null
        return <AbsoluteFill key={e.time} style={{ opacity: vin * (1 - vout) }}><PhotoBG src={e.photo.src} credit={e.photo.credit} dim={0.5} dur={40} /></AbsoluteFill>
      })}
      {mood === 'flood' ? (
        <div style={{ position: 'absolute', left: 0, right: 0, bottom: 0, height: 120 + level * 260, background: `linear-gradient(180deg, ${C.water}00, ${C.water}26 40%, ${C.water}40)`, transition: 'none' }}>
          <svg width="100%" height="40" style={{ position: 'absolute', top: -20 }} viewBox="0 0 1920 40" preserveAspectRatio="none">
            <path d={`M0 20 ${Array.from({ length: 25 }, (_, i) => `Q ${i * 80 + 40} ${20 + Math.sin(t * 1.6 + i) * 10} ${i * 80 + 80} 20`).join(' ')} V40 H0 Z`} fill={`${C.water}26`} />
          </svg>
        </div>
      ) : (
        <svg width={1920} height={1080} style={{ position: 'absolute', inset: 0 }}>
          {Array.from({ length: 70 }, (_, i) => {
            const x = 60 + random(`cx${i}`) * 1800, y = 140 + random(`cy${i}`) * 820
            const dead = random(`cd${i}`) < level * 0.85
            return <circle key={i} cx={x} cy={y} r={2.6} fill={dead ? C.danger : '#22d3ee'} opacity={dead ? 0.35 : 0.25 + 0.2 * Math.sin(t * 3 + i)} />
          })}
        </svg>
      )}
      {/* Horloge simulée */}
      <div style={{ position: 'absolute', right: 110, top: 110, textAlign: 'right' }}>
        <div style={{ fontFamily: MONO, fontSize: 16, letterSpacing: 4, color: C.muted }}>SIMULATED TIME</div>
        <div style={{ fontFamily: MONO, fontSize: 54, fontWeight: 700, color }}>{idx >= 0 ? cur.time : '—'}</div>
      </div>
      {/* Rail des événements */}
      <div style={{ position: 'absolute', left: 110, top: 200, width: 470 }}>
        <div style={{ position: 'absolute', left: 15, top: 16, bottom: 16, width: 2, background: C.line }} />
        <div style={{ position: 'absolute', left: 15, top: 16, width: 2, height: `${Math.max(0, idx) / Math.max(1, events.length - 1) * 100}%`, background: color }} />
        {events.map((e, i) => {
          const v = es(t, e.at - 0.2, 0.5), on = i === idx, I = e.icon
          return (
            <div key={e.time} style={{ display: 'flex', alignItems: 'center', gap: 22, height: Math.min(112, 560 / events.length), opacity: 0.35 + 0.65 * v }}>
              <div style={{ width: 32, height: 32, borderRadius: 99, display: 'grid', placeItems: 'center', background: v > 0.5 ? color : C.panel, border: `2px solid ${v > 0.5 ? color : C.line}`, boxShadow: on ? `0 0 0 ${6 + 4 * Math.sin(t * 4)}px ${color}33` : 'none', zIndex: 1 }}>
                <I size={17} color={v > 0.5 ? C.bg : C.muted} strokeWidth={2.4} />
              </div>
              <div>
                <div style={{ fontFamily: MONO, fontSize: 17, color: on ? color : C.muted }}>{e.time}</div>
                <div style={{ fontSize: 25, fontWeight: on ? 800 : 600, color: on ? C.ink : C.muted }}>{e.title}</div>
              </div>
            </div>
          )
        })}
      </div>
      {/* Carte de l'événement courant */}
      {events.map((e, i) => {
        const vin = es(t, e.at, 0.8), vout = i < events.length - 1 ? es(t, events[i + 1].at - 0.4, 0.4) : 0
        if (vin === 0 || vout === 1) return null
        const I = e.icon
        return (
          <div key={e.time} style={{ position: 'absolute', left: 690, top: 250, width: 1100, padding: '46px 54px', borderRadius: 28, background: `${C.panel}e6`, border: `1px solid ${C.line}`, boxShadow: '0 40px 120px #0008',
            opacity: vin * (1 - vout), transform: `translateX(${(1 - vin) * 60 - vout * 40}px)`, filter: `blur(${(1 - vin) * 6}px)` }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 16, fontFamily: MONO, fontSize: 19, letterSpacing: 3, color }}>
              <I size={26} color={color} /> {e.source}
            </div>
            <div style={{ marginTop: 22, fontSize: 64, fontWeight: 800, letterSpacing: -1, lineHeight: 1.08 }}>{e.title}</div>
            <div style={{ marginTop: 24, fontSize: 30, lineHeight: 1.45, color: '#c6d2e6' }}>{e.body}</div>
          </div>
        )
      })}
      <div style={{ position: 'absolute', left: 690, top: 800, fontFamily: MONO, fontSize: 16, color: C.muted, opacity: es(t, 2, 1) }}>{note}</div>
    </AbsoluteFill>
  )
}

/* ───────────────────────── 3 · Qui agit ? ───────────────────────── */

export interface Inst { code: string; name: string }
export interface Question { at: number; text: string; pair: [string, string] }

export const InstitutionWeb = ({ insts, appearAt, step, questions, closingAt, color, chips, photo }: {
  insts: Inst[]; appearAt: number; step: number; questions: Question[]; closingAt: number; color: string; chips: string[]; photo?: Photo
}) => {
  const t = useT()
  const cx = 600, cy = 535, R = 272
  const pos = Object.fromEntries(insts.map((s, i) => { const a = -Math.PI / 2 + (i / insts.length) * Math.PI * 2; return [s.code, { x: cx + R * Math.cos(a), y: cy + R * Math.sin(a) }] }))
  const meshV = es(t, appearAt + insts.length * step, 1.5)
  const alarm = es(t, closingAt, 0.8)
  return (
    <AbsoluteFill>
      {photo && <AbsoluteFill style={{ opacity: 0.55 }}><PhotoBG src={photo.src} credit={photo.credit} side="none" dim={0.8} dur={40} /></AbsoluteFill>}
      <svg width={1920} height={1080} style={{ position: 'absolute', inset: 0 }}>
        {insts.flatMap((a, i) => insts.slice(i + 1).map((b) => (
          <line key={a.code + b.code} x1={pos[a.code].x} y1={pos[a.code].y} x2={pos[b.code].x} y2={pos[b.code].y} stroke={C.brand} strokeWidth={1} opacity={0.14 * meshV} />
        )))}
        {questions.map((q) => {
          const v = es(t, q.at, 0.9), a = pos[q.pair[0]], b = pos[q.pair[1]]
          if (!a || !b || v === 0) return null
          const mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2
          return (
            <g key={q.text}>
              <line x1={a.x} y1={a.y} x2={a.x + (b.x - a.x) * v} y2={a.y + (b.y - a.y) * v} stroke={alarm > 0 ? C.danger : C.accent} strokeWidth={3} strokeDasharray="10 9" strokeDashoffset={-t * 30} />
              <circle cx={mx} cy={my} r={22 * v} fill={C.bg} stroke={alarm > 0 ? C.danger : C.accent} strokeWidth={2.5} />
              <text x={mx} y={my + 9} textAnchor="middle" fontSize={26} fontWeight={800} fill={alarm > 0 ? C.danger : C.accent} opacity={v}>?</text>
            </g>
          )
        })}
      </svg>
      {insts.map((s, i) => {
        const v = es(t, appearAt + i * step, 0.6), p = pos[s.code]
        return (
          <div key={s.code} style={{ position: 'absolute', left: p.x - 110, top: p.y - 44, width: 220, display: 'flex', flexDirection: 'column', alignItems: 'center', opacity: v, transform: `scale(${0.6 + 0.4 * v})` }}>
            <div style={{ height: 88, minWidth: 88, padding: '0 14px', borderRadius: 99, display: 'grid', placeItems: 'center', background: C.panel, border: `2px solid ${color}`, boxShadow: `0 0 30px ${color}33`, fontFamily: MONO, fontWeight: 700, fontSize: s.code.length > 6 ? 16 : 20 }}>{s.code}</div>
            <div style={{ marginTop: 8, fontSize: 15, lineHeight: 1.25, color: C.muted, textAlign: 'center', maxWidth: 210 }}>{s.name}</div>
          </div>
        )
      })}
      <div style={{ position: 'absolute', left: 1160, top: 200, width: 660 }}>
        <div style={{ fontFamily: MONO, fontSize: 20, letterSpacing: 6, color: C.accent, opacity: es(t, questions[0].at - 1.2, 0.8) }}>EACH HAS A MANDATE. BUT…</div>
        {questions.map((q, i) => {
          const v = es(t, q.at, 0.7)
          return (
            <div key={q.text} style={{ marginTop: 30, display: 'flex', gap: 22, alignItems: 'flex-start', ...rise(v) }}>
              <div style={{ fontFamily: MONO, fontSize: 22, color: C.accent, paddingTop: 8 }}>0{i + 1}</div>
              <div style={{ fontSize: 46, fontWeight: 800, lineHeight: 1.15, letterSpacing: -0.5 }}>{q.text}</div>
            </div>
          )
        })}
        <div style={{ marginTop: 46, display: 'flex', gap: 14, flexWrap: 'wrap' }}>
          {chips.map((c, i) => {
            const v = es(t, closingAt + 0.4 + i * 0.5, 0.5)
            return <div key={c} style={{ ...rise(v, 14), padding: '10px 20px', borderRadius: 99, border: `1.5px solid ${C.danger}`, color: C.danger, background: '#f8717114', fontSize: 22, fontWeight: 700 }}>{c}</div>
          })}
        </div>
      </div>
    </AbsoluteFill>
  )
}

/* ───────────────────────── 4 · ALERTE ───────────────────────── */

export const Wordmark = ({ size = 150, color = C.ink }: { size?: number; color?: string }) => (
  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: size * 0.22 }}>
    <svg width={size * 0.7} height={size * 0.7} viewBox="0 0 100 100">
      <circle cx="50" cy="50" r="46" fill="none" stroke={C.brand} strokeWidth="4" opacity={0.35} />
      <circle cx="50" cy="50" r="32" fill="none" stroke={C.brand} strokeWidth="5" opacity={0.7} />
      <circle cx="50" cy="50" r="15" fill={C.accent} />
    </svg>
    <div style={{ fontSize: size, fontWeight: 800, letterSpacing: size * 0.06, color, lineHeight: 1 }}>ALERTE</div>
  </div>
)

export interface Citation { inst: string; inject: string; action: string; actionEn?: string; doc: string; article: string; quote: string; exercise: string }
type Beat = 'logo' | 'disclaimer' | 'agents' | 'citation' | 'gaps' | 'ledger' | 'human'

export const AlerteIntro = ({ beats, insts, citation }: { beats: { at: number; kind: Beat }[]; insts: Inst[]; citation: Citation }) => {
  const t = useT()
  return (
    <AbsoluteFill>
      {beats.map((b, i) => {
        const end = i < beats.length - 1 ? beats[i + 1].at : 999
        const v = Math.min(es(t, b.at, 0.8), 1 - es(t, end - 0.5, 0.5))
        if (v <= 0) return null
        const lt = t - b.at
        return (
          <AbsoluteFill key={b.kind} style={{ opacity: v, justifyContent: 'center', alignItems: 'center' }}>
            {b.kind === 'logo' && <LogoBeat lt={lt} />}
            {b.kind === 'disclaimer' && <DisclaimerBeat lt={lt} />}
            {b.kind === 'agents' && <AgentsBeat lt={lt} insts={insts} />}
            {b.kind === 'citation' && <CitationBeat lt={lt} c={citation} />}
            {b.kind === 'gaps' && <GapsBeat lt={lt} />}
            {b.kind === 'ledger' && <LedgerBeat lt={lt} />}
            {b.kind === 'human' && <HumanBeat lt={lt} />}
          </AbsoluteFill>
        )
      })}
    </AbsoluteFill>
  )
}

const Art = ({ k, lt, size = 420 }: { k: string; lt: number; size?: number }) => {
  const A = PAGE_ART[k]
  return A ? <div style={{ ...rise(es(lt, 0.4, 0.8), 30) }}><A style={{ width: size, height: size * 2 / 3 }} /></div> : null
}

const BeatTitle = ({ k, title, lt }: { k: string; title: string; lt: number }) => (
  <div style={{ position: 'absolute', top: 130, left: 0, right: 0, textAlign: 'center', ...rise(es(lt, 0.1, 0.7)) }}>
    <div style={{ fontFamily: MONO, fontSize: 19, letterSpacing: 6, color: C.brand }}>{k}</div>
    <div style={{ marginTop: 12, fontSize: 56, fontWeight: 800, letterSpacing: -1 }}>{title}</div>
  </div>
)

const LogoBeat = ({ lt }: { lt: number }) => {
  const v = es(lt, 0.2, 1.2)
  return (
    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', textAlign: 'center' }}>
      <div style={{ transform: `scale(${0.9 + 0.1 * v})`, opacity: v, filter: `blur(${(1 - v) * 10}px)` }}><Wordmark size={130} /></div>
      <div style={{ marginTop: 30, fontSize: 34, color: C.muted, ...rise(es(lt, 1.0, 0.8)) }}>A crisis-exercise simulator. Rehearse before it happens.</div>
      <div style={{ marginTop: 50, display: 'flex', gap: 40 }}>
        {[{ I: PrepareIllustration, l: 'Prepare', d: 'institutions, texts, scenario' }, { I: PlayIllustration, l: 'Play', d: 'AI agents decide, live' }, { I: AnalyseIllustration, l: 'Analyse', d: 'gaps, evidence, ledger' }].map((x, i) => (
          <div key={x.l} style={{ width: 360, ...rise(es(lt, 1.6 + i * 0.45, 0.6), 30) }}>
            <x.I style={{ width: 360, height: 240 }} />
            <div style={{ marginTop: 10, fontSize: 30, fontWeight: 800 }}>{x.l}</div>
            <div style={{ fontSize: 20, color: C.muted }}>{x.d}</div>
          </div>
        ))}
      </div>
    </div>
  )
}

const DisclaimerBeat = ({ lt }: { lt: number }) => (
  <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
    <div style={{ opacity: es(lt, 0, 1) }}><Wordmark size={110} /></div>
    <div style={{ marginTop: 60, display: 'flex', gap: 40, justifyContent: 'center' }}>
      {[{ ok: false, icon: ShieldOff, h: 'Not a security tool', b: 'It does not detect, block or stop cyberattacks.' },
        { ok: true, icon: UserCheck, h: 'A coordination rehearsal', b: 'It simulates how institutions decide and coordinate.' }].map((c, i) => {
        const I = c.icon, col = c.ok ? C.ok : C.danger
        return (
          <div key={c.h} style={{ width: 600, padding: '36px 40px', borderRadius: 24, background: C.panel, border: `1.5px solid ${col}66`, textAlign: 'left', ...rise(es(lt, 0.8 + i * 1.2, 0.7)) }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
              <div style={{ width: 54, height: 54, borderRadius: 99, display: 'grid', placeItems: 'center', background: `${col}22` }}>{c.ok ? <Check size={30} color={col} /> : <X size={30} color={col} />}</div>
              <I size={34} color={col} />
            </div>
            <div style={{ marginTop: 22, fontSize: 40, fontWeight: 800 }}>{c.h}</div>
            <div style={{ marginTop: 12, fontSize: 28, lineHeight: 1.4, color: '#c6d2e6' }}>{c.b}</div>
          </div>
        )
      })}
    </div>
  </div>
)

const AgentsBeat = ({ lt, insts }: { lt: number; insts: Inst[] }) => (
  <>
    <BeatTitle lt={lt} k="ONE INSTITUTION · ONE AI AGENT" title="Each agent knows only its own mandate and texts" />
    <div style={{ marginTop: 150 }}><Art k="agents" lt={lt} size={280} /></div>
    <div style={{ display: 'flex', gap: 30, marginTop: 20 }}>
      {insts.slice(0, 5).map((s, i) => {
        const v = es(lt, 0.8 + i * 0.35, 0.6)
        return (
          <div key={s.code} style={{ width: 290, padding: 28, borderRadius: 22, background: C.panel, border: `1px solid ${C.line}`, ...rise(v, 40) }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div style={{ width: 58, height: 58, borderRadius: 16, display: 'grid', placeItems: 'center', background: `${C.brand}26` }}><Bot size={32} color={C.brand} /></div>
              <Lock size={22} color={C.muted} />
            </div>
            <div style={{ marginTop: 20, fontFamily: MONO, fontSize: 24, fontWeight: 700 }}>{s.code}</div>
            <div style={{ marginTop: 6, fontSize: 17, color: C.muted, height: 46, overflow: 'hidden' }}>{s.name}</div>
            {['Mandate', 'Own documents'].map((l, k) => (
              <div key={l} style={{ marginTop: 12, display: 'flex', alignItems: 'center', gap: 10, fontSize: 19, opacity: es(lt, 2.4 + i * 0.2 + k * 0.3, 0.5) }}>
                <FileText size={18} color={C.accent} /> {l}
              </div>
            ))}
          </div>
        )
      })}
    </div>
  </>
)

/** Vérification de citation : la phrase citée est retrouvée mot pour mot dans le texte source. */
export const CitationBeat = ({ lt, c, compact = false }: { lt: number; c: Citation; compact?: boolean }) => {
  const sweep = es(lt, 2.2, 2.2)
  const pass = es(lt, 4.6, 0.5)
  return (
    <>
      {!compact && <BeatTitle lt={lt} k="EVERY DECISION CITES ITS SOURCE" title="The quote is checked, word for word" />}
      <div style={{ display: 'flex', gap: 60, alignItems: 'center', marginTop: compact ? 0 : 140 }}>
        <div style={{ width: 620, padding: 34, borderRadius: 24, background: C.panel, border: `1px solid ${C.line}`, ...rise(es(lt, 0.5, 0.7)) }}>
          <div style={{ display: 'flex', gap: 12, alignItems: 'center' }}>
            <span style={{ fontFamily: MONO, fontWeight: 700, fontSize: 20, padding: '6px 14px', borderRadius: 99, background: `${C.brand}26`, color: C.brand }}>{c.inst}</span>
            <span style={{ fontFamily: MONO, fontSize: 17, color: C.muted }}>{c.inject}</span>
          </div>
          <div style={{ marginTop: 22, fontFamily: MONO, fontSize: 16, letterSpacing: 3, color: C.muted }}>DECISION</div>
          <div style={{ marginTop: 8, fontSize: 30, fontWeight: 700, lineHeight: 1.3 }}>{c.action}</div>
          {c.actionEn && <div style={{ marginTop: 8, fontSize: 21, fontStyle: 'italic', color: C.muted }}>“{c.actionEn}” (translated)</div>}
          <div style={{ marginTop: 20, display: 'flex', alignItems: 'center', gap: 10, fontSize: 20, color: C.accent }}><Link2 size={20} /> cites {c.article || 'the source document'}</div>
        </div>
        <div style={{ width: 640, padding: 34, borderRadius: 18, background: '#eef2f8', color: '#1d2a44', boxShadow: '0 30px 90px #0009', ...rise(es(lt, 1.2, 0.7)) }}>
          <div style={{ fontSize: 16, fontWeight: 700, color: '#51607a', lineHeight: 1.35 }}>{c.doc}</div>
          {[0.92, 0.78, 0.86].map((w, i) => <div key={i} style={{ marginTop: 14, height: 10, width: `${w * 100}%`, borderRadius: 4, background: '#cfd7e4' }} />)}
          <div style={{ position: 'relative', marginTop: 16, fontSize: 23, lineHeight: 1.5, fontFamily: 'Georgia, serif' }}>
            <span style={{ backgroundImage: `linear-gradient(90deg, #ffd56a ${sweep * 100}%, transparent ${sweep * 100}%)`, backgroundRepeat: 'no-repeat', padding: '2px 0', boxDecorationBreak: 'clone', WebkitBoxDecorationBreak: 'clone' }}>“{c.quote}”</span>
          </div>
          {[0.8, 0.9].map((w, i) => <div key={i} style={{ marginTop: 14, height: 10, width: `${w * 100}%`, borderRadius: 4, background: '#cfd7e4' }} />)}
        </div>
      </div>
      <div style={{ marginTop: 40, display: 'flex', alignItems: 'center', gap: 14, padding: '14px 28px', borderRadius: 99, background: '#34d39922', border: `1.5px solid ${C.ok}`, color: C.ok, fontSize: 26, fontWeight: 800, opacity: pass, transform: `scale(${0.85 + 0.15 * pass})` }}>
        <CheckCircle2 size={30} /> CITATION CHECK · QUOTE FOUND WORD FOR WORD
      </div>
      <div style={{ marginTop: 14, fontSize: 19, color: C.muted, opacity: pass }}>Checks that the passage exists in the source, not that it is the right legal basis.</div>
    </>
  )
}

const GapsBeat = ({ lt }: { lt: number }) => {
  const items = [
    { h: 'Request with no answer', d: 'An institution asked; nobody responded.' },
    { h: 'Duty nobody held', d: 'Expected action, no decision recorded.' },
    { h: 'Overlap', d: 'Two institutions claim the same task.' },
  ]
  return (
    <>
      <BeatTitle lt={lt} k="THE GAP DETECTOR" title="Then it looks for what is missing" />
      <div style={{ marginTop: 150 }}><Art k="gaps" lt={lt} size={290} /></div>
      <div style={{ display: 'flex', gap: 34, marginTop: 20 }}>
        {items.map((it, i) => {
          const v = es(lt, 0.8 + i * 0.9, 0.6)
          return (
            <div key={it.h} style={{ width: 460, padding: 34, borderRadius: 24, background: C.panel, border: `1px solid ${C.line}`, ...rise(v, 40) }}>
              <svg width={392} height={80} viewBox="0 20 392 80">
                {i === 0 && <><circle cx={60} cy={60} r={30} fill={C.brand} opacity={0.9} /><line x1={92} y1={60} x2={92 + 200 * es(lt, 1.3, 1)} y2={60} stroke={C.accent} strokeWidth={4} strokeDasharray="10 8" /><circle cx={330} cy={60} r={30} fill="none" stroke={C.line} strokeWidth={3} strokeDasharray="6 6" /><text x={330} y={70} textAnchor="middle" fontSize={30} fill={C.accent} fontWeight={800}>?</text></>}
                {i === 1 && <><rect x={136} y={22} width={120} height={76} rx={14} fill="none" stroke={C.accent} strokeWidth={3} strokeDasharray="8 7" /><text x={196} y={72} textAnchor="middle" fontSize={34} fill={C.accent} fontWeight={800}>∅</text></>}
                {i === 2 && <><circle cx={70} cy={60} r={30} fill={C.brand} /><circle cx={322} cy={60} r={30} fill={C.brand} /><circle cx={196} cy={60} r={22} fill={C.accent} /><line x1={100} y1={60} x2={174} y2={60} stroke={C.accent} strokeWidth={3} /><line x1={292} y1={60} x2={218} y2={60} stroke={C.accent} strokeWidth={3} /></>}
              </svg>
              <div style={{ marginTop: 16, fontSize: 34, fontWeight: 800 }}>{it.h}</div>
              <div style={{ marginTop: 10, fontSize: 23, color: '#c6d2e6' }}>{it.d}</div>
            </div>
          )
        })}
      </div>
    </>
  )
}

const LedgerBeat = ({ lt }: { lt: number }) => {
  const labels = ['INJECT', 'SEARCH', 'DECISION', 'CITATION', 'MESSAGE', 'GAP']
  return (
    <>
      <BeatTitle lt={lt} k="THE LEDGER" title="Every step written, hashed and chained" />
      <div style={{ marginTop: 150 }}><Art k="audit" lt={lt} size={360} /></div>
      <div style={{ display: 'flex', alignItems: 'center', marginTop: 30 }}>
        {labels.map((l, i) => {
          const v = es(lt, 0.6 + i * 0.4, 0.5)
          const hash = Array.from({ length: 8 }, (_, k) => '0123456789abcdef'[Math.floor(random(`h${i}${k}`) * 16)]).join('')
          return (
            <div key={l} style={{ display: 'flex', alignItems: 'center', ...rise(v, 30) }}>
              {i > 0 && <div style={{ width: 46, height: 3, background: C.brand, opacity: 0.6 }} />}
              <div style={{ width: 210, padding: '22px 20px', borderRadius: 16, background: C.panel, border: `1.5px solid ${C.brand}66` }}>
                <div style={{ fontFamily: MONO, fontSize: 15, color: C.muted }}>#{String(i + 1).padStart(4, '0')}</div>
                <div style={{ marginTop: 8, fontSize: 24, fontWeight: 800 }}>{l}</div>
                <div style={{ marginTop: 10, fontFamily: MONO, fontSize: 15, color: C.brand }}>sha256 {hash}…</div>
              </div>
            </div>
          )
        })}
      </div>
      <div style={{ marginTop: 40, fontSize: 26, color: C.muted, opacity: es(lt, 3.2, 0.8) }}>Change one record and the chain no longer matches: tampering becomes visible.</div>
    </>
  )
}

const HumanBeat = ({ lt }: { lt: number }) => (
  <>
    <BeatTitle lt={lt} k="HUMANS DECIDE" title="People stay in charge of every conclusion" />
    <div style={{ marginTop: 150 }}><Art k="reports" lt={lt} size={340} /></div>
    <div style={{ display: 'flex', gap: 26, marginTop: 30 }}>
      {[{ l: 'Proposed by ALERTE', c: C.brand }, { l: 'Confirmed', c: C.ok }, { l: 'Disputed', c: C.accent }, { l: 'Rejected', c: C.muted }].map((s, i) => (
        <div key={s.l} style={{ display: 'flex', alignItems: 'center', gap: 26, ...rise(es(lt, 0.7 + i * 0.4, 0.5)) }}>
          {i === 1 && <UserCheck size={40} color={C.ink} />}
          <div style={{ padding: '18px 30px', borderRadius: 99, border: `2px solid ${s.c}`, color: s.c, fontSize: 30, fontWeight: 800 }}>{s.l}</div>
        </div>
      ))}
    </div>
  </>
)

/* ───────────────────────── 5 · Démonstration ───────────────────────── */

export interface Slot { key: string; at: number; dur: number; step: string; title: string; desc: string; url: string; decision?: boolean }

export const DemoReel = ({ slots, captures, film, citation, renderMock }: { slots: Slot[]; captures: string[]; film: string; citation: Citation; renderMock?: (key: string, lt: number) => ReactNode }) => {
  const t = useT()
  const idx = slots.reduce((k, s, i) => (t >= s.at - 0.3 ? i : k), 0)
  return (
    <AbsoluteFill>
      <div style={{ position: 'absolute', top: 96, left: 560, right: 0, display: 'flex', justifyContent: 'flex-start', gap: 10 }}>
        {slots.map((s, i) => (
          <div key={s.key} style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '8px 18px', borderRadius: 99, fontSize: 19, fontWeight: 700,
            background: i === idx ? C.brand : i < idx ? `${C.brand}22` : 'transparent', color: i === idx ? C.bg : i < idx ? C.brand : C.muted, border: `1px solid ${i <= idx ? C.brand : C.line}` }}>
            <span style={{ fontFamily: MONO }}>{i + 1}</span>{s.step}
          </div>
        ))}
      </div>
      {slots.map((s, i) => {
        const end = s.at + s.dur
        const v = Math.min(es(t, s.at - 0.3, 0.7), 1 - es(t, end - 0.4, 0.4))
        if (v <= 0) return null
        const lt = t - s.at
        const file = captures.find((f) => f.replace(/\.[^.]+$/, '') === s.key)
        return (
          <AbsoluteFill key={s.key} style={{ opacity: v }}>
            {s.decision ? (
              <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center', paddingTop: 40 }}>
                <div style={{ fontFamily: MONO, fontSize: 17, letterSpacing: 3, color: C.muted, marginBottom: 26 }}>REAL DECISION FROM THE EXERCISE LEDGER · {citation.exercise} · RE-DRAWN FOR THE FILM</div>
                <CitationBeat lt={lt} c={citation} compact />
              </AbsoluteFill>
            ) : (
              <BrowserFrame url={s.url} lt={lt} dur={s.dur}>
                {file ? <Sequence from={Math.round((s.at - 0.3) * FPS)} layout="none"><Capture src={`captures/${film}/${file}`} lt={lt} dur={s.dur} /></Sequence> : renderMock ? <div style={{ width: 1340 / 1.16, height: 686 / 1.16, transform: 'scale(1.16)', transformOrigin: '0 0', position: 'relative' }}>{renderMock(s.key, lt)}</div> : <Placeholder name={`public/captures/${film}/${s.key}.png`} title={s.title} />}
              </BrowserFrame>
            )}
            {file && <div style={{ position: 'absolute', right: 310, top: 176, display: 'flex', alignItems: 'center', gap: 8, padding: '6px 14px', borderRadius: 99, background: '#000b', fontFamily: MONO, fontSize: 15, letterSpacing: 2, color: C.ok }}>
              <span style={{ width: 9, height: 9, borderRadius: 99, background: C.danger, opacity: 0.5 + 0.5 * Math.sin(t * 5) }} />REAL SCREEN RECORDING · ALERTE</div>}
            {!s.decision && (
              <div style={{ position: 'absolute', left: 220, top: 760, padding: '16px 26px', borderRadius: 18, background: `${C.bg}ee`, border: `1px solid ${C.line}`, borderLeft: `5px solid ${C.brand}`, maxWidth: 900, ...rise(Math.min(es(lt, 0.4, 0.6), 1 - es(lt, 5, 0.6)), 20) }}>
                <div style={{ fontSize: 30, fontWeight: 800 }}>{s.title}</div>
                <div style={{ marginTop: 4, fontSize: 21, color: '#c6d2e6' }}>{s.desc}</div>
              </div>
            )}
          </AbsoluteFill>
        )
      })}
    </AbsoluteFill>
  )
}

const BrowserFrame = ({ url, lt, children }: { url: string; lt: number; dur: number; children: ReactNode }) => (
  <div style={{ position: 'absolute', left: 290, top: 160, width: 1340, height: 730, borderRadius: 18, overflow: 'hidden', background: C.panel, border: `1px solid ${C.line}`, boxShadow: '0 50px 140px #000c', transform: `scale(${0.97 + 0.03 * es(lt, -0.3, 0.9)})` }}>
    <div style={{ height: 44, display: 'flex', alignItems: 'center', gap: 9, padding: '0 18px', background: '#0e1626', borderBottom: `1px solid ${C.line}` }}>
      {['#f87171', '#fbbf24', '#34d399'].map((c) => <span key={c} style={{ width: 12, height: 12, borderRadius: 99, background: c, opacity: 0.8 }} />)}
      <div style={{ marginLeft: 18, flex: 1, maxWidth: 640, padding: '5px 16px', borderRadius: 8, background: C.bg, fontFamily: MONO, fontSize: 15, color: C.muted }}>alerte · {url}</div>
    </div>
    <div style={{ position: 'absolute', top: 44, left: 0, right: 0, bottom: 0, overflow: 'hidden' }}>{children}</div>
  </div>
)

const Capture = ({ src, lt, dur }: { src: string; lt: number; dur: number }) => {
  const k = Math.min(1, Math.max(0, lt / dur))
  const style: CSSProperties = { width: '100%', height: '100%', objectFit: 'cover', objectPosition: 'top center', transform: `scale(${1 + 0.05 * k}) translateY(${-k * 1.2}%)`, transformOrigin: '50% 20%' }
  return /\.(mp4|webm)$/i.test(src) ? <OffthreadVideo src={staticFile(src)} style={style} muted /> : <Img src={staticFile(src)} style={style} />
}

const Placeholder = ({ name, title }: { name: string; title: string }) => (
  <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center', backgroundImage: `repeating-linear-gradient(135deg, #16213a 0 22px, #121b2d 22px 44px)` }}>
    <Camera size={64} color={C.accent} />
    <div style={{ marginTop: 18, fontFamily: MONO, fontSize: 22, letterSpacing: 4, color: C.accent }}>REAL APP CAPTURE TO INSERT</div>
    <div style={{ marginTop: 10, fontSize: 40, fontWeight: 800 }}>{title}</div>
    <div style={{ marginTop: 10, fontFamily: MONO, fontSize: 18, color: C.muted }}>{name}</div>
  </AbsoluteFill>
)

/* ───────────────────────── 6 · Résultats et limites ───────────────────────── */

export interface Results {
  exercise: string; decisions: number; verified: number; gaps: number
  atDecisions: number; atVerified: number; atGaps: number; atLimits: number; atStamp: number
  gapTitles: string[]; gapNote?: string; limits: { at: number; text: string }[]
}

export const ResultsScene = ({ r }: { r: Results }) => {
  const t = useT()
  const count = (n: number, a: number) => Math.round(n * es(t, a, 1.4))
  const ratio = r.verified / r.decisions
  const ring = es(t, r.atVerified, 1.6) * ratio
  const tiles = [
    { at: r.atDecisions, big: `${count(r.decisions, r.atDecisions)}`, label: 'decisions taken by the AI agents', color: C.brand },
    { at: r.atVerified, big: `${count(r.verified, r.atVerified)}/${r.decisions}`, label: 'with a quote found word for word in the source', color: C.ok, ring: true },
    { at: r.atGaps, big: `${count(r.gaps, r.atGaps)}`, label: 'potential gaps proposed, with their evidence', color: C.accent },
  ]
  const stamp = es(t, r.atStamp, 0.45)
  return (
    <AbsoluteFill>
      <div style={{ position: 'absolute', top: 108, right: 100, fontFamily: MONO, fontSize: 17, color: C.muted }}>ONE RUN · {r.exercise} · FIGURES FROM THE PLATFORM</div>
      <div style={{ position: 'absolute', top: 160, left: 100, right: 100, display: 'flex', gap: 30 }}>
        {tiles.map((x) => (
          <div key={x.label} style={{ flex: 1, padding: '30px 36px', borderRadius: 24, background: C.panel, border: `1px solid ${C.line}`, display: 'flex', alignItems: 'center', gap: 26, ...rise(es(t, x.at - 0.3, 0.6)) }}>
            {x.ring && (
              <svg width={96} height={96} viewBox="0 0 100 100" style={{ flex: 'none' }}>
                <circle cx={50} cy={50} r={42} fill="none" stroke={C.line} strokeWidth={10} />
                <circle cx={50} cy={50} r={42} fill="none" stroke={C.ok} strokeWidth={10} pathLength={1} strokeDasharray={`${ring} 1`} transform="rotate(-90 50 50)" strokeLinecap="round" />
              </svg>
            )}
            <div>
              <div style={{ fontSize: 76, fontWeight: 800, color: x.color, lineHeight: 1, fontVariantNumeric: 'tabular-nums' }}>{x.big}</div>
              <div style={{ marginTop: 10, fontSize: 22, color: '#c6d2e6', lineHeight: 1.3 }}>{x.label}</div>
            </div>
          </div>
        ))}
      </div>
      <div style={{ position: 'absolute', top: 420, left: 100, width: 900 }}>
        <div style={{ fontFamily: MONO, fontSize: 17, letterSpacing: 4, color: C.muted, opacity: es(t, r.atGaps + 1, 0.6) }}>EXAMPLES OF PROPOSED GAPS{r.gapNote ? ` · ${r.gapNote}` : ''}</div>
        <div style={{ position: 'relative' }}>
          {r.gapTitles.map((g, i) => (
            <div key={g} style={{ marginTop: 16, padding: '18px 24px', borderRadius: 16, background: C.panel, border: `1px solid ${C.line}`, borderLeft: `5px solid ${C.accent}`, fontSize: 28, fontWeight: 600, ...rise(es(t, r.atGaps + 1.2 + i * 0.5, 0.5)) }}>{g}</div>
          ))}
          <div style={{ position: 'absolute', right: 0, top: -64, padding: '10px 22px', border: `4px solid ${C.accent}`, borderRadius: 12, color: C.accent, fontFamily: MONO, fontWeight: 700, fontSize: 26, letterSpacing: 2, background: `${C.bg}dd`,
            opacity: stamp, transform: `rotate(-4deg) scale(${1.6 - 0.6 * stamp})` }}>PROPOSED · PENDING HUMAN REVIEW</div>
        </div>
      </div>
      <div style={{ position: 'absolute', top: 420, left: 1060, width: 760 }}>
        <div style={{ fontFamily: MONO, fontSize: 17, letterSpacing: 4, color: C.danger, opacity: es(t, r.atLimits, 0.6) }}>LIMITS · READ BEFORE USING THESE RESULTS</div>
        {r.limits.map((l) => (
          <div key={l.text} style={{ marginTop: 18, display: 'flex', gap: 16, alignItems: 'flex-start', fontSize: 30, lineHeight: 1.35, ...rise(es(t, l.at, 0.6)) }}>
            <X size={26} color={C.danger} style={{ flex: 'none', marginTop: 4 }} />{l.text}
          </div>
        ))}
      </div>
    </AbsoluteFill>
  )
}

/* ───────────────────────── 7 · Conclusion ───────────────────────── */

export const Outro = ({ tagline, color, dur, credits }: { tagline: string; color: string; dur: number; credits: string[] }) => {
  const t = useT()
  const out = 1 - es(t, dur - 2, 1.6)
  const main = 1 - es(t, 17, 0.8)
  const cr = es(t, 17.6, 0.8)
  return (
    <AbsoluteFill style={{ opacity: out }}>
      <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center', opacity: main }}>
        <div style={{ fontSize: 76, fontWeight: 800, letterSpacing: -1.5, textAlign: 'center', maxWidth: 1500, ...rise(es(t, 0.3, 1)) }}>{tagline}</div>
        <div style={{ marginTop: 80, ...rise(es(t, 6.3, 1)) }}><Wordmark size={120} /></div>
        <div style={{ marginTop: 40, display: 'flex', gap: 24, alignItems: 'center', fontSize: 32, ...rise(es(t, 7.4, 0.8)) }}>
          <span style={{ fontWeight: 800 }}>Team RAGnarok</span><span style={{ width: 8, height: 8, borderRadius: 99, background: color }} /><span style={{ color: C.muted }}>AI for Good Sandbox Hackathon 2026</span>
        </div>
        <div style={{ position: 'absolute', bottom: 190, fontSize: 21, color: C.muted, textAlign: 'center', opacity: es(t, 13, 1) }}>
          The crisis shown is fictional. Results come from a single exercise run and require expert review.
        </div>
      </AbsoluteFill>
      <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center', opacity: cr }}>
        <div style={{ fontFamily: MONO, fontSize: 18, letterSpacing: 6, color }}>CREDITS</div>
        <div style={{ marginTop: 26, maxWidth: 1500, textAlign: 'center', fontSize: 19, lineHeight: 1.7, color: '#c6d2e6' }}>
          {credits.map((c) => <div key={c}>{c}</div>)}
        </div>
        <div style={{ marginTop: 30, fontSize: 18, color: C.muted }}>Photos are illustrative and do not show the events of this fictional scenario.</div>
      </AbsoluteFill>
    </AbsoluteFill>
  )
}
