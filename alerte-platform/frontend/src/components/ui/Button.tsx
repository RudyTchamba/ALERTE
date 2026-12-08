import type { ButtonHTMLAttributes, ReactNode } from 'react'
import { Loader2 } from 'lucide-react'
import { cn } from '@/lib/cn'

type Variant = 'primary' | 'secondary' | 'danger' | 'ghost'
export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant
  size?: 'sm' | 'md'
  loading?: boolean
  icon?: ReactNode
}

const variants: Record<Variant, string> = {
  primary: 'bg-brand text-brandfg border-transparent font-semibold shadow-[0_1px_2px_rgba(16,24,40,.12),inset_0_1px_0_rgba(255,255,255,.15)] hover:brightness-110',
  secondary: 'bg-surface text-ink border-line font-semibold shadow-[var(--shadow)] hover:bg-surface2',
  danger: 'bg-surface text-danger border-[color-mix(in_srgb,var(--danger)_35%,var(--border))] font-semibold hover:bg-dangersoft',
  ghost: 'bg-transparent text-ink border-transparent hover:bg-surface2',
}

export function Button({ variant = 'secondary', size = 'md', loading, icon, children, className, disabled, type = 'button', ...rest }: ButtonProps) {
  return (
    <button
      type={type}
      disabled={disabled || loading}
      aria-busy={loading || undefined}
      className={cn(
        'inline-flex items-center justify-center gap-2 rounded-[10px] border font-medium whitespace-nowrap transition-all duration-150 active:scale-[.98] disabled:pointer-events-none disabled:opacity-50 disabled:shadow-none',
        size === 'sm' ? 'min-h-8 px-3 py-1 text-sm' : 'min-h-10 px-4 py-2 text-sm',
        variants[variant],
        className,
      )}
      {...rest}
    >
      {loading ? <Loader2 className="spin h-4 w-4" aria-hidden /> : icon}
      {children}
    </button>
  )
}
