import { useState, type HTMLAttributes, type ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { localGet, localSet } from '@/lib/storage'
import { PAGE_ART, type PageKey } from '@/components/pageArt'
import { cn } from '@/lib/cn'
import { InfoTip } from './InfoTip'

export function Card({ className, ...p }: HTMLAttributes<HTMLDivElement>) {
  return <div className={cn('panel p-5', className)} {...p} />
}

export function PageHeader({ title, description, actions, eyebrow, term, intro }: { title: ReactNode; description?: ReactNode; actions?: ReactNode; eyebrow?: ReactNode; term?: string; intro?: PageKey }) {
  const { t } = useTranslation()
  const storeKey = `alerte.intro.${intro}`
  const [open, setOpen] = useState(() => !!intro && localGet(storeKey) !== 'hidden')
  const toggle = (v: boolean) => { setOpen(v); if (intro) localSet(storeKey, v ? 'shown' : 'hidden') }
  const Art = intro ? PAGE_ART[intro] : null
  const heading = (
    <>
      {eyebrow && <p className="eyebrow mb-1">{eyebrow}</p>}
      <h1 className="text-2xl font-bold sm:text-[2rem]">{title}{term && <InfoTip term={term} />}</h1>
      {description && <p className="mt-2 max-w-3xl text-base text-muted">{description}</p>}
    </>
  )
  if (Art && open) {
    const points = t(`intro.${intro}.points`, { returnObjects: true }) as string[]
    return (
      <div className="rise mb-8 overflow-hidden rounded-3xl border border-line bg-surface shadow-[var(--shadow)]">
        <div className="grid md:grid-cols-[minmax(0,1fr)_19rem] lg:grid-cols-[minmax(0,1fr)_22rem]">
          <div className="min-w-0 p-6 sm:p-8">
            <div className="flex flex-wrap items-start justify-between gap-4"><div className="min-w-0">{heading}</div>{actions && <div className="flex flex-wrap gap-2">{actions}</div>}</div>
            <div className="mt-6 border-t border-line pt-5">
              <p className="mb-1 text-xs font-semibold text-accent">{t('intro.ui.goal')}</p>
              <p className="mb-4 font-semibold">{t(`intro.${intro}.goal`)}</p>
              <ol className="grid gap-3 sm:grid-cols-3">
                {Array.isArray(points) && points.map((pt, i) => (
                  <li key={i} className="rise flex gap-2.5 text-sm text-muted" style={{ ['--d' as string]: `${80 + i * 70}ms` }}>
                    <span className="grid h-6 w-6 shrink-0 place-items-center rounded-full bg-brandsoft text-xs font-bold text-brand">{i + 1}</span><span>{pt}</span>
                  </li>
                ))}
              </ol>
              <button type="button" onClick={() => toggle(false)} className="mt-5 text-sm font-semibold text-muted hover:text-ink">{t('intro.ui.hide')}</button>
            </div>
          </div>
          <div className="relative hidden items-center justify-center bg-gradient-to-br from-[var(--surface-2)] to-[var(--brand-soft)] p-6 md:flex">
            <div aria-hidden className="bg-dots absolute inset-0 opacity-40" />
            <Art className="float relative h-auto w-full max-w-[20rem]" />
          </div>
        </div>
      </div>
    )
  }
  return (
    <div className="rise mb-8 flex flex-wrap items-end justify-between gap-4">
      <div className="flex min-w-0 items-end gap-4">
        {Art && <button type="button" onClick={() => toggle(true)} title={t('intro.ui.show')} aria-label={t('intro.ui.show')} className="lift hidden shrink-0 overflow-hidden rounded-2xl sm:block"><Art className="h-16 w-24" /></button>}
        <div className="min-w-0">{heading}</div>
      </div>
      {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
    </div>
  )
}

export function Section({ title, actions, children, className }: { title: ReactNode; actions?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <section className={cn('mb-8', className)}>
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-lg font-bold">{title}</h2>
        {actions}
      </div>
      {children}
    </section>
  )
}
