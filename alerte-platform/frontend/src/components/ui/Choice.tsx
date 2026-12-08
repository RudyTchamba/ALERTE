import type { ReactNode } from 'react'
import { Check } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import { cn } from '@/lib/cn'

/**
 * Choix illustrés : chaque option montre ce qu'elle fait (icône + titre + une phrase), au lieu d'un code technique.
 * ChoiceCard = choix exclusif (radio) ; ChoiceChip = bascule (case à cocher) compacte, avec l'explication en infobulle.
 */
export function ChoiceCard({ icon: Icon, title, description, checked, onSelect, disabled, tone = 'brand' }: {
  icon: LucideIcon; title: ReactNode; description?: ReactNode; checked: boolean; onSelect: () => void; disabled?: boolean; tone?: 'brand' | 'accent' | 'danger'
}) {
  const on = { brand: 'border-brand bg-brandsoft/50', accent: 'border-accent bg-accentsoft/60', danger: 'border-danger bg-dangersoft/60' }[tone]
  const ico = { brand: 'bg-brand text-brandfg', accent: 'bg-accent text-white', danger: 'bg-danger text-white' }[tone]
  return (
    <button type="button" role="radio" aria-checked={checked} disabled={disabled} onClick={onSelect}
      className={cn('lift relative flex h-full flex-col gap-1.5 rounded-2xl border p-3.5 text-left disabled:opacity-50', checked ? `${on} ring-2 ring-[var(--ring)]` : 'border-line bg-surface')}>
      <span className="flex items-center gap-2.5">
        <span className={cn('grid h-8 w-8 shrink-0 place-items-center rounded-lg transition-colors', checked ? ico : 'bg-surface2 text-muted')}><Icon className="h-4 w-4" aria-hidden /></span>
        <span className="text-sm font-bold">{title}</span>
      </span>
      {description && <span className="text-xs leading-snug text-muted">{description}</span>}
      {checked && <span className="pop absolute top-2.5 right-2.5 grid h-5 w-5 place-items-center rounded-full bg-brand text-brandfg"><Check className="h-3 w-3" aria-hidden /></span>}
    </button>
  )
}

export function ChoiceChip({ icon: Icon, label, description, checked, onToggle, disabled }: {
  icon?: LucideIcon; label: ReactNode; description?: string; checked: boolean; onToggle: () => void; disabled?: boolean
}) {
  return (
    <button type="button" role="checkbox" aria-checked={checked} disabled={disabled} onClick={onToggle} title={description}
      className={cn('inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-sm font-medium transition-all active:scale-95 disabled:opacity-50',
        checked ? 'border-brand bg-brand text-brandfg shadow-[var(--shadow)]' : 'border-line bg-surface text-ink hover:border-brand/50 hover:bg-brandsoft/40')}>
      {checked ? <Check className="pop h-3.5 w-3.5" aria-hidden /> : Icon && <Icon className="h-3.5 w-3.5 text-muted" aria-hidden />}
      {label}
    </button>
  )
}
