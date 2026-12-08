import type { ReactNode } from 'react'
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from 'remotion'
import { C, MONO, SANS } from './theme'

/** Variables de couleur du thème sombre d'ALERTE (pour réutiliser telles quelles les illustrations de l'application). */
const APP_VARS = {
  '--bg': '#0b1220', '--surface': '#121b2d', '--surface-2': '#182339', '--border': '#243150', '--text': '#e7edf7', '--text-muted': '#94a3bd',
  '--brand': '#6d8cff', '--brand-soft': '#1b2850', '--accent': '#ff8257', '--accent-soft': '#3a1f17', '--ok': '#3ccf91', '--ok-soft': '#0f2c22',
  '--danger': '#ff6b63', '--danger-soft': '#3a1618', '--navy': '#050a14', '--font-sans': 'Jakarta, system-ui, sans-serif',
} as React.CSSProperties

export const ease = (f: number, a: number, b: number) => interpolate(f, [a, b], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: (t) => 1 - Math.pow(1 - t, 3) })

/** Bandeau permanent : le scénario est fictif. Toujours visible, jamais masqué. */
export const FictionBanner = ({ label }: { label: string }) => {
  const f = useCurrentFrame()
  return (
    <div style={{ position: 'absolute', top: 36, left: 0, right: 0, display: 'flex', justifyContent: 'center', opacity: ease(f, 6, 30) }}>
      <div style={{ fontFamily: MONO, fontSize: 18, letterSpacing: 4, color: C.accent, border: `1px solid ${C.accent}66`, background: '#ff82570f', padding: '8px 18px', borderRadius: 999 }}>
        ● {label}
      </div>
    </div>
  )
}

/** Grille de points + vignettage : le « plateau » commun aux deux films. */
export const Stage = ({ children }: { children: ReactNode }) => (
  <AbsoluteFill style={{ background: `radial-gradient(ellipse at 50% 45%, ${C.navy} 0%, ${C.bg} 70%)`, fontFamily: SANS, color: C.ink, ...APP_VARS }}>
    <AbsoluteFill style={{ backgroundImage: `radial-gradient(${C.line} 1.2px, transparent 1.2px)`, backgroundSize: '36px 36px', opacity: 0.45 }} />
    {children}
    <AbsoluteFill style={{ boxShadow: 'inset 0 0 280px 60px #000a', pointerEvents: 'none' }} />
  </AbsoluteFill>
)

export interface Cue { from: number; to: number; text: string }
/** Sous-titres anglais (mêmes repères que le fichier .srt). */
export const Subtitles = ({ cues }: { cues: Cue[] }) => {
  const f = useCurrentFrame()
  const { fps } = useVideoConfig()
  const t = f / fps
  const cue = cues.find((c) => t >= c.from && t < c.to)
  if (!cue) return null
  const o = Math.min(ease(f, cue.from * fps, cue.from * fps + 6), 1 - ease(f, cue.to * fps - 6, cue.to * fps))
  return (
    <div style={{ position: 'absolute', bottom: 70, left: 0, right: 0, display: 'flex', justifyContent: 'center', opacity: o }}>
      <div style={{ maxWidth: 1300, textAlign: 'center', fontSize: 38, lineHeight: 1.35, fontWeight: 600, color: '#fff', background: '#000b', padding: '10px 26px', borderRadius: 12 }}>{cue.text}</div>
    </div>
  )
}
