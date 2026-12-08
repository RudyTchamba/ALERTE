import { useEffect, useRef, useState, type ComponentType } from 'react'
import { NavLink, Outlet, useLocation } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { Landmark, LogOut, MoreHorizontal, Plus, Radio, Search, SearchCheck, TriangleAlert } from 'lucide-react'
import { cn } from '@/lib/cn'
import { LANGS, setLanguage, type Lang } from '@/i18n'
import { Button, LogoMark, Select } from '@/components/ui'
import { CommandPalette, usePaletteShortcut } from '@/components/CommandPalette'
import { WelcomeTour, openWelcome } from '@/components/WelcomeTour'
import { useAuth } from './auth'
import { useTheme, type Theme } from './theme'

export function FictionalBanner() {
  const { t } = useTranslation()
  return (
    <aside aria-label={t('common.fictionalBanner')} className="hazard flex items-center justify-center gap-2 px-3 py-1 text-center text-xs font-semibold tracking-wide">
      <TriangleAlert className="h-3.5 w-3.5 shrink-0" aria-hidden />
      {t('common.fictionalBanner')}
    </aside>
  )
}

type NavItem = { to: string; key: string }
type NavGroup = { group: 'prepare' | 'play' | 'analyze'; icon: ComponentType<{ className?: string }>; items: NavItem[]; also?: string[] }

/** Trois espaces, dans l'ordre d'un exercice : Préparer → Jouer → Analyser. Une seule ligne de sous-pages à la fois. */
const NAV: NavGroup[] = [
  { group: 'prepare', icon: Landmark, items: [
    { to: '/studio/countries', key: 'countries' },
    { to: '/studio/knowledge', key: 'knowledge' },
    { to: '/studio/agents', key: 'agents' },
    { to: '/studio/access', key: 'access' },
    { to: '/studio/scenarios', key: 'scenarios' },
  ] },
  { group: 'play', icon: Radio, also: ['/play', '/watch'], items: [
    { to: '/studio/exercises', key: 'exercises' },
    { to: '/room', key: 'room_live' },
  ] },
  { group: 'analyze', icon: SearchCheck, items: [
    { to: '/gaps', key: 'gaps' },
    { to: '/responsibilities', key: 'responsibilities' },
    { to: '/what-if', key: 'whatif' },
    { to: '/reports', key: 'reports' },
    { to: '/audit', key: 'audit' },
    { to: '/evaluation', key: 'evaluation' },
  ] },
]
const SYSTEM: NavItem[] = [
  { to: '/help/glossary', key: 'glossary' },
  { to: '/about/architecture', key: 'architecture' },
  { to: '/settings/tokens', key: 'tokens' },
]

const under = (path: string, to: string) => path === to || path.startsWith(`${to}/`)
function currentGroup(path: string): NavGroup | undefined {
  return NAV.find((g) => g.items.some((i) => under(path, i.to)) || (g.also ?? []).some((a) => under(path, a)))
}

/** Menu « ⋯ » : réglages et pages annexes, hors du parcours principal. */
function MoreMenu() {
  const { t, i18n } = useTranslation()
  const { workspace, role, logout } = useAuth()
  const [theme, setTheme] = useTheme()
  const ref = useRef<HTMLDetailsElement>(null)
  const { pathname } = useLocation()
  useEffect(() => { if (ref.current) ref.current.open = false }, [pathname])
  return (
    <details ref={ref} className="relative">
      <summary aria-label={t('nav.more')} className="flex cursor-pointer list-none items-center gap-2 rounded-[10px] border border-line px-2.5 py-1.5 text-sm font-medium text-muted hover:bg-surface2 hover:text-ink [&::-webkit-details-marker]:hidden">
        {workspace && <span className="hidden max-w-44 truncate sm:inline">{workspace.name}</span>}
        <MoreHorizontal className="h-5 w-5" aria-hidden />
      </summary>
      <div className="fade-in absolute right-0 z-40 mt-2 w-72 rounded-2xl border border-line bg-surface p-4 text-sm shadow-[var(--shadow-lg)]">
        {workspace && <p className="mb-3 border-b border-line pb-2"><span className="block text-xs text-muted">{t('nav.workspace')}</span><strong>{workspace.name}</strong>{role && <span className="ml-1 font-mono text-xs text-muted">· {role}</span>}</p>}
        <ul className="mb-3 flex flex-col gap-1">
          {SYSTEM.map((i) => <li key={i.to}><NavLink to={i.to} className="text-ink">{t(`nav.${i.key}`)}</NavLink></li>)}
          <li><button type="button" className="font-medium text-brand hover:underline" onClick={openWelcome}>{t('home.welcome.replay')}</button></li>
        </ul>
        <div className="mb-3 grid grid-cols-2 gap-2">
          <label className="text-xs text-muted" htmlFor="theme-select">{t('common.theme.label')}
            <Select id="theme-select" className="!min-h-8 !py-1" value={theme} onChange={(e) => setTheme(e.target.value as Theme)}>
              <option value="light">{t('common.theme.light')}</option>
              <option value="dark">{t('common.theme.dark')}</option>
              <option value="system">{t('common.theme.system')}</option>
            </Select>
          </label>
          <label className="text-xs text-muted" htmlFor="lang-select">{t('common.language')}
            <Select id="lang-select" className="!min-h-8 !py-1" value={i18n.language} onChange={(e) => setLanguage(e.target.value as Lang)}>
              {LANGS.map((l) => <option key={l} value={l}>{l.toUpperCase()}</option>)}
            </Select>
          </label>
        </div>
        <Button size="sm" variant="ghost" className="w-full !justify-start" onClick={logout} icon={<LogOut className="h-4 w-4" aria-hidden />}>{t('nav.logout')}</Button>
      </div>
    </details>
  )
}

export function AppShell() {
  const { t } = useTranslation()
  const { pathname } = useLocation()
  const group = currentGroup(pathname)
  const [palette, setPalette] = useState(false)
  usePaletteShortcut(setPalette)
  return (
    <div className="flex min-h-screen flex-col">
      <CommandPalette open={palette} onClose={() => setPalette(false)} />
      <WelcomeTour />
      <a href="#main" className="skip-link">{t('common.skipToContent')}</a>
      <FictionalBanner />
      <header className="sticky top-0 z-30 border-b border-line bg-surface/90 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-[1320px] items-center gap-4 px-4 md:gap-8 lg:px-8">
          <NavLink to="/" className="flex items-center gap-2.5 text-ink no-underline hover:no-underline" aria-label={`${t('common.appName')} — ${t('nav.home')}`}>
            <span className="grid h-9 w-9 place-items-center rounded-xl bg-navy text-white shadow-[var(--shadow-md)]"><LogoMark className="h-5 w-5 !text-[var(--accent)]" /></span>
            <span className="text-lg font-extrabold tracking-[0.12em]">{t('common.appName')}</span>
          </NavLink>
          <nav id="main-nav" aria-label={t('nav.main')} className="hidden h-full items-stretch gap-1 md:flex">
            {NAV.map((g) => {
              const Icon = g.icon
              const on = group === g
              return (
                <NavLink key={g.group} to={g.items[0].to} aria-current={on ? 'page' : undefined}
                  className={cn('relative flex items-center gap-2 px-3 text-sm font-semibold whitespace-nowrap no-underline hover:no-underline',
                    on ? 'text-brand' : 'text-muted hover:text-ink')}>
                  <Icon className="h-4 w-4" aria-hidden />{t(`nav.${g.group}`)}
                  {on && <span aria-hidden className="absolute inset-x-2 bottom-0 h-0.5 rounded-full bg-brand" />}
                </NavLink>
              )
            })}
          </nav>
          <div className="ml-auto flex items-center gap-2">
            <button type="button" onClick={() => setPalette(true)} aria-label={t('palette.search')} className="grid h-9 w-9 place-items-center rounded-[10px] border border-line text-muted hover:text-ink lg:hidden"><Search className="h-4 w-4" aria-hidden /></button>
            <button type="button" onClick={() => setPalette(true)} className="hidden h-9 w-56 items-center gap-2 rounded-[10px] border border-line bg-surface2/60 px-3 text-sm text-muted transition-colors hover:border-brand/40 hover:text-ink lg:flex">
              <Search className="h-4 w-4" aria-hidden /><span className="flex-1 text-left">{t('palette.search')}…</span><kbd>Ctrl K</kbd>
            </button>
            <NavLink to="/studio/exercises?new=1" className="hidden items-center gap-1.5 rounded-[10px] bg-brand px-3.5 py-2 text-sm font-semibold text-brandfg no-underline shadow-[var(--shadow)] hover:no-underline hover:brightness-110 md:inline-flex">
              <Plus className="h-4 w-4" aria-hidden />{t('nav.newExercise')}
            </NavLink>
            <MoreMenu />
          </div>
        </div>
        {group && (
          <nav aria-label={t(`nav.${group.group}`)} className="border-t border-line bg-surface">
            <ul className="mx-auto flex max-w-[1320px] gap-1 overflow-x-auto px-4 py-2 lg:px-8">
              {group.items.map((i) => (
                <li key={i.to}>
                  <NavLink to={i.to}
                    className={({ isActive }) => cn('block rounded-lg px-3 py-1.5 text-sm whitespace-nowrap no-underline hover:no-underline',
                      isActive ? 'bg-brandsoft font-semibold text-brand' : 'font-medium text-muted hover:bg-surface2 hover:text-ink')}>
                    {t(`nav.${i.key}`)}
                  </NavLink>
                </li>
              ))}
            </ul>
          </nav>
        )}
      </header>
      <main id="main" tabIndex={-1} className="mx-auto w-full max-w-[1320px] min-w-0 flex-1 px-4 pt-6 pb-28 md:py-8 lg:px-8"><Outlet /></main>
      {/* Mobile : barre d'onglets en bas, à portée du pouce. */}
      <nav aria-label={t('nav.main')} className="fixed inset-x-0 bottom-0 z-30 border-t border-line bg-surface/95 pb-[env(safe-area-inset-bottom)] backdrop-blur-md md:hidden">
        <ul className="grid grid-cols-4">
          {NAV.map((g) => {
            const Icon = g.icon
            const on = group === g
            return (
              <li key={g.group}>
                <NavLink to={g.items[0].to} aria-current={on ? 'page' : undefined} className={cn('flex flex-col items-center gap-1 py-2.5 text-[11px] font-semibold no-underline hover:no-underline', on ? 'text-brand' : 'text-muted')}>
                  <span className={cn('grid h-7 w-12 place-items-center rounded-full transition-colors', on && 'bg-brandsoft')}><Icon className="h-5 w-5" aria-hidden /></span>{t(`nav.${g.group}`)}
                </NavLink>
              </li>
            )
          })}
          <li>
            <NavLink to="/studio/exercises?new=1" className="flex flex-col items-center gap-1 py-2.5 text-[11px] font-semibold text-brand no-underline hover:no-underline">
              <span className="grid h-7 w-12 place-items-center rounded-full bg-brand text-brandfg shadow-[var(--shadow)]"><Plus className="h-5 w-5" aria-hidden /></span>{t('palette.new')}
            </NavLink>
          </li>
        </ul>
      </nav>
    </div>
  )
}

/** Banner shown on every exercise-scoped screen when the exercise does not use a real model. */
export function NoAiBanner({ aiMode }: { aiMode: string | null | undefined }) {
  const { t } = useTranslation()
  if (!aiMode || aiMode === 'ai') return null
  return (
    <div role="status" className="mb-3 rounded-md border-2 border-warn bg-warnsoft px-3 py-2 text-sm font-bold text-warn">
      {aiMode === 'cassette' ? t('common.replayBanner') : t('common.noAiBanner')}
    </div>
  )
}
