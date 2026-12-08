import type { ReactNode } from 'react'
import { AbsoluteFill } from 'remotion'
import { Bot, CheckCircle2, ChevronRight, FileText, Pause, Play, Rocket, Search, ShieldCheck, Sparkles, XCircle } from 'lucide-react'
import { es, type CrisisEvent, type Inst, type Results } from './scenes'
import { C, MONO } from './theme'

/**
 * Illustrations animées de l'interface ALERTE (partie démonstration), alimentées par les données réelles
 * des exercices : institutions, documents, événements, destinataires, décisions. Chaque écran porte la mention
 * « interface illustration » : ce ne sont pas des captures.
 */

export interface FeedItem { time: string; inst: string; action: string; ok: boolean; translated?: boolean }
export interface MockData { country: string; scenario: string; docs: string[]; recipients: string[][]; feed: FeedItem[] }
export interface MockCtx { lt: number; insts: Inst[]; events: CrisisEvent[]; results: Results; data: MockData; color: string }

const P = { bg: '#0b1220', card: '#121b2d', line: '#243150', soft: '#1a2540' }
const pop = (v: number) => ({ opacity: v, transform: `translateY(${(1 - v) * 14}px) scale(${0.96 + 0.04 * v})` })

/** Barre d'application (reprend l'en-tête d'ALERTE). */
const AppBar = ({ active, tabs, tab }: { active: 0 | 1 | 2; tabs: string[]; tab: number }) => (
  <div style={{ borderBottom: `1px solid ${P.line}` }}>
    <div style={{ height: 52, display: 'flex', alignItems: 'center', gap: 28, padding: '0 26px' }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 9, fontWeight: 800, letterSpacing: 2, fontSize: 17 }}>
        <span style={{ width: 16, height: 16, borderRadius: 99, border: `3px solid ${C.brand}`, display: 'grid', placeItems: 'center' }}><span style={{ width: 6, height: 6, borderRadius: 99, background: C.accent }} /></span>ALERTE
      </div>
      {['Prepare', 'Play', 'Analyse'].map((n, i) => (
        <div key={n} style={{ fontSize: 15, fontWeight: 600, color: i === active ? C.brand : C.muted, borderBottom: i === active ? `2px solid ${C.brand}` : '2px solid transparent', padding: '15px 0' }}>{n}</div>
      ))}
      <div style={{ flex: 1 }} />
      <div style={{ fontSize: 13, color: C.accent, border: `1px solid ${C.accent}55`, borderRadius: 99, padding: '4px 12px' }}>Fictional exercise · not a real alert</div>
    </div>
    <div style={{ display: 'flex', gap: 8, padding: '0 22px 10px' }}>
      {tabs.map((t, i) => <div key={t} style={{ fontSize: 13.5, padding: '5px 12px', borderRadius: 8, background: i === tab ? `${C.brand}26` : 'transparent', color: i === tab ? C.brand : C.muted }}>{t}</div>)}
    </div>
  </div>
)

const Panel = ({ title, right, children, style }: { title: string; right?: ReactNode; children: ReactNode; style?: React.CSSProperties }) => (
  <div style={{ background: P.card, border: `1px solid ${P.line}`, borderRadius: 16, padding: 18, minWidth: 0, ...style }}>
    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 12 }}>
      <div style={{ fontSize: 15, fontWeight: 800 }}>{title}</div>{right}
    </div>
    {children}
  </div>
)

const Chip = ({ children, color = C.brand, style }: { children: ReactNode; color?: string; style?: React.CSSProperties }) => (
  <span style={{ display: 'inline-flex', alignItems: 'center', gap: 5, fontFamily: MONO, fontSize: 12.5, fontWeight: 700, padding: '3px 9px', borderRadius: 99, background: `${color}22`, color, whiteSpace: 'nowrap', ...style }}>{children}</span>
)

/** Pointeur de souris animé (positions clés en secondes, clic optionnel). */
const Cursor = ({ lt, keys }: { lt: number; keys: { t: number; x: number; y: number; click?: boolean }[] }) => {
  let x = keys[0].x, y = keys[0].y, ripple = -1
  for (let i = 0; i < keys.length; i++) {
    const k = keys[i], n = keys[i + 1]
    if (lt >= k.t) { x = k.x; y = k.y; if (k.click && lt - k.t < 0.6) ripple = (lt - k.t) / 0.6 }
    if (n && lt >= k.t && lt < n.t) { const v = es(lt, k.t, n.t - k.t); x = k.x + (n.x - k.x) * v; y = k.y + (n.y - k.y) * v }
  }
  if (lt < keys[0].t - 0.3) return null
  return (
    <div style={{ position: 'absolute', left: x, top: y, zIndex: 20, pointerEvents: 'none' }}>
      {ripple >= 0 && <div style={{ position: 'absolute', left: -22 * (0.4 + ripple), top: -22 * (0.4 + ripple), width: 44 * (0.4 + ripple), height: 44 * (0.4 + ripple), borderRadius: 99, border: `2px solid ${C.brand}`, opacity: 1 - ripple }} />}
      <svg width="26" height="30" viewBox="0 0 26 30" style={{ filter: 'drop-shadow(0 3px 6px #000a)' }}><path d="M2 2 L2 24 L8 18 L12 28 L16 26 L12 16 L21 16 Z" fill="#fff" stroke="#0b1220" strokeWidth="1.6" /></svg>
    </div>
  )
}

const Tag = () => <div style={{ position: 'absolute', right: 16, bottom: 12, fontFamily: MONO, fontSize: 12, letterSpacing: 2, color: C.muted, opacity: 0.8 }}>INTERFACE ILLUSTRATION · REAL EXERCISE DATA</div>

/* 1 · Studio : institutions et corpus indexé */
export const StudioMock = ({ lt, insts, data }: MockCtx) => {
  const stages = ['uploaded', 'extracting', 'chunking', 'indexing', 'indexed']
  return (
    <AbsoluteFill style={{ background: P.bg }}>
      <AppBar active={0} tabs={['Countries & institutions', 'Knowledge bases', 'Agents', 'Knowledge access', 'Scenarios']} tab={lt < 5 ? 0 : 1} />
      <div style={{ display: 'flex', gap: 18, padding: 22 }}>
        <Panel title={`Institutions · ${data.country}`} right={<Chip>{insts.length}</Chip>} style={{ width: 430 }}>
          {insts.map((s, i) => (
            <div key={s.code} style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '8px 4px', borderTop: i ? `1px solid ${P.line}` : 'none', ...pop(es(lt, 0.4 + i * 0.25, 0.4)) }}>
              <Chip>{s.code}</Chip><span style={{ fontSize: 13.5, flex: 1, color: '#c6d2e6', overflow: 'hidden', whiteSpace: 'nowrap', textOverflow: 'ellipsis' }}>{s.name}</span>
              <span style={{ fontSize: 11.5, color: C.ok }}>mandate</span>
            </div>
          ))}
        </Panel>
        <Panel title="Knowledge base · reference texts" right={<div style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 12.5, color: C.muted }}><Search size={14} /> lexical + vector search</div>} style={{ flex: 1 }}>
          {data.docs.map((d, i) => {
            const p = Math.min(1, Math.max(0, (lt - 2.2 - i * 0.7) / 3))
            const st = stages[Math.min(4, Math.floor(p * 4.999))]
            const done = p >= 1
            return (
              <div key={d} style={{ padding: '10px 4px', borderTop: i ? `1px solid ${P.line}` : 'none', ...pop(es(lt, 1.4 + i * 0.3, 0.4)) }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                  <FileText size={17} color={C.accent} />
                  <span style={{ flex: 1, minWidth: 0, fontSize: 14, overflow: 'hidden', whiteSpace: 'nowrap', textOverflow: 'ellipsis' }}>{d}</span>
                  <Chip color={done ? C.ok : C.brand}>{done ? <CheckCircle2 size={12} /> : null}{st}</Chip>
                </div>
                <div style={{ marginTop: 7, height: 4, borderRadius: 4, background: P.soft }}><div style={{ height: 4, borderRadius: 4, width: `${p * 100}%`, background: done ? C.ok : C.brand }} /></div>
              </div>
            )
          })}
          <div style={{ marginTop: 14, fontSize: 13, color: C.muted, opacity: es(lt, 7.5, 0.6) }}>Each text is split into articles and passages. Agents may only cite what is here.</div>
        </Panel>
      </div>
      <Tag />
    </AbsoluteFill>
  )
}

/* 2 · Éditeur de scénario */
export const ScenarioMock = ({ lt, insts, events, data }: MockCtx) => {
  const n = events.length
  return (
    <AbsoluteFill style={{ background: P.bg }}>
      <AppBar active={0} tabs={['Countries & institutions', 'Knowledge bases', 'Agents', 'Knowledge access', 'Scenarios']} tab={4} />
      <div style={{ display: 'flex', gap: 18, padding: 22 }}>
        <Panel title={data.scenario} right={<Chip color={C.accent}>{n} events</Chip>} style={{ flex: 1 }}>
          {events.map((e, i) => {
            const v = es(lt, 0.6 + i * 1.1, 0.55)
            const I = e.icon
            return (
              <div key={e.time} style={{ display: 'flex', gap: 12, alignItems: 'center', padding: '9px 12px', marginTop: i ? 8 : 0, borderRadius: 12, background: P.soft, border: `1px solid ${P.line}`,
                opacity: v, transform: `translateX(${(1 - v) * 80}px) rotate(${(1 - v) * 2}deg)`, boxShadow: v < 1 ? '0 18px 40px #0008' : 'none' }}>
                <Chip color={C.accent}>{e.time}</Chip><I size={16} color={C.muted} />
                <span style={{ fontSize: 14.5, fontWeight: 700, width: 250 }}>{e.title}</span>
                <div style={{ display: 'flex', gap: 5, flexWrap: 'wrap', flex: 1 }}>
                  {(data.recipients[i] ?? []).map((r, k) => <Chip key={r} style={{ fontSize: 11, ...pop(es(lt, 1.2 + i * 1.1 + k * 0.15, 0.3)) }}>{r}</Chip>)}
                </div>
              </div>
            )
          })}
        </Panel>
        <Panel title="Who receives what" style={{ width: 400 }}>
          <div style={{ display: 'grid', gridTemplateColumns: `90px repeat(${n}, 1fr)`, gap: 6, fontFamily: MONO, fontSize: 11.5 }}>
            <span />{events.map((e) => <span key={e.time} style={{ color: C.muted, textAlign: 'center' }}>{e.time.split(' ')[1]}</span>)}
            {insts.map((s) => [
              <span key={s.code} style={{ color: '#c6d2e6' }}>{s.code}</span>,
              ...events.map((e, i) => {
                const on = (data.recipients[i] ?? []).includes(s.code)
                const v = on ? es(lt, 1.4 + i * 1.1, 0.4) : 0
                return <span key={s.code + e.time} style={{ display: 'grid', placeItems: 'center' }}><span style={{ width: 13, height: 13, borderRadius: 99, background: v > 0.5 ? C.brand : 'transparent', border: `1.5px solid ${v > 0.5 ? C.brand : P.line}`, transform: `scale(${0.6 + 0.4 * v})` }} /></span>
              }),
            ])}
          </div>
          <div style={{ marginTop: 16, fontSize: 13, color: C.muted, opacity: es(lt, 6, 0.6) }}>Each event also states what the recipients are expected to decide.</div>
        </Panel>
      </div>
      <Cursor lt={lt} keys={[{ t: 0.2, x: 1200, y: 640 }, { t: 0.7, x: 700, y: 140, click: true }, { t: 2.2, x: 760, y: 200 }, { t: 5.5, x: 760, y: 420 }]} />
      <Tag />
    </AbsoluteFill>
  )
}

/* 3 · Cockpit d'exercice : sièges, agents, préparation, lancement */
export const LaunchMock = ({ lt, insts }: MockCtx) => {
  const checks = ['Scenario complete', 'Every seat has an agent', 'Knowledge access granted', 'Corpus indexed', 'Ledger ready']
  const launched = lt >= 10.4
  return (
    <AbsoluteFill style={{ background: P.bg }}>
      <AppBar active={1} tabs={['Exercises', 'Simulation room']} tab={0} />
      <div style={{ display: 'flex', gap: 18, padding: 22 }}>
        <Panel title="Seats" right={<Chip color={launched ? C.ok : C.muted}>{launched ? '● running' : 'ready'}</Chip>} style={{ flex: 1 }}>
          {insts.map((s, i) => {
            const v = es(lt, 0.8 + i * 0.45, 0.4)
            return (
              <div key={s.code} style={{ display: 'flex', alignItems: 'center', gap: 12, padding: '7px 4px', borderTop: i ? `1px solid ${P.line}` : 'none' }}>
                <Chip>{s.code}</Chip><span style={{ fontSize: 13.5, width: 330, color: '#c6d2e6', overflow: 'hidden', whiteSpace: 'nowrap', textOverflow: 'ellipsis' }}>{s.name}</span>
                <span style={{ display: 'flex', alignItems: 'center', gap: 7, fontSize: 13, ...pop(v) }}><Bot size={16} color={C.brand} /> AI agent · own mandate and texts</span>
              </div>
            )
          })}
        </Panel>
        <Panel title="Readiness" style={{ width: 400 }}>
          {checks.map((c, i) => {
            const v = es(lt, 4.6 + i * 0.6, 0.35)
            return (
              <div key={c} style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '8px 0', fontSize: 14.5 }}>
                <CheckCircle2 size={19} color={v > 0.5 ? C.ok : P.line} style={{ transform: `scale(${0.7 + 0.3 * v})` }} /><span style={{ color: v > 0.5 ? C.ink : C.muted }}>{c}</span>
              </div>
            )
          })}
          <div style={{ marginTop: 16, height: 50, borderRadius: 12, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 10, fontSize: 16, fontWeight: 800,
            background: launched ? C.ok : C.brand, color: P.bg, boxShadow: lt > 8 && !launched ? `0 0 0 ${4 + 3 * Math.sin(lt * 6)}px ${C.brand}44` : 'none', opacity: 0.4 + 0.6 * es(lt, 7.6, 0.4) }}>
            <Rocket size={18} /> {launched ? 'Exercise running' : 'Launch exercise'}
          </div>
          <div style={{ marginTop: 12, display: 'flex', gap: 8, alignItems: 'center', fontSize: 13, color: C.ok, opacity: es(lt, 10.8, 0.5) }}><ShieldCheck size={15} /> Snapshot sealed · ledger opened</div>
        </Panel>
      </div>
      <Cursor lt={lt} keys={[{ t: 7.4, x: 700, y: 600 }, { t: 9.8, x: 1110, y: 540 }, { t: 10.3, x: 1110, y: 540, click: true }, { t: 12, x: 1080, y: 600 }]} />
      <Tag />
    </AbsoluteFill>
  )
}

/* 4 · Salle de simulation : constellation et fil des décisions */
export const RoomMock = ({ lt, insts, data, color }: MockCtx) => {
  const W = 520, H = 440, cx = W / 2, cy = H / 2
  const pos = Object.fromEntries(insts.map((s, i) => { const a = -Math.PI / 2 + (i / insts.length) * Math.PI * 2; return [s.code, { x: cx + 205 * Math.cos(a), y: cy + 170 * Math.sin(a) }] }))
  const step = 1.6, start = 1.2
  const idx = Math.floor((lt - start) / step)
  const cur = data.feed[Math.max(0, Math.min(data.feed.length - 1, idx))]
  return (
    <AbsoluteFill style={{ background: P.bg }}>
      <AppBar active={1} tabs={['Exercises', 'Simulation room']} tab={1} />
      <div style={{ display: 'flex', gap: 18, padding: 22 }}>
        <Panel title="Flow of the exercise" right={<Chip color={C.ok}>● live · {idx >= 0 ? cur.time : 'D1 00:00'}</Chip>} style={{ width: W + 36 }}>
          <svg width={W} height={H}>
            {insts.map((s) => <line key={s.code} x1={cx} y1={cy} x2={pos[s.code].x} y2={pos[s.code].y} stroke={P.line} strokeWidth={1.5} />)}
            {data.feed.map((f, i) => {
              const t0 = start + i * step, k = (lt - t0) / 1.1
              if (k < 0 || k > 1 || !pos[f.inst]) return null
              const p = pos[f.inst], x = cx + (p.x - cx) * k, y = cy + (p.y - cy) * k
              return <g key={i}><circle cx={x} cy={y} r={7} fill={color} /><circle cx={x} cy={y} r={16} fill={color} opacity={0.25} /></g>
            })}
            <circle cx={cx} cy={cy} r={34} fill={P.soft} stroke={C.brand} strokeWidth={2} />
            <text x={cx} y={cy + 5} textAnchor="middle" fontSize={12} fontFamily={MONO} fill={C.muted}>SCENARIO</text>
            {insts.map((s) => {
              const active = idx >= 0 && cur.inst === s.code && lt - (start + idx * step) < 1.5
              const n = data.feed.filter((f, i) => f.inst === s.code && start + i * step + 1.1 <= lt).length
              return (
                <g key={s.code} opacity={active || idx < 0 ? 1 : 0.75}>
                  <circle cx={pos[s.code].x} cy={pos[s.code].y} r={active ? 36 : 32} fill={P.card} stroke={active ? color : C.brand} strokeWidth={active ? 3.5 : 2} />
                  <text x={pos[s.code].x} y={pos[s.code].y + 5} textAnchor="middle" fontSize={s.code.length > 6 ? 11 : 13} fontWeight={700} fontFamily={MONO} fill={C.ink}>{s.code}</text>
                  {n > 0 && <><circle cx={pos[s.code].x + 26} cy={pos[s.code].y - 24} r={11} fill={C.accent} /><text x={pos[s.code].x + 26} y={pos[s.code].y - 20} textAnchor="middle" fontSize={12} fontWeight={800} fill={P.bg}>{n}</text></>}
                </g>
              )
            })}
          </svg>
        </Panel>
        <Panel title="Decisions, as they happen" right={<span style={{ fontSize: 12, color: C.muted }}>{data.feed.some((f) => f.translated) ? 'translated from French' : ''}</span>} style={{ flex: 1, overflow: 'hidden' }}>
          {data.feed.map((f, i) => {
            const v = es(lt, start + i * step + 1.0, 0.4)
            if (v === 0) return null
            return (
              <div key={i} style={{ padding: '9px 10px', marginBottom: 8, borderRadius: 12, background: P.soft, border: `1px solid ${i === idx ? color : P.line}`, ...pop(v) }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                  <Chip>{f.inst}</Chip><span style={{ fontFamily: MONO, fontSize: 12, color: C.muted }}>{f.time}</span><div style={{ flex: 1 }} />
                  {f.ok ? <Chip color={C.ok}><CheckCircle2 size={12} /> citation found</Chip> : <Chip color={C.danger}><XCircle size={12} /> not verified</Chip>}
                </div>
                <div style={{ marginTop: 5, fontSize: 14, lineHeight: 1.35 }}>{f.action}</div>
              </div>
            )
          }).filter(Boolean).slice(-4)}
        </Panel>
      </div>
      <Tag />
    </AbsoluteFill>
  )
}

/* 5 · Rejeu guidé et débriefing */
export const ReplayMock = ({ lt, data, results, color }: MockCtx) => {
  const items = data.feed.slice(0, 4)
  const k = Math.max(0, Math.min(items.length - 1, Math.floor(lt / 2.2)))
  const it = items[k]
  return (
    <AbsoluteFill style={{ background: P.bg }}>
      <AppBar active={2} tabs={['Gaps', 'Responsibilities', 'What-if', 'Reports']} tab={0} />
      <div style={{ display: 'flex', gap: 18, padding: 22 }}>
        <Panel title="Guided replay" right={<Chip color={color}><Sparkles size={12} /> story mode</Chip>} style={{ width: 600 }}>
          <div style={{ height: 230, borderRadius: 14, background: `linear-gradient(135deg, ${P.soft}, ${P.bg})`, border: `1px solid ${P.line}`, padding: 22, position: 'relative' }}>
            <div key={k} style={pop(es(lt, k * 2.2, 0.5))}>
              <div style={{ fontFamily: MONO, fontSize: 13, color }}>STEP {k + 1}/{items.length} · {it.time}</div>
              <div style={{ marginTop: 12, display: 'flex', gap: 8, alignItems: 'center' }}><Chip>{it.inst}</Chip><ChevronRight size={16} color={C.muted} /><span style={{ fontSize: 13, color: C.muted }}>decides</span></div>
              <div style={{ marginTop: 10, fontSize: 21, fontWeight: 700, lineHeight: 1.35 }}>{it.action}</div>
            </div>
          </div>
          <div style={{ marginTop: 14, display: 'flex', alignItems: 'center', gap: 12 }}>
            <div style={{ width: 40, height: 40, borderRadius: 99, background: C.brand, display: 'grid', placeItems: 'center' }}>{lt < 8.8 ? <Pause size={18} color={P.bg} /> : <Play size={18} color={P.bg} />}</div>
            <div style={{ flex: 1, height: 5, borderRadius: 5, background: P.soft }}><div style={{ height: 5, borderRadius: 5, background: color, width: `${Math.min(1, lt / 8.8) * 100}%` }} /></div>
          </div>
        </Panel>
        <Panel title="End-of-exercise debrief" right={<Chip color={C.muted}>{results.exercise}</Chip>} style={{ flex: 1 }}>
          <div style={{ display: 'flex', gap: 10 }}>
            {[[`${results.decisions}`, 'decisions', C.brand], [`${results.verified}/${results.decisions}`, 'quote found', C.ok], [`${results.gaps}`, 'gaps proposed', C.accent]].map(([n, l, c], i) => (
              <div key={l} style={{ flex: 1, padding: 12, borderRadius: 12, background: P.soft, ...pop(es(lt, 4 + i * 0.4, 0.4)) }}>
                <div style={{ fontSize: 30, fontWeight: 800, color: c }}>{n}</div><div style={{ fontSize: 12.5, color: C.muted }}>{l}</div>
              </div>
            ))}
          </div>
          {results.gapTitles.map((g, i) => (
            <div key={g} style={{ marginTop: 10, display: 'flex', gap: 10, alignItems: 'center', padding: '9px 12px', borderRadius: 10, border: `1px solid ${P.line}`, fontSize: 13.5, ...pop(es(lt, 6 + i * 0.5, 0.4)) }}>
              <span style={{ flex: 1 }}>{g}</span><Chip color={C.accent}>proposed</Chip>
            </div>
          ))}
        </Panel>
      </div>
      <Tag />
    </AbsoluteFill>
  )
}

export const MOCKS: Record<string, (c: MockCtx) => ReactNode> = { studio: StudioMock, scenario: ScenarioMock, launch: LaunchMock, room: RoomMock, replay: ReplayMock }
