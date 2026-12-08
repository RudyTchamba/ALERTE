import { AbsoluteFill, Img, staticFile, useCurrentFrame } from 'remotion'
import { C, FPS, MONO } from './theme'

/** Cartes réelles (Natural Earth, domaine public) : projection équirectangulaire corrigée de la latitude. */
export interface GeoData {
  countries: { iso: string; name: string; type: string; coords: unknown }[]
  rivers: { name: string; type: string; coords: unknown }[]
  lakes: { name: string; type: string; coords: unknown }[]
}
export type Proj = (lon: number, lat: number) => [number, number]
export const projection = (lon0: number, lat0: number, k: number, cx = 960, cy = 540): Proj => {
  const c = Math.cos((lat0 * Math.PI) / 180)
  return (lon, lat) => [cx + (lon - lon0) * c * k, cy - (lat - lat0) * k]
}
const ring = (pts: number[][], p: Proj, close: boolean) =>
  pts.map(([lo, la], i) => { const [x, y] = p(lo, la); return `${i ? 'L' : 'M'}${x.toFixed(1)} ${y.toFixed(1)}` }).join('') + (close ? 'Z' : '')
export const geoPath = (type: string, coords: unknown, p: Proj): string => {
  if (type === 'Polygon') return (coords as number[][][]).map((r) => ring(r, p, true)).join('')
  if (type === 'MultiPolygon') return (coords as number[][][][]).flatMap((poly) => poly.map((r) => ring(r, p, true))).join('')
  if (type === 'LineString') return ring(coords as number[][], p, false)
  if (type === 'MultiLineString') return (coords as number[][][]).map((r) => ring(r, p, false)).join('')
  return ''
}

/** Photo plein cadre en Ken Burns, assombrie, avec sa mention de crédit. */
export const PhotoBG = ({ src, dim = 0.55, zoom = 0.08, dur = 10, credit, side = 'left' }: { src: string; dim?: number; zoom?: number; dur?: number; credit?: string; side?: 'left' | 'none' }) => {
  const k = Math.min(1, useCurrentFrame() / FPS / dur)
  return (
    <AbsoluteFill>
      <Img src={staticFile(src)} style={{ width: '100%', height: '100%', objectFit: 'cover', transform: `scale(${1.04 + zoom * k}) translateX(${-k * 1.2}%)` }} />
      <AbsoluteFill style={{ background: side === 'left' ? `linear-gradient(90deg, ${C.bg} 0%, ${C.bg}e6 30%, ${C.bg}${Math.round(dim * 255).toString(16).padStart(2, '0')} 70%)` : `${C.bg}${Math.round(dim * 255).toString(16).padStart(2, '0')}` }} />
      {credit && <div style={{ position: 'absolute', right: 26, bottom: 18, fontFamily: MONO, fontSize: 13, color: '#c6d2e6', opacity: 0.75, textAlign: 'right' }}>{credit}</div>}
    </AbsoluteFill>
  )
}
