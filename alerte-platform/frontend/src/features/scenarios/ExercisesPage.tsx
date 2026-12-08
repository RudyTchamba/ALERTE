import { Prereq } from '@/components/Prereq'
import { useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { Bot, Check, Copy, Disc3, FileCode2, Plus } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { api, fieldErrors } from '@/api/client'
import { keys } from '@/api/keys'
import { useApiMutation, useApiQuery, useExercises } from '@/api/hooks'
import type { Gap, Scenario } from '@/api/types'
import type { Exercise } from '@/api/loose'
import { Button, Dialog, Field, Input, PageHeader, QueryState, Select, useToast } from '@/components/ui'
import { HazardCover, PlayIllustration, hazardOf } from '@/components/illustrations'
import { ExerciseCard, gapStats } from '@/features/home/HomePage'
import { errorMessage } from '@/lib/errors'

export function ExercisesPage() {
  const { t } = useTranslation()
  const [params, setParams] = useSearchParams()
  const [creating, setCreating] = useState<{ from?: Exercise } | null>(null)
  // « ?new=1 » (bouton de l'en-tête, palette) ouvre la création, même si l'on est déjà sur la page.
  const dialog = creating ?? (params.get('new') ? {} : null)
  const closeDialog = () => { setCreating(null); if (params.get('new')) setParams({}, { replace: true }) }
  const [archived, setArchived] = useState(false)
  const q = useExercises<Exercise>(archived)
  const nArchived = useExercises<Exercise>(true).data?.filter((e) => e.state === 'archived').length ?? 0
  const gaps = useApiQuery<Gap[]>(keys.gaps({}), '/gaps')
  const stats = gapStats(gaps.data)
  return (
    <>
      <PageHeader intro="exercises" title={t('exercises.title')} term="exercise" description={t('exercises.description')} actions={<Button variant="primary" icon={<Plus className="h-4 w-4" aria-hidden />} onClick={() => setCreating({})}>{t('exercises.new')}</Button>} />
      <Prereq page="exercises" />
      {nArchived > 0 && (
        <label className="mb-4 inline-flex cursor-pointer items-center gap-2 text-sm text-muted">
          <input type="checkbox" className="h-4 w-4 accent-[var(--brand)]" checked={archived} onChange={(e) => setArchived(e.target.checked)} />
          {t('exercises.showArchived', { n: nArchived })}
        </label>
      )}
      <QueryState q={q} what="(/exercises)">
        {(rows) => rows.length === 0 ? (
          <div className="panel flex flex-col items-center gap-3 px-6 py-14 text-center">
            <PlayIllustration className="h-28" />
            <p className="text-lg font-bold">{t('exercises.create.galleryEmpty')}</p>
            <p className="max-w-md text-sm text-muted">{t('exercises.create.galleryEmptyHint')}</p>
            <Button variant="primary" onClick={() => setCreating({})}>{t('exercises.new')}</Button>
          </div>
        ) : (
          <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
            {[...rows].sort((x, y) => y.code.localeCompare(x.code, undefined, { numeric: true })).map((e, i) => (
              <li key={e.id} className="group/card relative">
                <ExerciseCard e={e} stats={stats.get(e.id)} i={i} bare />
                <button type="button" title={t('exercises.cloneRun')} aria-label={`${t('exercises.cloneRun')} — ${e.code}`} onClick={() => setCreating({ from: e })}
                  className="absolute top-2.5 right-2.5 z-10 inline-flex items-center gap-1 rounded-full bg-white/90 px-2.5 py-1 text-xs font-semibold text-ink opacity-0 shadow transition-opacity group-hover/card:opacity-100 focus:opacity-100">
                  <Copy className="h-3.5 w-3.5" aria-hidden />{t('exercises.cloneRun')}
                </button>
              </li>
            ))}
          </ul>
        )}
      </QueryState>
      {dialog && <CreateExercise from={dialog.from} onClose={closeDialog} />}
    </>
  )
}

const MODE_ICON = { ai: Bot, scripted: FileCode2, cassette: Disc3 } as const

function CreateExercise({ from, onClose }: { from?: Exercise; onClose: () => void }) {
  const { t } = useTranslation()
  const toast = useToast()
  const navigate = useNavigate()
  const scenarios = useApiQuery<Scenario[]>(keys.scenarios, '/scenarios')
  const [v, setV] = useState({ scenario_id: from?.scenario_id ?? '', title: from ? `${from.title} (re-run)` : '', ai_mode: from?.ai_mode ?? 'ai', pace: from?.pace ?? 'auto', max_llm_calls: '' })
  const [errs, setErrs] = useState<Record<string, string>>({})
  const create = useApiMutation(() => api.post<Exercise>(from ? `/exercises?from=${encodeURIComponent(from.id)}` : '/exercises', {
    scenario_id: v.scenario_id || null, title: v.title || null, ai_mode: v.ai_mode, pace: v.pace,
    settings: v.max_llm_calls ? { max_llm_calls: Number(v.max_llm_calls) } : null,
  }), {
    invalidate: [['exercises']], onSuccess: (e) => { toast.push(t('common.created')); navigate(`/studio/exercises/${e.id}`) },
    onError: (e) => { setErrs(fieldErrors(e)); toast.push(errorMessage(e, t), 'danger') },
  })
  const pickable = (scenarios.data ?? []).filter((x) => x.status !== 'archived')
  return (
    <Dialog open wide onClose={onClose} title={from ? t('exercises.cloneRun') : t('exercises.new')}
      footer={<><Button onClick={onClose}>{t('common.cancel')}</Button><Button variant="primary" disabled={!from && !v.scenario_id} loading={create.isPending} onClick={() => create.mutate(undefined)} icon={<Plus className="h-4 w-4" aria-hidden />}>{t('common.create')}</Button></>}>
      <div className="flex flex-col gap-6">
        {from && <p className="rounded-xl bg-infosoft p-3 text-sm text-info">{t('exercises.cloneHint')}</p>}
        <fieldset>
          <legend className="mb-3 text-sm font-bold">{t('exercises.create.pickScenario')}</legend>
          {errs.scenario_id && <p className="mb-2 text-sm text-danger">{errs.scenario_id}</p>}
          {scenarios.isPending ? <div className="skeleton h-24 rounded-2xl" /> : pickable.length === 0 ? (
            <p className="text-sm text-muted">{t('exercises.create.noScenario')} <Link to="/studio/scenarios">{t('exercises.create.newScenario')} →</Link></p>
          ) : (
            <div role="radiogroup" aria-label={t('exercises.scenario')} className="grid max-h-72 gap-3 overflow-y-auto p-0.5 sm:grid-cols-2 lg:grid-cols-3">
              {pickable.map((x, i) => {
                const on = v.scenario_id === x.id
                return (
                  <button key={x.id} type="button" role="radio" aria-checked={on} data-autofocus={i === 0 ? true : undefined} onClick={() => setV({ ...v, scenario_id: x.id, title: v.title || x.title })}
                    className={`lift relative overflow-hidden rounded-2xl border text-left ${on ? 'border-brand ring-2 ring-[var(--ring)]' : 'border-line'}`}>
                    <HazardCover hazard={hazardOf(`${x.title} ${x.description}`)} className="h-14 w-full" />
                    <span className="block p-3"><span className="block font-mono text-[11px] text-muted">{x.code}</span><span className="line-clamp-2 text-sm font-semibold">{x.title}</span></span>
                    {on && <span className="absolute top-2 right-2 grid h-6 w-6 place-items-center rounded-full bg-brand text-brandfg"><Check className="h-4 w-4" aria-hidden /></span>}
                  </button>
                )
              })}
            </div>
          )}
        </fieldset>
        <fieldset>
          <legend className="mb-3 text-sm font-bold">{t('exercises.create.pickMode')}</legend>
          <div role="radiogroup" aria-label={t('exercises.aiMode')} className="grid gap-3 sm:grid-cols-3">
            {(['ai', 'scripted', 'cassette'] as const).map((m) => {
              const Icon = MODE_ICON[m]
              const on = v.ai_mode === m
              return (
                <button key={m} type="button" role="radio" aria-checked={on} onClick={() => setV({ ...v, ai_mode: m })}
                  className={`lift flex flex-col gap-2 rounded-2xl border p-4 text-left ${on ? 'border-brand bg-brandsoft/50 ring-2 ring-[var(--ring)]' : 'border-line'}`}>
                  <span className={`grid h-10 w-10 place-items-center rounded-xl ${on ? 'bg-brand text-brandfg' : 'bg-surface2 text-muted'}`}><Icon className="h-5 w-5" aria-hidden /></span>
                  <span className="text-sm font-bold">{t(`exercises.modes.${m}`)}</span>
                  <span className="text-xs text-muted">{t(`exercises.create.modeDesc.${m}`)}</span>
                </button>
              )
            })}
          </div>
          <p className="mt-2 text-xs text-muted">{t('exercises.aiModeHint')}</p>
        </fieldset>
        <fieldset className="grid gap-4 sm:grid-cols-3">
          <legend className="mb-3 text-sm font-bold">{t('exercises.create.settings')}</legend>
          <Field label={t('home.exTitle')} error={errs.title}><Input value={v.title} onChange={(e) => setV({ ...v, title: e.target.value })} /></Field>
          <Field label={t('exercises.pace')}>
            <Select value={v.pace} onChange={(e) => setV({ ...v, pace: e.target.value })}><option value="manual">{t('exercises.paces.manual')}</option><option value="auto">{t('exercises.paces.auto')}</option><option value="auto_delay">{t('exercises.paces.auto_delay')}</option></Select>
          </Field>
          <Field label={t('exercises.budget')} hint={t('exercises.budgetHint')}><Input type="number" min={1} value={v.max_llm_calls} onChange={(e) => setV({ ...v, max_llm_calls: e.target.value })} /></Field>
        </fieldset>
      </div>
    </Dialog>
  )
}
