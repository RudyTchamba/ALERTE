/**
 * Illustrations d'objectif de page : une image par fonctionnalité, dessinée avec les couleurs du thème.
 * Décoratives (aria-hidden) : l'objectif est toujours aussi écrit en texte à côté.
 */
import type { ReactElement, SVGProps } from 'react'

const B = 'var(--brand)', BS = 'var(--brand-soft)', A = 'var(--accent)', AS = 'var(--accent-soft)', OK = 'var(--ok)', OKS = 'var(--ok-soft)'
const S = 'var(--surface)', L = 'var(--border)', M = 'var(--text-muted)', N = 'var(--navy)', D = 'var(--danger)'
type P = SVGProps<SVGSVGElement>

const Frame = ({ children, bg = BS, ...p }: P & { bg?: string }) => (
  <svg viewBox="0 0 240 160" fill="none" aria-hidden {...p}>
    <rect x="6" y="6" width="228" height="148" rx="26" fill={bg} />
    <circle cx="206" cy="30" r="40" fill={S} opacity=".35" /><circle cx="30" cy="140" r="30" fill={S} opacity=".3" />
    {children}
  </svg>
)
const Line = ({ x, y, w, c = L }: { x: number; y: number; w: number; c?: string }) => <rect x={x} y={y} width={w} height="5" rx="2.5" fill={c} />
const Building = ({ x, y, c = B }: { x: number; y: number; c?: string }) => (
  <g><path d={`M${x} ${y + 9}h28l-14-10z`} fill={c} /><rect x={x + 2} y={y + 10} width="24" height="17" fill={S} stroke={c} strokeWidth="1.5" />
    {[5, 11, 17].map((dx) => <rect key={dx} x={x + 2 + dx} y={y + 13} width="3" height="11" fill={c} opacity=".55" />)}<rect x={x - 1} y={y + 27} width="30" height="3" rx="1" fill={c} /></g>
)
const Check = ({ x, y, c = OK }: { x: number; y: number; c?: string }) => <g><circle cx={x} cy={y} r="9" fill={c} /><path d={`M${x - 4} ${y}l3 3 5-6`} stroke={S} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" /></g>

/** Pays & institutions : une carte, des institutions reliées par leurs mandats. */
const Countries = (p: P) => (
  <Frame {...p}>
    <path d="M40 60c20-26 70-30 92-14s46 6 62 22 4 52-24 58-58 2-82-6-62-34-48-60z" fill={S} stroke={L} strokeWidth="1.5" />
    <g stroke={B} strokeWidth="1.5" strokeDasharray="4 4" opacity=".7"><path d="M78 92L126 64M126 64L168 98M78 92L168 98" /></g>
    <Building x={64} y={74} /><Building x={112} y={44} c={A} /><Building x={154} y={80} />
    <g transform="translate(176 22)"><path d="M14 0c8 0 14 6 14 14 0 10-14 24-14 24S0 24 0 14C0 6 6 0 14 0z" fill={A} /><circle cx="14" cy="14" r="5" fill={S} /></g>
  </Frame>
)
/** Bases de connaissances : les textes officiels, découpés en articles et retrouvés à la demande. */
const Knowledge = (p: P) => (
  <Frame {...p}>
    {[[44, 34, -8], [58, 30, -3]].map(([x, y, r]) => <rect key={x} x={x} y={y} width="70" height="92" rx="8" fill={S} stroke={L} transform={`rotate(${r} ${x + 35} ${y + 46})`} />)}
    <rect x="74" y="26" width="70" height="92" rx="8" fill={S} stroke={B} strokeWidth="1.5" />
    <rect x="82" y="36" width="26" height="6" rx="3" fill={B} />
    {[50, 60, 70, 88, 98].map((y, i) => <Line key={y} x={82} y={y} w={i === 2 ? 34 : 52} />)}
    <rect x="80" y="78" width="58" height="8" rx="3" fill={AS} /><Line x={83} y={79.5} w={44} c={A} />
    <circle cx="160" cy="100" r="20" fill={S} fillOpacity=".85" stroke={B} strokeWidth="4" /><path d="M174 114l18 18" stroke={B} strokeWidth="7" strokeLinecap="round" />
    <text x="152" y="105" fontSize="13" fontWeight="800" fill={A}>§</text>
  </Frame>
)
/** Agents : chaque institution jouée par une IA, avec son mandat pour seul guide. */
const Agents = (p: P) => (
  <Frame {...p}>
    <rect x="48" y="40" width="64" height="56" rx="16" fill={S} stroke={B} strokeWidth="2" />
    <path d="M80 40V28" stroke={B} strokeWidth="2" /><circle cx="80" cy="25" r="5" fill={A} />
    <circle cx="67" cy="64" r="6" fill={B} /><circle cx="93" cy="64" r="6" fill={B} /><path d="M68 81h24" stroke={B} strokeWidth="3" strokeLinecap="round" />
    <rect x="40" y="56" width="8" height="18" rx="3" fill={B} /><rect x="112" y="56" width="8" height="18" rx="3" fill={B} />
    <path d="M124 68h22" stroke={M} strokeWidth="1.5" strokeDasharray="3 3" />
    <Building x={150} y={50} />
    <rect x="60" y="104" width="120" height="26" rx="13" fill={S} stroke={L} /><Check x={76} y={117} c={B} /><Line x={92} y={114.5} w={74} c={M} />
  </Frame>
)
/** Accès aux connaissances : qui a le droit de lire quoi. */
const Access = (p: P) => (
  <Frame {...p}>
    {[30, 62, 94].map((y, i) => <g key={y}><rect x="30" y={y} width="50" height="26" rx="6" fill={S} stroke={L} /><Line x={38} y={y + 10} w={34} c={i === 1 ? A : B} /></g>)}
    <g stroke={B} strokeWidth="2"><path d="M80 43h36M80 75h36" /></g><path d="M80 107h22" stroke={D} strokeWidth="2" strokeDasharray="3 3" />
    <g transform="translate(104 100)"><circle cx="6" cy="7" r="8" fill={'var(--danger-soft)'} /><path d="M2 3l8 8M10 3l-8 8" stroke={D} strokeWidth="2" strokeLinecap="round" /></g>
    <rect x="116" y="38" width="44" height="44" rx="12" fill={B} /><path d="M129 58v-6a9 9 0 0118 0v6" stroke={S} strokeWidth="3" /><rect x="126" y="58" width="24" height="16" rx="3" fill={S} /><circle cx="138" cy="66" r="3" fill={B} />
    <path d="M160 60h16" stroke={B} strokeWidth="2" /><rect x="176" y="44" width="34" height="34" rx="10" fill={S} stroke={B} strokeWidth="2" /><circle cx="188" cy="58" r="3" fill={B} /><circle cx="198" cy="58" r="3" fill={B} /><path d="M187 68h12" stroke={B} strokeWidth="2" strokeLinecap="round" />
  </Frame>
)
/** Scénarios : une chronologie d'événements fictifs envoyés aux institutions. */
const Scenarios = (p: P) => (
  <Frame bg={AS} {...p}>
    <path d="M40 120H200" stroke={L} strokeWidth="3" strokeLinecap="round" />
    {[[56, 82], [104, 58], [152, 36]].map(([x, y], i) => (
      <g key={x}><path d={`M${x + 14} ${y + 30}V120`} stroke={i === 2 ? A : B} strokeWidth="2" strokeDasharray="3 3" />
        <rect x={x} y={y} width="56" height="30" rx="8" fill={S} stroke={i === 2 ? A : L} strokeWidth={i === 2 ? 2 : 1} />
        <rect x={x + 7} y={y + 7} width="18" height="5" rx="2.5" fill={i === 2 ? A : B} /><Line x={x + 7} y={y + 17} w={38} />
        <circle cx={x + 14} cy="120" r="6" fill={S} stroke={i === 2 ? A : B} strokeWidth="3" /></g>
    ))}
    <g transform="translate(26 28)"><circle cx="18" cy="18" r="18" fill={S} stroke={N} strokeWidth="2" /><path d="M18 8v10l7 5" stroke={N} strokeWidth="2.5" strokeLinecap="round" /></g>
  </Frame>
)
/** Exercices : un scénario + des agents → une partie prête à lancer. */
const Exercises = (p: P) => (
  <Frame {...p}>
    <rect x="34" y="34" width="70" height="92" rx="10" fill={S} stroke={L} />
    {[50, 72, 94].map((y, i) => <g key={y}>{i < 2 ? <Check x={50} y={y + 2} c={OK} /> : <circle cx="50" cy={y + 2} r="8" fill={S} stroke={B} strokeWidth="2" />}<Line x={64} y={y} w={30} c={i < 2 ? L : B} /></g>)}
    <path d="M112 80h20" stroke={B} strokeWidth="2.5" strokeLinecap="round" /><path d="M128 74l7 6-7 6" stroke={B} strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
    <rect x="144" y="46" width="62" height="68" rx="16" fill={B} />
    <path d="M166 66v28M166 66h20l-5 6 5 6h-20" stroke={S} strokeWidth="3" strokeLinejoin="round" />
    <circle cx="198" cy="50" r="9" fill={A} /><circle cx="198" cy="50" r="15" stroke={A} strokeOpacity=".4" />
  </Frame>
)
/** Salle de simulation : la crise en direct, les institutions qui se coordonnent. */
const Room = (p: P) => (
  <Frame bg={AS} {...p}>
    <rect x="30" y="26" width="180" height="108" rx="14" fill={N} />
    <g stroke={'#6d8cff'} strokeWidth="1.5" strokeOpacity=".7"><path d="M70 96L120 56L170 92M70 96L170 92M120 56L120 112" /></g>
    {[[70, 96], [120, 56], [170, 92], [120, 112]].map(([x, y], i) => <g key={i}><circle cx={x} cy={y} r="10" fill={N} stroke={i === 1 ? A : '#6d8cff'} strokeWidth="2.5" /><circle cx={x} cy={y} r="4" fill={i === 1 ? A : '#6d8cff'} /></g>)}
    <circle cx="120" cy="56" r="22" stroke={A} strokeOpacity=".5" strokeDasharray="3 4" />
    <rect x="40" y="34" width="48" height="16" rx="8" fill={D} /><circle cx="50" cy="42" r="3" fill={S} /><Line x={57} y={39.5} w={24} c={S} />
    <rect x="160" y="34" width="40" height="16" rx="5" fill={'#1b2850'} /><text x="166" y="46" fontSize="10" fontFamily="monospace" fill={S}>07:40</text>
  </Frame>
)
/** Lacunes : la pièce manquante du puzzle institutionnel, trouvée preuves à l'appui. */
const Gaps = (p: P) => (
  <Frame bg={'var(--danger-soft)'} {...p}>
    {[[44, 30], [92, 30], [44, 78], [92, 78]].map(([x, y], i) => i === 3
      ? <rect key={i} x={x} y={y} width="46" height="46" rx="6" fill="none" stroke={D} strokeWidth="2.5" strokeDasharray="5 4" />
      : <rect key={i} x={x} y={y} width="46" height="46" rx="6" fill={S} stroke={B} strokeWidth="1.5" />)}
    <circle cx="90" cy="53" r="7" fill={S} stroke={B} strokeWidth="1.5" /><circle cx="67" cy="77" r="7" fill={S} stroke={B} strokeWidth="1.5" />
    <circle cx="160" cy="90" r="26" fill={S} fillOpacity=".85" stroke={N} strokeWidth="5" /><path d="M179 109l22 22" stroke={N} strokeWidth="8" strokeLinecap="round" />
    <path d="M160 76v16M160 100v1" stroke={D} strokeWidth="4" strokeLinecap="round" />
  </Frame>
)
/** Carte des responsabilités : qui doit faire quoi, et les cases vides. */
const Matrix = (p: P) => (
  <Frame {...p}>
    <rect x="34" y="26" width="172" height="108" rx="12" fill={S} stroke={L} />
    {[0, 1, 2, 3].map((r) => [0, 1, 2, 3, 4].map((c) => {
      const x = 76 + c * 26, y = 50 + r * 21, empty = r === 2 && c === 3, two = r === 1 && (c === 1 || c === 2)
      return empty ? <circle key={`${r}${c}`} cx={x} cy={y} r="7" fill={'var(--danger-soft)'} stroke={D} strokeWidth="2" strokeDasharray="2 2" />
        : <circle key={`${r}${c}`} cx={x} cy={y} r={(r + c) % 3 === 0 || two ? 7 : 3} fill={two ? A : (r + c) % 3 === 0 ? B : L} />
    }))}
    {[50, 71, 92, 113].map((y) => <Line key={y} x={44} y={y - 2.5} w={20} c={M} />)}
    {[76, 102, 128, 154, 180].map((x) => <rect key={x} x={x - 7} y="32" width="14" height="5" rx="2.5" fill={B} opacity=".6" />)}
  </Frame>
)
/** Et si… ? : tester une réforme et voir ce qu'elle aurait changé. */
const WhatIf = (p: P) => (
  <Frame bg={OKS} {...p}>
    <circle cx="50" cy="80" r="12" fill={B} />
    <path d="M62 80c30 0 34-34 64-34M62 80c30 0 34 34 64 34" stroke={M} strokeWidth="3" fill="none" strokeLinecap="round" />
    <path d="M126 46h20" stroke={M} strokeWidth="3" strokeLinecap="round" /><path d="M126 114h20" stroke={OK} strokeWidth="3" strokeLinecap="round" />
    <rect x="148" y="32" width="58" height="28" rx="10" fill={S} stroke={L} /><path d="M160 46h34" stroke={D} strokeWidth="3" strokeLinecap="round" />
    <rect x="148" y="100" width="58" height="28" rx="10" fill={S} stroke={OK} strokeWidth="2" /><Check x={162} y={114} /><Line x={176} y={111.5} w={22} c={OK} />
    <text x="40" y="40" fontSize="30" fontWeight="800" fill={B} opacity=".8">?</text>
  </Frame>
)
/** Rapports : ce qu'on a appris, prêt à partager. */
const Reports = (p: P) => (
  <Frame {...p}>
    <rect x="56" y="22" width="92" height="116" rx="10" fill={S} stroke={L} />
    <rect x="66" y="34" width="44" height="7" rx="3.5" fill={N} /><Line x={66} y={48} w={70} /><Line x={66} y={58} w={56} />
    {[[72, 26], [86, 40], [100, 18], [114, 32]].map(([x, h], i) => <rect key={x} x={x} y={112 - h} width="10" height={h} rx="2" fill={i === 1 ? A : B} opacity={i === 1 ? 1 : 0.6} />)}
    <path d="M66 114h72" stroke={L} strokeWidth="1.5" />
    <rect x="148" y="70" width="50" height="50" rx="14" fill={B} /><path d="M173 82v22M164 96l9 9 9-9" stroke={S} strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />
  </Frame>
)
/** Audit & rejeu : le registre infalsifiable de tout ce qui s'est passé. */
const Audit = (p: P) => (
  <Frame {...p}>
    {[0, 1, 2, 3].map((i) => <g key={i}>
      <rect x={30 + i * 46} y="58" width="38" height="44" rx="8" fill={i === 3 ? B : S} stroke={B} strokeWidth="1.5" />
      <Line x={37 + i * 46} y={68} w={24} c={i === 3 ? S : B} /><Line x={37 + i * 46} y={80} w={18} c={i === 3 ? S : L} /><Line x={37 + i * 46} y={90} w={22} c={i === 3 ? S : L} />
      {i > 0 && <path d={`M${22 + i * 46} 80h8`} stroke={B} strokeWidth="3" />}
    </g>)}
    <g transform="translate(96 112)"><rect width="48" height="26" rx="13" fill={N} /><path d="M18 7v12l11-6z" fill={S} /></g>
    <g transform="translate(150 24)"><rect width="40" height="26" rx="8" fill={OKS} /><path d="M12 13l5 5 10-10" stroke={OK} strokeWidth="2.5" strokeLinecap="round" /></g>
  </Frame>
)
/** Évaluation : mesurer la qualité des agents et du moteur. */
const Evaluation = (p: P) => (
  <Frame bg={OKS} {...p}>
    <circle cx="96" cy="84" r="50" fill={S} stroke={L} strokeWidth="2" /><circle cx="96" cy="84" r="34" fill={BS} /><circle cx="96" cy="84" r="18" fill={S} /><circle cx="96" cy="84" r="7" fill={A} />
    <path d="M96 84l52-44" stroke={N} strokeWidth="3" strokeLinecap="round" /><path d="M148 40l10-2-2 10z" fill={N} />
    <rect x="156" y="88" width="52" height="40" rx="10" fill={S} stroke={L} /><text x="165" y="114" fontSize="16" fontWeight="800" fill={OK}>92%</text>
  </Frame>
)
/** Glossaire : les mots d'ALERTE expliqués simplement. */
const Glossary = (p: P) => (
  <Frame {...p}>
    <path d="M120 44c-20-12-50-14-74-8v86c24-6 54-4 74 8 20-12 50-14 74-8V36c-24-6-54-4-74 8z" fill={S} stroke={B} strokeWidth="2" />
    <path d="M120 44v86" stroke={B} strokeWidth="2" />
    <text x="62" y="76" fontSize="22" fontWeight="800" fill={B}>A</text><text x="84" y="76" fontSize="22" fontWeight="800" fill={A}>Z</text>
    {[88, 100].map((y) => <Line key={y} x={60} y={y} w={46} />)}{[60, 72, 84, 96].map((y, i) => <Line key={y} x={134} y={y} w={i % 2 ? 36 : 46} c={i === 0 ? B : L} />)}
  </Frame>
)
/** Jetons d'accès : donner à chacun la bonne clé, ni plus ni moins. */
const Tokens = (p: P) => (
  <Frame bg={AS} {...p}>
    <circle cx="80" cy="80" r="28" fill={S} stroke={N} strokeWidth="5" /><circle cx="80" cy="80" r="9" fill={AS} stroke={N} strokeWidth="3" />
    <path d="M108 80h72v18M160 80v12" stroke={N} strokeWidth="7" strokeLinecap="round" strokeLinejoin="round" />
    <path d="M176 30l22 8v16c0 14-10 22-22 26-12-4-22-12-22-26V38z" fill={B} /><path d="M168 54l6 6 11-12" stroke={S} strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />
  </Frame>
)
/** Architecture : comment ALERTE est construit, couche par couche. */
const Architecture = (p: P) => (
  <Frame {...p}>
    {[[0, N], [1, B], [2, A]].map(([i, c]) => {
      const y = 104 - (i as number) * 30
      return <g key={i as number}><path d={`M120 ${y - 16}l70 18-70 18-70-18z`} fill={c as string} opacity={i === 0 ? 1 : 0.9} /><path d={`M50 ${y + 2}v6l70 18 70-18v-6`} fill={c as string} opacity=".45" /></g>
    })}
  </Frame>
)

export const PAGE_ART: Record<string, (p: P) => ReactElement> = {
  countries: Countries, knowledge: Knowledge, agents: Agents, access: Access, scenarios: Scenarios, exercises: Exercises, room: Room,
  gaps: Gaps, matrix: Matrix, whatif: WhatIf, reports: Reports, audit: Audit, evaluation: Evaluation, glossary: Glossary, tokens: Tokens, architecture: Architecture,
}
export type PageKey = keyof typeof PAGE_ART
