import { useEffect, useState } from 'react'
import { createPortal } from 'react-dom'
import { useTranslation } from 'react-i18next'
import { ArrowLeft, ArrowRight, X } from 'lucide-react'
import { localGet, localSet } from '@/lib/storage'
import { cn } from '@/lib/cn'
import { Button } from '@/components/ui'
import { AnalyseIllustration, HeroIllustration, PlayIllustration, PrepareIllustration } from './illustrations'

const KEY = 'alerte.welcomed'
const ART = [HeroIllustration, PrepareIllustration, PlayIllustration, AnalyseIllustration]
const OPEN_EVENT = 'alerte:welcome'

/** Rouvre la présentation (menu « ⋯ »). */
export function openWelcome() { window.dispatchEvent(new Event(OPEN_EVENT)) }

/** Présentation au premier lancement : quatre écrans illustrés, clavier (← → Échap), jamais imposée deux fois. */
export function WelcomeTour() {
  const { t } = useTranslation()
  const [open, setOpen] = useState(() => !localGet(KEY))
  const [i, setI] = useState(0)
  const slides = t('home.welcome.slides', { returnObjects: true }) as { t: string; b: string }[]
  const n = Array.isArray(slides) ? slides.length : 0
  const close = () => { localSet(KEY, '1'); setOpen(false); setI(0) }
  useEffect(() => {
    const h = () => { setI(0); setOpen(true) }
    window.addEventListener(OPEN_EVENT, h)
    return () => window.removeEventListener(OPEN_EVENT, h)
  }, [])
  useEffect(() => {
    if (!open) return
    const h = (e: KeyboardEvent) => {
      if (e.key === 'Escape') close()
      else if (e.key === 'ArrowRight') setI((x) => Math.min(n - 1, x + 1))
      else if (e.key === 'ArrowLeft') setI((x) => Math.max(0, x - 1))
    }
    window.addEventListener('keydown', h)
    return () => window.removeEventListener('keydown', h)
  })
  if (!open || n === 0) return null
  const Art = ART[i] ?? HeroIllustration
  const last = i === n - 1
  return createPortal(
    <div className="fade-in fixed inset-0 z-[110] grid place-items-center bg-[color-mix(in_srgb,var(--navy)_55%,transparent)] p-4 backdrop-blur-sm">
      <div role="dialog" aria-modal="true" aria-label={t('home.welcome.title')} className="dialog-in w-full max-w-2xl overflow-hidden rounded-3xl bg-surface shadow-[var(--shadow-lg)]">
        <div className="relative grid h-64 place-items-center bg-gradient-to-br from-[var(--brand-soft)] to-[var(--surface-2)]">
          <div aria-hidden className="bg-dots absolute inset-0 opacity-50" />
          <Art key={i} className="rise relative h-56 w-auto max-w-[80%]" />
          <button type="button" onClick={close} aria-label={t('home.welcome.skip')} className="absolute top-4 right-4 grid h-9 w-9 place-items-center rounded-full bg-surface/80 text-muted hover:text-ink"><X className="h-5 w-5" aria-hidden /></button>
        </div>
        <div className="p-8">
          <p className="mb-2 text-xs font-semibold text-accent">{t('home.welcome.title')} · {i + 1}/{n}</p>
          <h2 key={`h${i}`} className="rise mb-3 text-2xl font-extrabold">{slides[i].t}</h2>
          <p key={`b${i}`} className="rise min-h-[4.5rem] text-muted" style={{ ['--d' as string]: '60ms' }}>{slides[i].b}</p>
          <div className="mt-6 flex items-center justify-between gap-3">
            <div className="flex gap-1.5" aria-hidden>
              {slides.map((_, k) => <button key={k} type="button" tabIndex={-1} aria-label={`${k + 1}/${n}`} onClick={() => setI(k)} className={cn('h-2 rounded-full transition-all', k === i ? 'w-6 bg-brand' : 'w-2 bg-line')} />)}
            </div>
            <div className="flex gap-2">
              {i > 0 ? <Button onClick={() => setI(i - 1)} icon={<ArrowLeft className="h-4 w-4" aria-hidden />}>{t('home.welcome.back')}</Button> : <Button variant="ghost" onClick={close}>{t('home.welcome.skip')}</Button>}
              <Button variant="primary" data-autofocus onClick={() => (last ? close() : setI(i + 1))}>{last ? t('home.welcome.start') : <>{t('home.welcome.next')}<ArrowRight className="h-4 w-4" aria-hidden /></>}</Button>
            </div>
          </div>
        </div>
      </div>
    </div>,
    document.body,
  )
}
