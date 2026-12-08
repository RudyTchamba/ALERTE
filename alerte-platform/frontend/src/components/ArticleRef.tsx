import { useRef, useState, type ReactNode } from 'react'
import { createPortal } from 'react-dom'
import { useTranslation } from 'react-i18next'
import { BookOpenText, CheckCircle2, XCircle } from 'lucide-react'
import { cn } from '@/lib/cn'

/**
 * Référence à un article de loi : pastille compacte ; au survol ou au focus, l'extrait exact s'affiche
 * (citation surlignée, document, verdict de vérification) — sans quitter la page.
 */
export function ArticleRef({ article, quote, doc, page, ok, children, className, nested }: {
  article?: string | null; quote?: string | null; doc?: string | null; page?: number | string | null
  /** true : citation retrouvée mot pour mot ; false : refusée ; undefined : non vérifiée. */
  ok?: boolean; children?: ReactNode; className?: string
  /** Déjà dans un bouton : survol seulement, pas de second élément focalisable. */
  nested?: boolean
}) {
  const { t } = useTranslation()
  const ref = useRef<HTMLSpanElement>(null)
  const [at, setAt] = useState<{ x: number; y: number; up: boolean } | null>(null)
  const show = () => {
    const r = ref.current?.getBoundingClientRect()
    if (!r) return
    const up = r.top > 260
    setAt({ x: Math.min(window.innerWidth - 352, Math.max(12, r.left + r.width / 2 - 170)), y: up ? r.top - 10 : r.bottom + 10, up })
  }
  const hide = () => setAt(null)
  const text = quote?.replace(/\s+/g, ' ').trim()
  const label = article ? (/^(art|article)/i.test(article) ? article : `Art. ${article}`) : t('common.article.excerpt')
  const tone = ok === true ? 'text-ok' : ok === false ? 'text-danger' : 'text-brand'
  return (
    <>
      <span ref={ref} tabIndex={nested ? undefined : 0} role={nested ? undefined : 'button'} aria-describedby={at ? 'article-pop' : undefined} onMouseEnter={show} onMouseLeave={hide} onFocus={show} onBlur={hide}
        className={cn('inline-flex cursor-help items-center gap-1 rounded-md border border-dashed border-current/40 px-1.5 py-0.5 font-mono text-xs font-semibold underline-offset-2 outline-none hover:bg-surface2 focus-visible:ring-2 focus-visible:ring-[var(--ring)]', tone, className)}>
        {ok === true ? <CheckCircle2 className="h-3 w-3" aria-hidden /> : ok === false ? <XCircle className="h-3 w-3" aria-hidden /> : <BookOpenText className="h-3 w-3" aria-hidden />}
        {children ?? label}
      </span>
      {at && createPortal(
        <div id="article-pop" role="tooltip" style={{ left: at.x, top: at.y, transform: at.up ? 'translateY(-100%)' : undefined }}
          className="fade-in pointer-events-none fixed z-[120] w-[340px] overflow-hidden rounded-2xl border border-line bg-surface shadow-[var(--shadow-lg)]">
          <div className="flex items-center gap-2 border-b border-line bg-surface2/70 px-4 py-2.5">
            <BookOpenText className="h-4 w-4 text-brand" aria-hidden />
            <span className="text-sm font-bold">{label}</span>
            {(doc || page) && <span className="ml-auto truncate font-mono text-[11px] text-muted">{[doc, page ? `p.${page}` : null].filter(Boolean).join(' · ')}</span>}
          </div>
          <div className="px-4 py-3">
            {text ? <p className="border-l-4 border-accent/60 pl-3 text-[13px] leading-relaxed text-ink">« {text.length > 420 ? `${text.slice(0, 420)}…` : text} »</p>
              : <p className="text-sm text-muted">{t('common.article.noQuote')}</p>}
          </div>
          {ok !== undefined && (
            <p className={cn('flex items-center gap-1.5 border-t border-line px-4 py-2 text-xs font-semibold', ok ? 'bg-oksoft/60 text-ok' : 'bg-dangersoft/60 text-danger')}>
              {ok ? <CheckCircle2 className="h-3.5 w-3.5" aria-hidden /> : <XCircle className="h-3.5 w-3.5" aria-hidden />}{ok ? t('common.article.verified') : t('common.article.refused')}
            </p>
          )}
        </div>, document.body)}
    </>
  )
}
