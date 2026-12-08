import { useEffect, useMemo, useRef, useState, type ComponentType } from 'react'
import { createPortal } from 'react-dom'
import { useNavigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { ArrowRight, CornerDownLeft, FileText, Flag, Moon, MonitorPlay, Plus, Search, Sun, Workflow } from 'lucide-react'
import { keys } from '@/api/keys'
import { useApiQuery, useExercises } from '@/api/hooks'
import type { Exercise } from '@/api/loose'
import type { Scenario } from '@/api/types'
import { useTheme } from '@/app/theme'
import { cn } from '@/lib/cn'

type Item = { id: string; group: string; label: string; hint?: string; icon: ComponentType<{ className?: string }>; run: () => void }

const PAGES: [string, string][] = [
  ['/', 'home'], ['/studio/countries', 'countries'], ['/studio/knowledge', 'knowledge'], ['/studio/agents', 'agents'], ['/studio/access', 'access'],
  ['/studio/scenarios', 'scenarios'], ['/studio/exercises', 'exercises'], ['/room', 'room_live'], ['/gaps', 'gaps'], ['/responsibilities', 'responsibilities'],
  ['/what-if', 'whatif'], ['/reports', 'reports'], ['/audit', 'audit'], ['/evaluation', 'evaluation'], ['/help/glossary', 'glossary'], ['/settings/tokens', 'tokens'],
]

/** Normalise pour une recherche tolérante (accents, casse). */
const norm = (s: string) => s.normalize('NFD').replace(/\p{Diacritic}/gu, '').toLowerCase()

/** Palette de commandes (Ctrl/⌘ + K) : aller n'importe où, ouvrir n'importe quel exercice, agir — au clavier. */
export function CommandPalette({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const [theme, setTheme] = useTheme()
  const [q, setQ] = useState('')
  const [active, setActive] = useState(0)
  const inputRef = useRef<HTMLInputElement>(null)
  const listRef = useRef<HTMLDivElement>(null)
  const exs = useExercises<Exercise>(false, open ? '/exercises' : null)
  const scs = useApiQuery<Scenario[]>(keys.scenarios, open ? '/scenarios' : null)

  useEffect(() => { if (open) { setQ(''); setActive(0); setTimeout(() => inputRef.current?.focus(), 0) } }, [open])

  const go = (to: string) => () => { onClose(); navigate(to) }
  const items = useMemo<Item[]>(() => {
    const out: Item[] = [
      { id: 'a-new', group: t('palette.actions'), label: t('nav.newExercise'), icon: Plus, run: go('/studio/exercises?new=1') },
      { id: 'a-present', group: t('palette.actions'), label: t('room.present.open'), icon: MonitorPlay, run: go('/present') },
      { id: 'a-theme', group: t('palette.actions'), label: theme === 'dark' ? t('palette.light') : t('palette.dark'), icon: theme === 'dark' ? Sun : Moon, run: () => { setTheme(theme === 'dark' ? 'light' : 'dark'); onClose() } },
      ...PAGES.map(([to, k]) => ({ id: `p-${to}`, group: t('palette.pages'), label: t(`nav.${k}`), icon: FileText, run: go(to) })),
      ...(exs.data ?? []).map((e) => ({ id: `e-${e.id}`, group: t('palette.exercises'), label: e.title, hint: e.code, icon: Flag,
        run: go(['draft', 'ready'].includes(e.state) ? `/studio/exercises/${e.id}` : `/room/${e.id}`) })),
      ...(scs.data ?? []).map((s) => ({ id: `s-${s.id}`, group: t('palette.scenarios'), label: s.title, hint: s.code, icon: Workflow, run: go(`/studio/scenarios/${s.id}`) })),
    ]
    const nq = norm(q.trim())
    if (!nq) return out.filter((i) => !i.id.startsWith('s-')).slice(0, 14)
    return out.filter((i) => norm(`${i.label} ${i.hint ?? ''}`).includes(nq)).slice(0, 30)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [q, exs.data, scs.data, theme, t])

  useEffect(() => { setActive(0) }, [q])
  useEffect(() => { listRef.current?.querySelector<HTMLElement>('[aria-selected="true"]')?.scrollIntoView({ block: 'nearest' }) }, [active])

  if (!open) return null
  const onKey = (e: React.KeyboardEvent) => {
    if (e.key === 'ArrowDown') { e.preventDefault(); setActive((a) => Math.min(items.length - 1, a + 1)) }
    else if (e.key === 'ArrowUp') { e.preventDefault(); setActive((a) => Math.max(0, a - 1)) }
    else if (e.key === 'Enter') { e.preventDefault(); items[active]?.run() }
    else if (e.key === 'Escape') { e.preventDefault(); onClose() }
  }
  let lastGroup = ''
  return createPortal(
    <div role="presentation" className="fade-in fixed inset-0 z-[100] flex items-start justify-center bg-[color-mix(in_srgb,var(--navy)_45%,transparent)] px-4 pt-[12vh] backdrop-blur-sm" onMouseDown={(e) => { if (e.target === e.currentTarget) onClose() }}>
      <div role="dialog" aria-modal="true" aria-label={t('palette.title')} className="dialog-in w-full max-w-xl overflow-hidden rounded-2xl border border-line bg-surface shadow-[var(--shadow-lg)]">
        <div className="flex items-center gap-3 border-b border-line px-4">
          <Search className="h-5 w-5 text-muted" aria-hidden />
          <input ref={inputRef} role="combobox" aria-expanded="true" aria-controls="palette-list" aria-activedescendant={items[active] ? `pal-${items[active].id}` : undefined}
            value={q} onChange={(e) => setQ(e.target.value)} onKeyDown={onKey} placeholder={t('palette.placeholder')}
            className="h-14 flex-1 bg-transparent text-base outline-none placeholder:text-muted focus-visible:outline-none" />
          <kbd>Esc</kbd>
        </div>
        <div id="palette-list" ref={listRef} role="listbox" aria-label={t('palette.title')} className="max-h-[52vh] overflow-y-auto p-2">
          {items.length === 0 && <p className="px-3 py-8 text-center text-sm text-muted">{t('palette.none')}</p>}
          {items.map((it, i) => {
            const head = it.group !== lastGroup ? it.group : null
            lastGroup = it.group
            const Icon = it.icon
            return (
              <div key={it.id} role="presentation">
                {head && <p className="px-3 pt-2 pb-1 text-[11px] font-semibold text-muted">{head}</p>}
                <div id={`pal-${it.id}`} role="option" tabIndex={-1} aria-selected={i === active} onMouseMove={() => setActive(i)} onClick={it.run} onKeyDown={(e) => { if (e.key === 'Enter') it.run() }}
                  className={cn('flex cursor-pointer items-center gap-3 rounded-xl px-3 py-2.5 text-sm', i === active ? 'bg-brandsoft text-brand' : 'text-ink')}>
                  <Icon className="h-4 w-4 shrink-0 opacity-70" aria-hidden />
                  <span className="min-w-0 flex-1 truncate font-medium">{it.label}</span>
                  {it.hint && <span className="font-mono text-xs text-muted">{it.hint}</span>}
                  {i === active ? <CornerDownLeft className="h-4 w-4" aria-hidden /> : <ArrowRight className="h-4 w-4 opacity-0" aria-hidden />}
                </div>
              </div>
            )
          })}
        </div>
        <div className="flex items-center gap-4 border-t border-line bg-surface2/60 px-4 py-2 text-xs text-muted">
          <span><kbd>↑</kbd> <kbd>↓</kbd> {t('palette.move')}</span><span><kbd>↵</kbd> {t('palette.open')}</span>
        </div>
      </div>
    </div>,
    document.body,
  )
}

/** Raccourci global Ctrl/⌘ + K (et « / » hors champ de saisie). */
export function usePaletteShortcut(setOpen: (fn: (o: boolean) => boolean) => void) {
  useEffect(() => {
    const h = (e: KeyboardEvent) => {
      const typing = e.target instanceof HTMLElement && (e.target.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(e.target.tagName))
      if ((e.key === 'k' || e.key === 'K') && (e.metaKey || e.ctrlKey)) { e.preventDefault(); setOpen((o) => !o) }
      else if (e.key === '/' && !typing) { e.preventDefault(); setOpen(() => true) }
    }
    window.addEventListener('keydown', h)
    return () => window.removeEventListener('keydown', h)
  }, [setOpen])
}
