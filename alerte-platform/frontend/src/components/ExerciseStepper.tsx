import { Check } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { cn } from '@/lib/cn'

export const STAGES = ['prepare', 'ready', 'live', 'done', 'analysed'] as const
export type Stage = (typeof STAGES)[number]

/** Étape atteinte par un exercice, d'après son état (et la revue des lacunes une fois terminé). */
export function stageOf(state: string, gapsPending?: number, gapsTotal?: number): number {
  if (state === 'draft') return 0
  if (state === 'ready') return 1
  if (['running', 'paused', 'interrupted'].includes(state)) return 2
  if (gapsTotal && gapsPending === 0) return 4
  return 3
}

/** Frise de progression d'un exercice : où il en est, ce qui reste. Compacte (cartes) ou détaillée (cockpit). */
export function ExerciseStepper({ stage, compact = false, className }: { stage: number; compact?: boolean; className?: string }) {
  const { t } = useTranslation()
  return (
    <ol className={cn('flex items-center', className)} aria-label={t('common.stages.label')}>
      {STAGES.map((s, i) => {
        const done = i < stage
        const cur = i === stage
        return (
          <li key={s} aria-current={cur ? 'step' : undefined} className={cn('flex items-center', i < STAGES.length - 1 && 'flex-1')}>
            <span className="flex flex-col items-center gap-1.5">
              <span className={cn('grid place-items-center rounded-full border-2 font-bold transition-colors',
                compact ? 'h-5 w-5 text-[10px]' : 'h-8 w-8 text-xs',
                done ? 'border-brand bg-brand text-brandfg' : cur ? 'border-brand bg-brandsoft text-brand' : 'border-line bg-surface text-muted')}>
                {done ? <Check className={compact ? 'h-3 w-3' : 'h-4 w-4'} aria-hidden /> : i + 1}
              </span>
              <span className={cn('whitespace-nowrap', compact ? 'text-[10px]' : 'text-xs', cur ? 'font-bold text-ink' : done ? 'font-medium text-ink' : 'text-muted')}>
                {t(`common.stages.${s}`)}
              </span>
            </span>
            {i < STAGES.length - 1 && <span aria-hidden className={cn('mx-1.5 h-0.5 flex-1 rounded-full', compact ? '-mt-4' : '-mt-5', done ? 'bg-brand' : 'bg-line')} />}
          </li>
        )
      })}
    </ol>
  )
}

/** Version courte pour les cartes : barre segmentée + libellé de l'étape. */
export function StageBar({ stage }: { stage: number }) {
  const { t } = useTranslation()
  return (
    <div aria-label={`${t('common.stages.label')} : ${t(`common.stages.${STAGES[stage]}`)} (${stage + 1}/${STAGES.length})`} role="img">
      <div className="mb-1.5 flex gap-1">
        {STAGES.map((s, i) => <span key={s} className={cn('h-1.5 flex-1 rounded-full', i < stage ? 'bg-brand' : i === stage ? 'bg-brand/45' : 'bg-line')} />)}
      </div>
      <p className="text-xs text-muted"><span className="font-semibold text-ink">{t(`common.stages.${STAGES[stage]}`)}</span> · {stage + 1}/{STAGES.length}</p>
    </div>
  )
}
