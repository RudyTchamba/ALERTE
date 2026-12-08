import { useState } from 'react'
import { useFaultLabel } from '@/components/useCatalogLabels'
import { Link, useParams } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { ArrowDown, ArrowLeft, ArrowUp, BadgeCheck, Check, CircleAlert, Download, GripVertical, Grid3x3, Landmark, ListChecks, Newspaper, Plus, Settings2, ShieldCheck, Tags, Trash2, TriangleAlert, Users, Workflow, Zap } from 'lucide-react'
import { api } from '@/api/client'
import { keys } from '@/api/keys'
import { useApiMutation, useApiQuery } from '@/api/hooks'
import type { ActionItem, Inject, Institution, Scenario } from '@/api/types'
import type { FaultMode, LintReport } from '@/api/loose'
import { Badge, Button, ChoiceCard, ChoiceChip, ConfirmDialog, Dialog, Field, Input, QueryState, Select, Table, TBody, Td, Textarea, Th, THead, Tr, useToast } from '@/components/ui'
import { EmptyIllustration, HazardCover, hazardOf } from '@/components/illustrations'
import { TAGS, tagIcon } from './tags'
import { errorMessage } from '@/lib/errors'
import { splitList } from '@/lib/lists'


/** « D1 07:40 » / « J2 08:00 » → numéro du jour (pour grouper la frise). */
const dayOf = (t: string) => Number(/^[A-Za-z]+\s*(\d+)/.exec(t.trim())?.[1] ?? 0)

export function ScenarioBuilderPage() {
  const { t } = useTranslation()
  const { scenarioId = '' } = useParams()
  const toast = useToast()
  const sc = useApiQuery<Scenario>(keys.scenario(scenarioId), `/scenarios/${scenarioId}`)
  const injects = useApiQuery<Inject[]>(keys.injects(scenarioId), `/scenarios/${scenarioId}/injects`)
  const insts = useApiQuery<Institution[]>(keys.institutions(undefined, false), '/institutions')
  const lint = useApiQuery<LintReport>(keys.lint(scenarioId), `/scenarios/${scenarioId}/lint`)
  const [editing, setEditing] = useState<Inject | 'new' | null>(null)
  const [deleting, setDeleting] = useState<Inject | null>(null)
  const [drag, setDrag] = useState<string | null>(null)
  const [over, setOver] = useState<number | null>(null)
  // Ordre affiché tout de suite après un déplacement, tant que la liste rechargée n'est pas arrivée.
  const [optimistic, setOptimistic] = useState<{ ids: string[]; base: Inject[] | undefined } | null>(null)
  const refresh = [keys.injects(scenarioId), keys.lint(scenarioId), keys.scenario(scenarioId)] as const
  const order = useApiMutation((ids: string[]) => api.put(`/scenarios/${scenarioId}/injects/order`, { inject_ids: ids }), {
    invalidate: refresh, onSuccess: () => toast.push(t('scenarios.builder.moved')), onError: (e) => { setOptimistic(null); toast.push(errorMessage(e, t), 'danger') },
  })
  const del = useApiMutation((i: Inject) => api.delete(`/injects/${i.id}`), { invalidate: refresh, onSuccess: () => setDeleting(null), onError: (e) => toast.push(errorMessage(e, t), 'danger') })
  const setStatus = useApiMutation((status: string) => api.patch(`/scenarios/${scenarioId}`, { status }), { invalidate: [keys.scenario(scenarioId), keys.scenarios], onSuccess: () => toast.push(t('common.saved')), onError: (e) => toast.push(errorMessage(e, t), 'danger') })
  const inst = (id: string) => insts.data?.find((i) => i.id === id)
  const iname = (id: string) => inst(id)?.code ?? id.slice(-6)
  const faultLabel = useFaultLabel()

  const reorder = (ids: string[]) => { setOptimistic({ ids, base: injects.data }); order.mutate(ids) }
  const move = (idx: number, dir: -1 | 1) => {
    const ids = injects.data?.map((i) => i.id) ?? []
    const j = idx + dir
    if (j < 0 || j >= ids.length) return
    ;[ids[idx], ids[j]] = [ids[j], ids[idx]]
    reorder(ids)
  }
  const dropAt = (target: number) => {
    const ids = injects.data?.map((i) => i.id) ?? []
    const from = drag ? ids.indexOf(drag) : -1
    setDrag(null); setOver(null)
    if (from < 0 || target === from || target === from + 1) return
    const next = ids.filter((x) => x !== drag)
    next.splice(target > from ? target - 1 : target, 0, drag!)
    reorder(next)
  }

  return (
    <QueryState q={sc} what="(/scenarios)">
      {(s) => (
        <>
          <p className="mb-3 text-sm"><Link to="/studio/scenarios" className="inline-flex items-center gap-1"><ArrowLeft className="h-4 w-4" aria-hidden />{t('scenarios.title')}</Link></p>
          <header className="rise relative mb-6 overflow-hidden rounded-3xl shadow-[var(--shadow-md)]">
            <HazardCover wide hazard={hazardOf(`${s.title} ${s.description}`)} className="absolute inset-0 h-full w-full" />
            <div aria-hidden className="absolute inset-0 bg-gradient-to-r from-black/65 via-black/50 to-black/30 sm:from-black/55 sm:via-black/25 sm:to-transparent" />
            <div className="relative flex flex-wrap items-end justify-between gap-4 p-6 text-white sm:p-8">
              <div className="min-w-0">
                <p className="mb-2 flex flex-wrap items-center gap-2 text-sm">
                  <span className="rounded-full bg-white/20 px-2.5 py-0.5 font-mono font-semibold backdrop-blur">{s.code}</span>
                  <span className={`rounded-full px-2.5 py-0.5 text-xs font-bold ${s.status === 'ready' ? 'bg-ok text-white' : 'bg-white/85 text-ink'}`}>{t(`scenarios.builder.status.${s.status}`, s.status)}</span>
                  <span className="text-white/80">{s.language}</span>
                </p>
                <h1 className="max-w-3xl text-2xl font-extrabold text-white sm:text-3xl">{s.title}</h1>
                {s.description && <p className="mt-2 line-clamp-2 max-w-3xl text-sm text-white/85">{s.description}</p>}
              </div>
              <div className="flex flex-wrap gap-2">
                <button type="button" className="inline-flex items-center gap-1.5 rounded-xl bg-white/15 px-3 py-2 text-sm font-semibold text-white backdrop-blur hover:bg-white/25" onClick={() => void api.download(`/scenarios/${s.id}/export.yaml`, `${s.code}.yaml`).catch((e) => toast.push(errorMessage(e, t), 'danger'))}><Download className="h-4 w-4" aria-hidden />{t('scenarios.exportYaml')}</button>
                <button type="button" className="inline-flex items-center gap-1.5 rounded-xl bg-white/15 px-3 py-2 text-sm font-semibold text-white backdrop-blur hover:bg-white/25" onClick={() => setStatus.mutate(s.status === 'ready' ? 'draft' : 'ready')}><BadgeCheck className="h-4 w-4" aria-hidden />{s.status === 'ready' ? t('scenarios.markDraft') : t('scenarios.markReady')}</button>
                <button type="button" className="inline-flex items-center gap-1.5 rounded-xl bg-white px-3.5 py-2 text-sm font-semibold text-ink shadow hover:brightness-95" onClick={() => setEditing('new')}><Plus className="h-4 w-4" aria-hidden />{t('scenarios.addInject')}</button>
              </div>
            </div>
          </header>

          <div className="grid grid-cols-1 gap-6 xl:grid-cols-[minmax(0,1fr)_21rem]">
            <div className="min-w-0">
              <section aria-labelledby="tl-title" className="panel mb-6 p-5 sm:p-6">
                <h2 id="tl-title" className="mb-1 flex items-center gap-2 text-lg font-bold"><Workflow className="h-5 w-5 text-brand" aria-hidden />{t('scenarios.injects')}</h2>
                <p className="mb-5 flex items-center gap-1.5 text-sm text-muted"><GripVertical className="h-4 w-4" aria-hidden />{t('scenarios.builder.dragHint')}</p>
                <QueryState q={injects} what="(/injects)">
                  {(data) => {
                    const rows = optimistic && optimistic.base === data ? optimistic.ids.map((id) => data.find((x) => x.id === id)!).filter(Boolean) : data
                    if (rows.length === 0) return (
                      <div className="flex flex-col items-center gap-3 py-8 text-center">
                        <EmptyIllustration className="h-20" />
                        <p className="font-semibold">{t('scenarios.noInjects')}</p><p className="max-w-sm text-sm text-muted">{t('scenarios.noInjectsHint')}</p>
                        <Button variant="primary" icon={<Plus className="h-4 w-4" aria-hidden />} onClick={() => setEditing('new')}>{t('scenarios.addInject')}</Button>
                      </div>
                    )
                    let lastDay = -1
                    return (
                      <ol className="relative">
                        {rows.map((i, idx) => {
                          const d = dayOf(i.sim_time)
                          const head = d !== lastDay
                          lastDay = d
                          return (
                            <li key={i.id}>
                              {head && d > 0 && <p className="mt-2 mb-3 flex items-center gap-3 text-xs font-bold text-muted"><span className="rounded-full bg-navy px-2.5 py-1 text-white">{t('scenarios.builder.day', { n: d })}</span><span className="h-px flex-1 bg-line" /></p>}
                              <div onDragOver={(e) => { e.preventDefault(); setOver(idx) }} onDrop={() => dropAt(idx)} className="py-1">{over === idx && drag && <div className="drop-line" />}</div>
                              <div draggable onDragStart={(e) => { setDrag(i.id); e.dataTransfer.effectAllowed = 'move' }} onDragEnd={() => { setDrag(null); setOver(null) }}
                                className={`group relative grid grid-cols-[minmax(0,1fr)_auto] items-start gap-3 rounded-2xl sm:grid-cols-[auto_4.5rem_minmax(0,1fr)_auto] border border-line bg-surface p-4 transition-all hover:border-brand/40 hover:shadow-[var(--shadow-md)] ${drag === i.id ? 'dragging' : ''}`}>
                                <span className="mt-0.5 hidden cursor-grab text-muted/60 group-hover:text-muted active:cursor-grabbing sm:block" aria-hidden><GripVertical className="h-5 w-5" /></span>
                                <span className="hidden rounded-lg bg-accentsoft sm:block px-2 py-1 text-center font-mono text-xs font-bold text-accent">{i.sim_time.replace(/^[A-Za-z]+\s*\d+\s*/, '') || i.sim_time}</span>
                                <button type="button" className="min-w-0 text-left" onClick={() => setEditing(i)}>
                                  <p className="font-semibold group-hover:text-brand"><span className="mr-2 rounded-md bg-accentsoft px-1.5 py-0.5 font-mono text-xs font-bold text-accent sm:hidden">{i.sim_time}</span>{i.title}</p>
                                  {i.body && <p className="mt-0.5 line-clamp-2 text-sm text-muted">{i.body}</p>}
                                  <p className="mt-2 flex flex-wrap items-center gap-1.5 text-xs">
                                    {i.from_actor && <span className="text-muted">{i.from_actor} →</span>}
                                    {i.recipients.length ? i.recipients.map((r) => <span key={r} title={inst(r)?.name} className="rounded-md bg-brandsoft px-1.5 py-0.5 font-mono font-semibold text-brand">{iname(r)}</span>) : <Badge tone="danger">{t('scenarios.noRecipient')}</Badge>}
                                  </p>
                                  {(i.tags.length > 0 || i.fault_mode !== 'none' || i.demands.length > 0) && (
                                    <p className="mt-2 flex flex-wrap gap-1.5">
                                      {i.tags.map((tg) => { const Icon = tagIcon(tg); return <span key={tg} title={t(`scenarios.tag.${tg}.desc`, '')} className="inline-flex items-center gap-1 rounded-full bg-surface2 px-2 py-0.5 text-xs font-medium"><Icon className="h-3 w-3 text-muted" aria-hidden />{t(`scenarios.tag.${tg}.label`, tg)}</span> })}
                                      {i.fault_mode !== 'none' && <span className="inline-flex items-center gap-1 rounded-full bg-warnsoft px-2 py-0.5 text-xs font-semibold text-warn"><Zap className="h-3 w-3" aria-hidden />{t('scenarios.builder.fault')} : {faultLabel(i.fault_mode)}</span>}
                                      {i.demands.length > 0 && <span className="inline-flex items-center gap-1 rounded-full bg-oksoft px-2 py-0.5 text-xs font-semibold text-ok"><ListChecks className="h-3 w-3" aria-hidden />{t('scenarios.builder.expects', { n: i.demands.length })}</span>}
                                    </p>
                                  )}
                                  {i.warnings?.map((w) => <p key={w} className="mt-1 text-xs text-warn">{w}</p>)}
                                </button>
                                <div className="flex flex-col gap-1 opacity-60 transition-opacity group-hover:opacity-100 sm:flex-row">
                                  <Button size="sm" variant="ghost" aria-label={t('scenarios.moveUp', { title: i.title })} disabled={idx === 0 || order.isPending} onClick={() => move(idx, -1)}><ArrowUp className="h-4 w-4" aria-hidden /></Button>
                                  <Button size="sm" variant="ghost" aria-label={t('scenarios.moveDown', { title: i.title })} disabled={idx === rows.length - 1 || order.isPending} onClick={() => move(idx, 1)}><ArrowDown className="h-4 w-4" aria-hidden /></Button>
                                  <Button size="sm" variant="ghost" aria-label={`${t('common.delete')} — ${i.title}`} onClick={() => setDeleting(i)}><Trash2 className="h-4 w-4 text-danger" aria-hidden /></Button>
                                </div>
                              </div>
                            </li>
                          )
                        })}
                        <li className="pt-1">
                          <div onDragOver={(e) => { e.preventDefault(); setOver(rows.length) }} onDrop={() => dropAt(rows.length)} className="pb-1">{over === rows.length && drag && <div className="drop-line mb-2" />}</div>
                          <button type="button" onClick={() => setEditing('new')} className="flex w-full items-center justify-center gap-2 rounded-2xl border-2 border-dashed border-line py-4 text-sm font-semibold text-muted transition-colors hover:border-brand hover:bg-brandsoft/40 hover:text-brand">
                            <Plus className="h-4 w-4" aria-hidden />{t('scenarios.builder.addHere')}
                          </button>
                        </li>
                      </ol>
                    )
                  }}
                </QueryState>
              </section>

              <section aria-labelledby="mx-title" className="panel p-5 sm:p-6">
                <h2 id="mx-title" className="mb-1 flex items-center gap-2 text-lg font-bold"><Grid3x3 className="h-5 w-5 text-brand" aria-hidden />{t('scenarios.whoReceives')}</h2>
                <p className="mb-4 text-sm text-muted">{t('scenarios.builder.matrixHint')}</p>
                <QueryState q={injects} what="(/injects)">
                  {(rows) => {
                    const ids = [...new Set(rows.flatMap((r) => r.recipients))]
                    if (!ids.length) return <p className="text-sm text-muted">{t('scenarios.noRecipient')}</p>
                    return (
                      <Table caption={t('scenarios.whoReceives')}>
                        <THead><Tr><Th>{t('scenarios.inject')}</Th>{ids.map((id) => <Th key={id} className="text-center font-mono" title={inst(id)?.name}>{iname(id)}</Th>)}</Tr></THead>
                        <TBody>{rows.map((r) => (
                          <Tr key={r.id}><th scope="row" className="px-4 py-2.5 text-left text-sm font-medium"><span className="mr-2 font-mono text-xs text-accent">{r.sim_time}</span>{r.title}</th>
                            {ids.map((id) => <Td key={id} className="text-center">{r.recipients.includes(id)
                              ? <span className="inline-grid h-6 w-6 place-items-center rounded-full bg-brand text-brandfg" title={`${iname(id)} ← ${r.title}`}><Check className="h-3.5 w-3.5" aria-hidden /><span className="sr-only">{t('common.yes')}</span></span>
                              : <span className="inline-block h-1.5 w-1.5 rounded-full bg-line" aria-label={t('common.no')} />}</Td>)}</Tr>
                        ))}</TBody>
                      </Table>
                    )
                  }}
                </QueryState>
              </section>
            </div>

            <aside aria-label={t('scenarios.lint')} className="flex flex-col gap-6 xl:sticky xl:top-36 xl:self-start">
              <section className="panel p-5">
                <h2 className="mb-4 flex items-center gap-2 font-bold"><ShieldCheck className="h-5 w-5 text-brand" aria-hidden />{t('scenarios.lint')}</h2>
                <QueryState q={lint} what="(/lint)">
                  {(l) => {
                    const errors = l.issues.filter((i) => i.severity === 'error').length
                    return (
                      <div aria-live="polite">
                        <div className="mb-4 flex items-center gap-4">
                          <span className={`grid h-14 w-14 shrink-0 place-items-center rounded-2xl ${l.ok && l.issues.length === 0 ? 'bg-oksoft text-ok' : errors ? 'bg-dangersoft text-danger' : 'bg-warnsoft text-warn'}`}>
                            {l.ok && l.issues.length === 0 ? <BadgeCheck className="h-7 w-7" aria-hidden /> : <TriangleAlert className="h-7 w-7" aria-hidden />}
                          </span>
                          <div>
                            <p className="font-bold">{l.ok ? t('scenarios.lintOk') : t('scenarios.lintErrors')}</p>
                            <p className="text-sm text-muted">{l.issues.length ? t('scenarios.builder.score', { n: l.issues.length }) : t('scenarios.builder.perfect')}</p>
                          </div>
                        </div>
                        <ul className="flex flex-col gap-2 text-sm">
                          {l.issues.map((i, k) => (
                            <li key={k} className={`flex gap-2 rounded-xl p-2.5 ${i.severity === 'error' ? 'bg-dangersoft/60' : 'bg-warnsoft/60'}`}>
                              {i.severity === 'error' ? <CircleAlert className="mt-0.5 h-4 w-4 shrink-0 text-danger" aria-hidden /> : <TriangleAlert className="mt-0.5 h-4 w-4 shrink-0 text-warn" aria-hidden />}
                              <span><span className="sr-only">{i.severity === 'error' ? t('scenarios.error') : t('scenarios.warning')} : </span>{i.message}</span>
                            </li>
                          ))}
                          {l.issues.length === 0 && <li className="text-muted">{t('scenarios.noIssues')}</li>}
                        </ul>
                        <dl className="mt-5 grid grid-cols-3 gap-2 border-t border-line pt-4 text-center">
                          <div><dd className="text-xl font-extrabold tabular">{injects.data?.length ?? 0}</dd><dt className="text-[11px] text-muted">{t('scenarios.builder.events')}</dt></div>
                          <div><dd className="text-xl font-extrabold tabular">{new Set((injects.data ?? []).flatMap((r) => r.recipients)).size}</dd><dt className="text-[11px] text-muted">{t('scenarios.builder.institutions')}</dt></div>
                          <div><dd className="text-xl font-extrabold tabular">{l.stats.estimated_llm_calls.max}</dd><dt className="text-[11px] text-muted">{t('scenarios.builder.calls')}</dt></div>
                        </dl>
                        <p className="mt-3 text-xs text-muted">{t('scenarios.estimate', { max: l.stats.estimated_llm_calls.max, cap: l.stats.estimated_llm_calls.cap })}</p>
                        <p className="mt-1 text-xs text-muted">{t('scenarios.faultModes', { n: l.stats.distinct_fault_modes })}</p>
                      </div>
                    )
                  }}
                </QueryState>
              </section>
            </aside>
          </div>
          {editing && <InjectDialog scenarioId={scenarioId} inject={editing === 'new' ? null : editing} institutions={insts.data ?? []} onClose={() => setEditing(null)} />}
          <ConfirmDialog open={!!deleting} onClose={() => setDeleting(null)} danger title={t('common.delete')} message={t('scenarios.deleteInject', { title: deleting?.title })} loading={del.isPending} onConfirm={() => deleting && del.mutate(deleting)} />
        </>
      )}
    </QueryState>
  )
}

interface DemandRow { action_code: string; derivation: 'referential' | 'scenario_author' | 'agent_proposed'; justification: string }

function InjectDialog({ scenarioId, inject, institutions, onClose }: { scenarioId: string; inject: Inject | null; institutions: Institution[]; onClose: () => void }) {
  const { t } = useTranslation()
  const toast = useToast()
  const faults = useApiQuery<FaultMode[]>(keys.faultModes, '/fault-modes')
  const actions = useApiQuery<ActionItem[]>(keys.actions, '/actions')
  const [v, setV] = useState({ sim_time: inject?.sim_time ?? 'D1 06:00', title: inject?.title ?? '', body: inject?.body ?? '', from_actor: inject?.from_actor ?? '', fault_mode: inject?.fault_mode ?? 'none', source_note: inject?.source_note ?? '' })
  const [tags, setTags] = useState<string[]>(inject?.tags ?? [])
  const [extraTags, setExtraTags] = useState('')
  const [recips, setRecips] = useState<string[]>(inject?.recipients ?? [])
  const [demands, setDemands] = useState<DemandRow[]>((inject?.demands ?? []).map((d) => ({ action_code: d.action_code, derivation: d.derivation ?? 'scenario_author', justification: d.justification ?? '' })))
  const [sysOut, setSysOut] = useState(inject?.system_output ? JSON.stringify(inject.system_output, null, 2) : '')
  const [sysErr, setSysErr] = useState<string | null>(null)

  const save = useApiMutation(async () => {
    let system_output: Record<string, unknown> | null = null
    if (sysOut.trim()) { try { system_output = JSON.parse(sysOut) } catch { setSysErr(t('scenarios.jsonInvalid')); throw new Error('json') } }
    const allTags = [...new Set([...tags, ...splitList(extraTags)])]
    const base = { ...v, source_note: v.source_note || null, system_output }
    if (inject) {
      await api.patch(`/injects/${inject.id}`, { ...base, tags: allTags })
      await api.put(`/injects/${inject.id}/recipients`, { institution_ids: recips })
      await api.put(`/injects/${inject.id}/demands`, { demands })
    } else {
      await api.post(`/scenarios/${scenarioId}/injects`, { ...base, tags: allTags, recipients: recips, demands })
    }
  }, {
    invalidate: [keys.injects(scenarioId), keys.lint(scenarioId), keys.scenario(scenarioId), keys.scenarios], onSuccess: () => { toast.push(t('common.saved')); onClose() },
    onError: (e) => { if ((e as Error).message !== 'json') toast.push(errorMessage(e, t), 'danger') },
  })
  const toggle = <T,>(list: T[], x: T, set: (l: T[]) => void) => set(list.includes(x) ? list.filter((y) => y !== x) : [...list, x])

  return (
    <Dialog open wide onClose={onClose} title={inject ? t('scenarios.editInject') : t('scenarios.addInject')}
      footer={<><Button onClick={onClose}>{t('common.cancel')}</Button><Button variant="primary" disabled={!v.title.trim()} loading={save.isPending} onClick={() => save.mutate(undefined)}>{t('common.save')}</Button></>}>
      <div className="flex flex-col gap-6">
        <section className="grid gap-3 md:grid-cols-[minmax(0,1fr)_12rem]">
          <h3 className="flex items-center gap-2 text-sm font-bold md:col-span-2"><Newspaper className="h-4 w-4 text-brand" aria-hidden />{t('scenarios.builder.sections.what')}</h3>
          <Field label={t('scenarios.title_')} required><Input data-autofocus value={v.title} onChange={(e) => setV({ ...v, title: e.target.value })} /></Field>
          <Field label={t('scenarios.simTime')} hint={t('scenarios.simTimeHint')}><Input className="font-mono" value={v.sim_time} onChange={(e) => setV({ ...v, sim_time: e.target.value })} /></Field>
          <Field label={t('scenarios.body')} className="md:col-span-2"><Textarea rows={3} value={v.body} onChange={(e) => setV({ ...v, body: e.target.value })} /></Field>
        </section>
        <section>
          <h3 className="mb-3 flex items-center gap-2 text-sm font-bold"><Users className="h-4 w-4 text-brand" aria-hidden />{t('scenarios.builder.sections.who')}</h3>
          <Field label={t('scenarios.builder.from')} className="mb-3 max-w-sm"><Input value={v.from_actor} onChange={(e) => setV({ ...v, from_actor: e.target.value })} /></Field>
          <p className="mb-2 text-sm font-medium">{t('scenarios.builder.to')} <span className="text-muted">({recips.length})</span></p>
          <div role="group" aria-label={t('scenarios.recipients')} className="flex flex-wrap gap-2">
            {institutions.map((i) => <ChoiceChip key={i.id} icon={Landmark} label={i.code} description={i.name} checked={recips.includes(i.id)} onToggle={() => toggle(recips, i.id, setRecips)} />)}
          </div>
          {institutions.length === 0 && <p className="text-sm text-muted">{t('geo.noInstitutions')}</p>}
        </section>
        <section>
          <h3 className="mb-3 flex items-center gap-2 text-sm font-bold"><Tags className="h-4 w-4 text-brand" aria-hidden />{t('scenarios.builder.sections.nature')}</h3>
          <div role="group" aria-label={t('scenarios.tags')} className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
            {TAGS.map((tg) => {
              const Icon = tagIcon(tg)
              const on = tags.includes(tg)
              return (
                <button key={tg} type="button" role="checkbox" aria-checked={on} onClick={() => toggle(tags, tg, setTags)}
                  className={`lift flex items-start gap-2.5 rounded-xl border p-3 text-left ${on ? 'border-brand bg-brandsoft/50' : 'border-line'}`}>
                  <span className={`grid h-7 w-7 shrink-0 place-items-center rounded-lg ${on ? 'bg-brand text-brandfg' : 'bg-surface2 text-muted'}`}>{on ? <Check className="pop h-4 w-4" aria-hidden /> : <Icon className="h-4 w-4" aria-hidden />}</span>
                  <span><span className="block text-sm font-semibold">{t(`scenarios.tag.${tg}.label`)}</span><span className="block text-xs leading-snug text-muted">{t(`scenarios.tag.${tg}.desc`)}</span></span>
                </button>
              )
            })}
          </div>
          <Field label={t('scenarios.moreTags')} className="mt-3"><Input value={extraTags} onChange={(e) => setExtraTags(e.target.value)} /></Field>
          <p className="mt-4 mb-2 text-sm font-medium">{t('scenarios.builder.fault')}</p>
          <div role="radiogroup" aria-label={t('scenarios.fault')} className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
            <ChoiceCard icon={ShieldCheck} title={t('scenarios.builder.noFault')} description={t('scenarios.builder.noFaultDesc')} checked={v.fault_mode === 'none'} onSelect={() => setV({ ...v, fault_mode: 'none' })} />
            {faults.data?.map((f) => <ChoiceCard key={f.code} tone="accent" icon={Zap} title={f.label} description={f.description} checked={v.fault_mode === f.code} onSelect={() => setV({ ...v, fault_mode: f.code })} />)}
          </div>
        </section>
        <fieldset>
          <legend className="mb-1 flex items-center gap-2 text-sm font-bold"><ListChecks className="h-4 w-4 text-brand" aria-hidden />{t('scenarios.builder.sections.expect')}</legend>
          <p className="mb-3 text-xs text-muted">{t('scenarios.demandsHint')}</p>
          {demands.map((d, i) => (
            <div key={i} className="fade-in mb-2 grid gap-2 rounded-xl border border-line bg-surface2/40 p-2.5 md:grid-cols-[1fr_1fr_2fr_auto]">
              <Select aria-label={t('geo.action')} value={d.action_code} onChange={(e) => setDemands(demands.map((x, j) => j === i ? { ...x, action_code: e.target.value } : x))}>
                <option value="">—</option>{actions.data?.map((a) => <option key={a.id} value={a.code}>{a.label}</option>)}
              </Select>
              <Select aria-label={t('geo.derivation')} value={d.derivation} onChange={(e) => setDemands(demands.map((x, j) => j === i ? { ...x, derivation: e.target.value as DemandRow['derivation'] } : x))}>
                {['referential', 'scenario_author', 'agent_proposed'].map((k) => <option key={k} value={k}>{t(`geo.derivations.${k}`)}</option>)}
              </Select>
              <Input aria-label={t('geo.justification')} placeholder={t('geo.justification')} value={d.justification} onChange={(e) => setDemands(demands.map((x, j) => j === i ? { ...x, justification: e.target.value } : x))} />
              <Button size="sm" variant="ghost" aria-label={t('common.delete')} onClick={() => setDemands(demands.filter((_, j) => j !== i))} icon={<Trash2 className="h-4 w-4" aria-hidden />} />
            </div>
          ))}
          <Button size="sm" icon={<Plus className="h-4 w-4" aria-hidden />} onClick={() => setDemands([...demands, { action_code: '', derivation: 'scenario_author', justification: '' }])}>{t('scenarios.addDemand')}</Button>
        </fieldset>
        <details className="rounded-xl border border-line px-4 py-3 [&[open]>summary]:mb-3">
          <summary className="flex cursor-pointer items-center gap-2 text-sm font-bold"><Settings2 className="h-4 w-4 text-muted" aria-hidden />{t('scenarios.builder.sections.advanced')}</summary>
          <div className="flex flex-col gap-3">
            <Field label={t('scenarios.sourceNote')}><Input value={v.source_note} onChange={(e) => setV({ ...v, source_note: e.target.value })} /></Field>
            <Field label={t('scenarios.systemOutput')} hint={t('scenarios.systemOutputHint')} error={sysErr}><Textarea rows={3} className="font-mono" value={sysOut} onChange={(e) => { setSysOut(e.target.value); setSysErr(null) }} /></Field>
          </div>
        </details>
      </div>
    </Dialog>
  )
}
