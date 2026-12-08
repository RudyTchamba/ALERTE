import { Prereq } from '@/components/Prereq'
import { ArticleRef } from '@/components/ArticleRef'
import { useActionLabel } from '@/components/useCatalogLabels'
import { useState, type ReactNode } from 'react'
import { ArrowLeft, ArrowRight, BookOpen, Check, CheckCircle2, ChevronDown, ChevronRight, FileSearch, FileText, Gavel, Globe2, History, Landmark, ListChecks, MessageSquare, MessageSquareWarning, MessagesSquare, Newspaper, Radar, RotateCcw, Scale, SearchX, TriangleAlert, Workflow, XCircle, type LucideIcon } from 'lucide-react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { api } from '@/api/client'
import { keys } from '@/api/keys'
import { useApiMutation, useApiQuery, useExercises } from '@/api/hooks'
import type { Gap, GapDetail, GapEvidence, Institution } from '@/api/types'
import type { Exercise, GapCompare, RefSuggestion } from '@/api/loose'
import { Badge, Button, ChoiceCard, EmptyState, Field, Input, Mono, PageHeader, QueryState, Section, Select, StatusBadge, Table, TBody, Td, Textarea, Th, THead, Tr, useToast, useEnumLabel } from '@/components/ui'
import { errorMessage } from '@/lib/errors'
import { fmtDateTime, fmtPct } from '@/lib/format'
import { ReformSection } from '@/features/reform/ReformSection'
import { natureTags } from './nature'

const SEV: Record<number, 'danger' | 'warn' | 'info'> = { 3: 'danger', 2: 'warn', 1: 'info' }

export function NatureBadges({ g }: { g: Pick<Gap, 'origin' | 'evidence_basis' | 'validation_status'> }) {
  const { t } = useTranslation()
  const TXT = { ok: 'text-ok', warn: 'text-warn', danger: 'text-danger', info: 'text-ink', neutral: 'text-muted' } as const
  return (
    <span className="inline-flex flex-wrap gap-x-1.5 text-xs">
      {natureTags(g).map((n, i) => <span key={n.key} className="inline-flex gap-1.5">{i > 0 && <span aria-hidden className="text-muted">·</span>}<span className={TXT[n.tone]}>{t(`gaps.nature.${n.key}`)}</span></span>)}
    </span>
  )
}
export const SeverityBadge = ({ s }: { s: number }) => {
  const { t } = useTranslation()
  return <Badge tone={SEV[s] ?? 'neutral'}>{t(`gaps.severity.${s}`, String(s))}</Badge>
}

// États RÉELS émis par le backend. Aucun n'est « absence confirmée » : une recherche négative ne prouve jamais une inexistence.
const NEG_TONE: Record<string, 'warn' | 'info' | 'neutral'> = { strong_hit: 'warn', weak_hit: 'warn', no_hit: 'info', inconclusive: 'neutral', unavailable: 'neutral' }
const LATEST = '__latest__'

/** Synthèse visuelle : gravité (cartes cliquables qui filtrent), répartition en barre, reste à relire. */
function GapSummary({ gaps, severity, onSeverity }: { gaps: Gap[]; severity: string; onSeverity: (v: string) => void }) {
  const { t } = useTranslation()
  const pending = gaps.filter((g) => g.validation_status === 'proposed').length
  const reviewed = gaps.length - pending
  const SEV_CARD: Record<number, string> = { 3: 'bg-dangersoft text-danger', 2: 'bg-warnsoft text-warn', 1: 'bg-infosoft text-info' }
  const SEV_BAR: Record<number, string> = { 3: 'bg-danger', 2: 'bg-warn', 1: 'bg-info' }
  return (
    <div className="mb-6 grid gap-4 lg:grid-cols-[minmax(0,1.3fr)_minmax(0,1fr)]">
      <div className="panel p-5">
        <div className="mb-4 flex items-baseline justify-between gap-2">
          <p><span className="text-3xl font-extrabold tabular">{gaps.length}</span> <span className="text-muted">{t('gaps.summary.total').toLocaleLowerCase()}</span></p>
        </div>
        {gaps.length > 0 && (
          <div className="mb-4 flex h-2.5 overflow-hidden rounded-full bg-surface2" role="img" aria-label={[3, 2, 1].map((x) => `${t(`gaps.severity.${x}`)} : ${gaps.filter((g) => g.severity === x).length}`).join(', ')}>
            {[3, 2, 1].map((x) => { const n = gaps.filter((g) => g.severity === x).length; return n ? <span key={x} className={SEV_BAR[x]} style={{ width: `${(100 * n) / gaps.length}%` }} /> : null })}
          </div>
        )}
        <div className="grid grid-cols-3 gap-3">
          {[3, 2, 1].map((x) => {
            const n = gaps.filter((g) => g.severity === x).length
            const on = severity === String(x)
            return (
              <button key={x} type="button" aria-pressed={on} onClick={() => onSeverity(on ? '' : String(x))}
                className={`lift rounded-xl border p-3 text-left ${on ? 'border-brand ring-2 ring-[var(--ring)]' : 'border-line'}`}>
                <span className={`mb-2 inline-flex rounded-full px-2 py-0.5 text-xs font-bold ${SEV_CARD[x]}`}>{t(`gaps.severity.${x}`)}</span>
                <span className="block text-2xl font-extrabold tabular">{n}</span>
              </button>
            )
          })}
        </div>
      </div>
      <div className="panel flex items-center gap-5 p-5">
        <svg viewBox="0 0 44 44" className="h-24 w-24 shrink-0 -rotate-90" aria-hidden>
          <circle cx="22" cy="22" r="18" fill="none" stroke="var(--border)" strokeWidth="6" />
          <circle cx="22" cy="22" r="18" fill="none" stroke="var(--ok)" strokeWidth="6" strokeLinecap="round" strokeDasharray={`${gaps.length ? (113.1 * reviewed) / gaps.length : 0} 113.1`} />
        </svg>
        <div>
          <p className="text-sm font-semibold text-muted">{t('gaps.summary.pending')}</p>
          <p className="text-3xl font-extrabold text-accent tabular">{pending}</p>
          <p className="mt-1 text-sm text-muted">{t('gaps.description')}</p>
        </div>
      </div>
    </div>
  )
}

export function GapsPage() {
  const { gapId } = useParams()
  const navigate = useNavigate()
  const { t } = useTranslation()
  const enumLabel = useEnumLabel()
  const [f, setF] = useState({ exercise: LATEST, institution: '', code: '', severity: '', status: '', basis: '', origin: '', category: '', include_stale: false })
  const [tab, setTab] = useState<'list' | 'compare'>('list')
  const exs = useExercises<Exercise>()
  const insts = useApiQuery<Institution[]>(keys.institutions(undefined, true), '/institutions', { query: { include_archived: true } })
  // Par défaut : le dernier exercice joué (sinon les mêmes lacunes se répètent pour chaque exercice).
  const latestId = (exs.data ?? []).filter((x) => x.started_at).sort((x, y) => (y.started_at ?? '').localeCompare(x.started_at ?? ''))[0]?.id ?? ''
  const eff = { ...f, exercise: f.exercise === LATEST ? latestId : f.exercise }
  const q = useApiQuery<Gap[]>(keys.gaps(eff), '/gaps', { query: { ...eff, include_stale: f.include_stale || undefined } })
  // La synthèse ignore le filtre de gravité, pour garder les trois compteurs visibles quand on en sélectionne un.
  const all = useApiQuery<Gap[]>(keys.gaps({ ...eff, severity: '' }), '/gaps', { query: { ...eff, severity: '', include_stale: f.include_stale || undefined } })
  const set = (k: keyof typeof f, v: string | boolean) => setF({ ...f, [k]: v })
  // Les lacunes des exercices archivés restent en base mais ne s'affichent plus.
  const allExs = useExercises<Exercise>(true)
  const archived = new Set((allExs.data ?? []).filter((x) => x.state === 'archived').map((x) => x.id))
  const shown = (rows: Gap[] | undefined) => (rows ?? []).filter((g) => !archived.has(g.exercise_id))
  const iname = (id: string) => insts.data?.find((i) => i.id === id)?.code ?? id.slice(-6)
  const active = Object.entries(f).filter(([k, v]) => k !== 'exercise' && v !== '' && v !== false).length

  return (
    <>
      {!gapId && <PageHeader intro="gaps" title={t('gaps.title')} term="gap" description={t('gaps.description')} actions={<Button onClick={() => setTab(tab === 'list' ? 'compare' : 'list')}>{tab === 'list' ? t('gaps.compare') : t('gaps.backToList')}</Button>} />}
      {!gapId && <Prereq page="gaps" />}
      {tab === 'compare' ? <Compare exercises={exs.data ?? []} /> : gapId ? <GapPanel gapId={gapId} institutions={insts.data ?? []} /> : (
        <div>
          <div>
            <div className="mb-3 flex flex-wrap items-end gap-3">
              <Field label={t('gaps.exercise')} className="w-full max-w-md"><Select value={eff.exercise} onChange={(e) => set('exercise', e.target.value)}><option value="">{t('common.all')}</option>{exs.data?.map((x) => <option key={x.id} value={x.id}>{x.code} — {x.title}</option>)}</Select></Field>
            </div>
            <GapSummary gaps={shown(all.data ?? q.data)} severity={f.severity} onSeverity={(v) => set('severity', v)} />
            <details className="panel mb-4 px-5 py-3 [&[open]>summary]:mb-3">
              <summary className="cursor-pointer text-sm font-semibold">{t('gaps.filters')}{active > 0 && <span className="ml-2 rounded bg-brandsoft px-1.5 text-xs text-brand">{t('gaps.activeFilters', { n: active })}</span>}</summary>
              <h2 className="sr-only">{t('common.filter')}</h2>
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                <Field label={t('geo.institution')}><Select value={f.institution} onChange={(e) => set('institution', e.target.value)}><option value="">{t('common.all')}</option>{insts.data?.map((x) => <option key={x.id} value={x.id}>{x.code}</option>)}</Select></Field>
                <Field label={t('gaps.code')}><Input value={f.code} placeholder="G1" onChange={(e) => set('code', e.target.value)} /></Field>
                <Field label={t('gaps.categoryF')}><Input value={f.category} onChange={(e) => set('category', e.target.value)} /></Field>
                <Field label={t('gaps.severityF')}><Select value={f.severity} onChange={(e) => set('severity', e.target.value)}><option value="">{t('common.all')}</option>{[3, 2, 1].map((s) => <option key={s} value={s}>{t(`gaps.severity.${s}`)}</option>)}</Select></Field>
                <Field label={t('gaps.statusF')}><Select value={f.status} onChange={(e) => set('status', e.target.value)}><option value="">{t('common.all')}</option>{['proposed', 'confirmed', 'disputed', 'rejected'].map((s) => <option key={s} value={s}>{enumLabel(s)}</option>)}</Select></Field>
                <Field label={t('gaps.basisF')}><Select value={f.basis} onChange={(e) => set('basis', e.target.value)}><option value="">{t('common.all')}</option>{['documented', 'observed', 'inferred', 'hypothesis'].map((s) => <option key={s} value={s}>{enumLabel(s)}</option>)}</Select></Field>
                <Field label={t('gaps.originF')}><Select value={f.origin} onChange={(e) => set('origin', e.target.value)}><option value="">{t('common.all')}</option>{['rule', 'coordinator_signal', 'agent_hypothesis', 'imported'].map((s) => <option key={s} value={s}>{enumLabel(s)}</option>)}</Select></Field>
              </div>
              <label className="mt-2 inline-flex items-center gap-2 text-sm"><input type="checkbox" className="h-4 w-4" checked={f.include_stale} onChange={(e) => set('include_stale', e.target.checked)} />{t('gaps.includeStale')}</label>
            </details>
            <QueryState q={q} what="(/gaps)">
              {(all_) => { const rows = shown(all_); return rows.length === 0 ? <EmptyState title={t('gaps.empty')} hint={t('gaps.emptyHint')} action={<Link to="/room">{t('journey.steps.room.title')}</Link>} /> : (
                <Table caption={t('gaps.title')}>
                  <THead><Tr><Th>{t('gaps.code')}</Th><Th>{t('gaps.gapTitle')}</Th><Th>{t('gaps.severityF')}</Th><Th>{t('gaps.nature.label')}</Th><Th>{t('geo.institutions')}</Th><Th>{t('gaps.confidence')}</Th></Tr></THead>
                  <TBody>{rows.map((g) => (
                    <Tr key={g.id} className="cursor-pointer" onClick={() => navigate(`/gaps/${g.id}`)}>
                      <Td><span className={`rounded-md px-1.5 py-0.5 font-mono text-xs font-bold ${g.severity === 3 ? 'bg-dangersoft text-danger' : g.severity === 2 ? 'bg-warnsoft text-warn' : 'bg-infosoft text-info'}`}>{g.code}</span></Td>
                      <Td><Link to={`/gaps/${g.id}`} aria-current={g.id === gapId ? 'true' : undefined} className="font-medium">{g.title}</Link>{!g.is_current && <> <Badge tone="neutral">{t('gaps.stale')}</Badge></>}</Td>
                      <Td><SeverityBadge s={g.severity} /></Td><Td><NatureBadges g={g} /></Td>
                      <Td className="text-xs">{(g.institution_ids as string[]).map(iname).join(', ') || '—'}</Td><Td>{enumLabel(g.confidence)}</Td>
                    </Tr>
                  ))}</TBody>
                </Table>
              ) }}
            </QueryState>
          </div>
        </div>
      )}
    </>
  )
}

function Compare({ exercises }: { exercises: Exercise[] }) {
  const { t } = useTranslation()
  const [a, setA] = useState('')
  const [b, setB] = useState('')
  const q = useApiQuery<GapCompare>(keys.gapCompare(a, b), a && b ? '/gaps/compare' : null, { query: { a, b } })
  const list = (title: string, rows: { id: string; code: string; title: string; severity: number }[]) => (
    <Section title={`${title} (${rows.length})`}>{rows.length === 0 ? <p className="text-sm text-muted">—</p> : <ul className="flex flex-col gap-1 text-sm">{rows.map((g) => <li key={g.id}><Mono>{g.code}</Mono> <Link to={`/gaps/${g.id}`}>{g.title}</Link> <SeverityBadge s={g.severity} /></li>)}</ul>}</Section>
  )
  return (
    <div>
      <p className="mb-3 text-sm text-muted">{t('gaps.compareHint')}</p>
      <div className="mb-4 flex flex-wrap gap-3">
        <Field label={t('gaps.exerciseA')}><Select value={a} onChange={(e) => setA(e.target.value)}><option value="">—</option>{exercises.map((x) => <option key={x.id} value={x.id}>{x.code}</option>)}</Select></Field>
        <Field label={t('gaps.exerciseB')}><Select value={b} onChange={(e) => setB(e.target.value)}><option value="">—</option>{exercises.map((x) => <option key={x.id} value={x.id}>{x.code}</option>)}</Select></Field>
      </div>
      {a && b && <QueryState q={q} what="(/gaps/compare)">{(c) => (
        <div className="grid gap-4 md:grid-cols-3">
          {list(t('gaps.newGaps'), c.new)}
          <Section title={`${t('gaps.persistent')} (${c.persistent.length})`}>{c.persistent.length === 0 ? <p className="text-sm text-muted">—</p> : <ul className="text-sm">{c.persistent.map((p) => <li key={p.b.id}><Link to={`/gaps/${p.b.id}`}>{p.b.title}</Link> {p.severity_changed && <Badge tone="warn">{t('gaps.severityChanged')}</Badge>} {p.status_changed && <Badge tone="warn">{t('gaps.statusChanged')}</Badge>}</li>)}</ul>}</Section>
          {list(t('gaps.resolved'), c.resolved)}
        </div>
      )}</QueryState>}
    </div>
  )
}

function refLabel(e: GapEvidence): string {
  const r = e.ref as Record<string, unknown>
  if (e.kind === 'chunk') return [r.doc_code, r.article, r.page ? `p.${String(r.page)}` : null].filter(Boolean).join(' · ')
  if (e.kind === 'event') return String(r.inject_ref ?? '')
  if (e.kind === 'message') return r.msg_id ? String(r.msg_id).slice(-6) : `#${String(r.seq ?? '')}`
  return ''
}

const CHAIN_ORDER = ['mandate', 'chunk', 'event', 'message', 'decision', 'coordinator_signal', 'negative_search'] as const
const CHAIN_ICON: Record<string, LucideIcon> = { mandate: Landmark, chunk: BookOpen, event: Newspaper, message: MessagesSquare, decision: Gavel, coordinator_signal: Radar, negative_search: SearchX }
const ROLE_STYLE: Record<string, string> = { supports: 'bg-oksoft text-ok', counter: 'bg-dangersoft text-danger', context: 'bg-surface2 text-muted' }

/** Chaîne de preuves : un schéma (étapes reliées) puis les pièces de chaque étape, dépliables. */
function EvidenceChain({ g }: { g: GapDetail }) {
  const { t } = useTranslation()
  const [open, setOpen] = useState<string | null>(null)
  const [focus, setFocus] = useState<string | null>(null)
  const ev = g.evidence ?? []
  const groups = CHAIN_ORDER.map((k) => ({ k, items: ev.filter((e) => e.kind === k) })).filter((x) => x.items.length)
  const link = (e: GapEvidence): { to: string; label: string } | null => {
    const r = e.ref as Record<string, unknown>
    if (e.kind === 'decision' && r.decision_id) return { to: `/audit/${g.exercise_id}?decision=${String(r.decision_id)}`, label: t('gaps.openTrace') }
    if ((e.kind === 'event' || e.kind === 'message') && r.seq) return { to: `/audit/${g.exercise_id}?seq=${String(r.seq)}`, label: t('gaps.openInLedger') }
    if (e.kind === 'mandate') return { to: '/studio/countries', label: t('gaps.openRegistry') }
    return null
  }
  if (!ev.length) return <p className="text-sm text-muted">{t('gaps.noEvidence')}</p>
  const jump = (k: string) => { setFocus(k); document.getElementById(`ev-${k}`)?.scrollIntoView({ behavior: 'smooth', block: 'nearest' }) }
  return (
    <>
      <ol aria-hidden className="mb-6 flex items-stretch overflow-x-auto pb-2">
        {groups.map(({ k, items }, gi) => {
          const Icon = CHAIN_ICON[k]
          const sup = items.filter((e) => e.role === 'supports').length
          const ctr = items.filter((e) => e.role === 'counter').length
          return (
            <li key={k} className="flex items-center">
              {gi > 0 && <span className="relative mx-1 h-0.5 w-8 shrink-0 bg-line sm:w-12"><ChevronRight className="absolute -top-[7px] -right-2 h-4 w-4 text-muted" /></span>}
              <button type="button" tabIndex={-1} onClick={() => jump(k)} style={{ ['--d' as string]: `${gi * 70}ms` }}
                className={`rise lift flex w-32 shrink-0 flex-col items-center gap-1.5 rounded-2xl border p-3 text-center ${focus === k ? 'border-brand bg-brandsoft/50' : 'border-line bg-surface'}`}>
                <span className="relative grid h-10 w-10 place-items-center rounded-xl bg-brand text-brandfg"><Icon className="h-5 w-5" />
                  <span className="absolute -top-1.5 -right-1.5 grid h-5 min-w-5 place-items-center rounded-full bg-navy px-1 text-[10px] font-bold text-white">{items.length}</span></span>
                <span className="text-xs leading-tight font-semibold">{t(`gaps.chain.${k}`).replace(/\s*\(.*\)/, '')}</span>
                <span className="flex h-1.5 gap-1">{sup > 0 && <span className="h-1.5 w-1.5 rounded-full bg-ok" />}{ctr > 0 && <span className="h-1.5 w-1.5 rounded-full bg-danger" />}</span>
              </button>
            </li>
          )
        })}
      </ol>
      <ol className="flex flex-col gap-5">
        {groups.map(({ k, items }, gi) => {
          const Icon = CHAIN_ICON[k]
          return (
            <li key={k} id={`ev-${k}`} className={`scroll-mt-40 rounded-2xl transition-colors ${focus === k ? 'bg-brandsoft/30 p-3 -m-3' : ''}`}>
              <p className="mb-2 flex items-center gap-2 text-sm font-bold"><Icon className="h-4 w-4 text-brand" aria-hidden /><span>{gi + 1}. {t(`gaps.chain.${k}`)}</span></p>
              <ul className="flex flex-col gap-2 border-l-2 border-line pl-4">
                {items.map((e) => {
                  const l = link(e)
                  const exp = open === e.id
                  return (
                    <li key={e.id} className={`rounded-xl border bg-surface text-sm transition-shadow ${exp ? 'border-brand/40 shadow-[var(--shadow-md)]' : 'border-line hover:shadow-[var(--shadow)]'}`}>
                      <button type="button" aria-expanded={exp} onClick={() => setOpen(exp ? null : e.id)} className="flex w-full items-start gap-2 p-3 text-left">
                        <span className={`shrink-0 rounded-full px-2 py-0.5 text-[11px] font-bold ${ROLE_STYLE[e.role] ?? ROLE_STYLE.context}`}>{t(`gaps.role.${e.role}`, e.role)}</span>
                        {e.is_agent && <Badge tone="neutral">{t('gaps.agentOrigin')}</Badge>}
                        <span className="min-w-0 flex-1">{refLabel(e) && (e.kind === 'chunk'
                          ? <ArticleRef nested className="mr-1" article={String((e.ref as Record<string, unknown>).article ?? '') || null} doc={String((e.ref as Record<string, unknown>).doc_code ?? '') || null} page={(e.ref as Record<string, unknown>).page as number | null} quote={e.excerpt}>{refLabel(e)}</ArticleRef>
                          : <strong className="font-mono text-xs">{refLabel(e)} </strong>)}{e.excerpt ? (e.excerpt.length > 140 ? `${e.excerpt.slice(0, 140)}…` : e.excerpt) : t(`gaps.chain.${e.kind}`)}</span>
                        <ChevronDown className={`h-4 w-4 shrink-0 text-muted transition-transform ${exp ? 'rotate-180' : ''}`} aria-hidden />
                      </button>
                      {exp && (
                        <div className="fade-in border-t border-line p-3">
                          {e.excerpt && <blockquote className="mb-2 border-l-4 border-brand/40 pl-3 whitespace-pre-wrap italic">{e.excerpt}</blockquote>}
                          <details className="mb-2 text-xs text-muted"><summary className="cursor-pointer">ref</summary><pre className="mt-1 overflow-x-auto rounded-lg bg-surface2 p-2">{JSON.stringify(e.ref, null, 2)}</pre></details>
                          {l && <Link to={l.to} className="inline-flex items-center gap-1 text-sm font-semibold">{l.label}<ArrowRight className="h-3.5 w-3.5" aria-hidden /></Link>}
                        </div>
                      )}
                    </li>
                  )
                })}
              </ul>
            </li>
          )
        })}
      </ol>
    </>
  )
}

function GapPanel({ gapId, institutions }: { gapId: string; institutions: Institution[] }) {
  const { t } = useTranslation()
  const q = useApiQuery<GapDetail>(keys.gap(gapId), `/gaps/${gapId}`)
  return (
    <div aria-label={t('gaps.detail')} role="region" className="min-w-0">
      <p className="mb-3 text-sm"><Link to="/gaps" className="inline-flex items-center gap-1"><ArrowLeft className="h-4 w-4" aria-hidden />{t('gaps.case.back')}</Link></p>
      <QueryState q={q} what="(/gaps)">{(g) => <GapView g={g} institutions={institutions} />}</QueryState>
    </div>
  )
}

const SEV_HEAD: Record<number, string> = { 3: 'from-[#b42318] to-[#7a1a12]', 2: 'from-[#c2620a] to-[#8a4508]', 1: 'from-[#2348d6] to-[#16307f]' }
const ACTION_ICON: Record<string, LucideIcon> = { confirm: CheckCircle2, dispute: MessageSquareWarning, reject: XCircle, comment: MessageSquare, reopen: RotateCcw }
const ACTION_TONE: Record<string, 'brand' | 'accent' | 'danger'> = { confirm: 'brand', dispute: 'accent', reject: 'danger', comment: 'brand', reopen: 'brand' }

function CaseSection({ icon: Icon, title, children, hint }: { icon: LucideIcon; title: string; hint?: string; children: ReactNode }) {
  return (
    <section className="panel p-5 sm:p-6">
      <h2 className="mb-1 flex items-center gap-2 text-lg font-bold"><Icon className="h-5 w-5 text-brand" aria-hidden />{title}</h2>
      {hint && <p className="mb-4 text-sm text-muted">{hint}</p>}
      {!hint && <div className="mb-3" />}
      {children}
    </section>
  )
}

function GapView({ g, institutions }: { g: GapDetail; institutions: Institution[] }) {
  const { t, i18n } = useTranslation()
  const enumLabel = useEnumLabel()
  const toast = useToast()
  const inst = (id: string) => institutions.find((i) => i.id === id)
  const actionLabel = useActionLabel()
  const [action, setAction] = useState('confirm')
  const [comment, setComment] = useState('')
  const [reality, setReality] = useState('')
  const needsReason = action === 'dispute' || action === 'reject'
  const review = useApiMutation(() => api.post('/gaps/' + g.id + '/reviews', { action, comment: comment || null, reality_label: reality || null }), {
    invalidate: [keys.gap(g.id), ['gaps']], onSuccess: () => { setComment(''); toast.push(t('gaps.reviewSaved')) }, onError: (e) => toast.push(errorMessage(e, t), 'danger'),
  })
  const refStatus = g.reference_status as { status?: string; message?: string | null; count?: number } | undefined
  const refs = useApiMutation((v: { id: string; status: string }) => api.patch(`/gap-references/${v.id}`, { status: v.status }), { invalidate: [keys.gap(g.id)], onError: (e) => toast.push(errorMessage(e, t), 'danger') })
  const suggestions = useApiQuery<RefSuggestion[]>(['gap-suggestions', g.id], `/gaps/${g.id}/reference-suggestions`)
  const assoc = useApiMutation((rid: string) => api.post(`/gaps/${g.id}/references`, { reference_id: rid }), { invalidate: [keys.gap(g.id), ['gap-suggestions', g.id]], onError: (e) => toast.push(errorMessage(e, t), 'danger') })

  return (
    <>
      <header className={`rise relative mb-6 overflow-hidden rounded-3xl bg-gradient-to-br p-6 text-white shadow-[var(--shadow-md)] sm:p-8 ${SEV_HEAD[g.severity] ?? SEV_HEAD[1]}`}>
        <FileSearch aria-hidden className="absolute -right-6 -bottom-8 h-48 w-48 text-white/10" />
        <p className="mb-3 flex flex-wrap items-center gap-2 text-sm">
          <span className="rounded-full bg-white/20 px-2.5 py-0.5 text-xs font-semibold backdrop-blur">{t('gaps.case.file')}</span>
          <span className="rounded-full bg-white px-2.5 py-0.5 font-mono text-xs font-bold text-ink">{g.code}</span>
          <span className="rounded-full bg-white/20 px-2.5 py-0.5 text-xs font-bold">{t(`gaps.severity.${g.severity}`)}</span>
          <StatusBadge status={g.validation_status} />
        </p>
        <h1 className="relative max-w-4xl text-2xl font-extrabold text-white sm:text-3xl">{g.title}</h1>
        <p className="relative mt-3 flex flex-wrap gap-2 text-xs">
          {[[t('gaps.confidence'), enumLabel(g.confidence)], [t('gaps.cause'), enumLabel(g.cause)], ...(g.registry_state ? [[t('gaps.registry'), enumLabel(g.registry_state)]] : [])].map(([k, v]) => (
            <span key={k} className="rounded-lg bg-black/20 px-2.5 py-1"><span className="text-white/70">{k} · </span><strong>{v}</strong></span>
          ))}
        </p>
      </header>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-[minmax(0,1fr)_22rem]">
        <div className="flex min-w-0 flex-col gap-6">
          <section className="panel p-5 sm:p-6">
            <h2 className="mb-3 flex items-center gap-2 text-lg font-bold"><FileText className="h-5 w-5 text-brand" aria-hidden />{t('gaps.case.what')}</h2>
            <p className="mb-3"><NatureBadges g={g} /></p>
            <p className="whitespace-pre-wrap leading-relaxed">{g.description}</p>
            {g.consequence && (
              <div className="mt-4 flex gap-3 rounded-xl bg-accentsoft/70 p-4">
                <TriangleAlert className="mt-0.5 h-5 w-5 shrink-0 text-accent" aria-hidden />
                <p className="text-sm"><strong className="mb-0.5 block">{t('gaps.case.consequence')}</strong><span className="sr-only">{t('gaps.consequence')}: </span>{g.consequence}</p>
              </div>
            )}
            <dl className="mt-5 grid gap-4 border-t border-line pt-4 sm:grid-cols-2">
              <div><dt className="mb-1.5 text-xs font-semibold text-muted">{t('gaps.case.who')}</dt>
                <dd className="flex flex-wrap gap-1.5">{(g.institution_ids as string[]).length ? (g.institution_ids as string[]).map((id) => <span key={id} title={inst(id)?.name} className="inline-flex items-center gap-1 rounded-lg bg-brandsoft px-2 py-1 font-mono text-xs font-bold text-brand"><Landmark className="h-3 w-3" aria-hidden />{inst(id)?.code ?? id.slice(-6)}</span>) : '—'}</dd></div>
              <div><dt className="mb-1.5 text-xs font-semibold text-muted">{t('gaps.case.action')}</dt>
                <dd className="text-sm"><span className="font-medium">{actionLabel(g.action_code)}</span>{g.action_code && <code className="ml-2 rounded bg-surface2 px-1.5 py-0.5 text-xs text-muted">{g.action_code}</code>}{g.demand_derivation && <span className="ml-2 text-xs text-muted">{t('geo.derivation')}: {t(`geo.derivations.${g.demand_derivation}`, enumLabel(g.demand_derivation))}</span>}</dd></div>
            </dl>
            <p className="mt-4 text-sm"><Link to={`/audit/${g.exercise_id}`} className="inline-flex items-center gap-1 font-semibold">{t('gaps.openAudit')}<ArrowRight className="h-3.5 w-3.5" aria-hidden /></Link></p>
          </section>

          <CaseSection icon={Workflow} title={t('gaps.evidenceChain')} hint={t('gaps.case.chainHint')}><EvidenceChain g={g} /></CaseSection>

          <CaseSection icon={SearchX} title={t('gaps.negativeSearch')}>
            {(g.negative_searches ?? []).length === 0 ? <p className="text-sm text-muted">{t('gaps.noNegative')}</p> : (
              <ul className="flex flex-col gap-3">
                {(g.negative_searches ?? []).map((n) => {
                  const cov = n.corpus_coverage
                  return (
                    <li key={n.id} className="rounded-xl border border-line p-4 text-sm">
                      <p className="font-medium">{i18n.language.startsWith('fr') ? n.statement : (n.statement_en || n.statement)}</p>
                      <p className="mt-2 flex flex-wrap items-center gap-2"><Badge tone={NEG_TONE[n.effective_verdict ?? n.verdict] ?? 'neutral'}>{t(`gaps.negVerdict.${n.effective_verdict ?? n.verdict}`, n.effective_verdict ?? n.verdict)}</Badge>{n.legacy && <Badge tone="warn">{t('gaps.negLegacy')}</Badge>}
                        <span className="inline-flex items-center gap-2 text-xs text-muted">{t('gaps.corpusCoverage')}: {cov === null ? t('kb.noExpected') : fmtPct(cov)}
                          {cov !== null && <span className="h-1.5 w-20 overflow-hidden rounded-full bg-surface2"><span className={`block h-full ${cov >= 1 ? 'bg-ok' : 'bg-warn'}`} style={{ width: `${Math.min(100, cov * 100)}%` }} /></span>}</span></p>
                      <p className="mt-2 text-xs text-muted">{t('gaps.queries')}: {(n.queries as (string | { q: string })[]).map((x) => (typeof x === 'string' ? x : x.q)).join(' · ')} · {t('kb.languages')}: {(n.languages as string[]).join(', ')}</p>
                      {(n.reasons ?? []).length > 0 && <p className="text-xs text-muted">{t('gaps.negReasons')}: {(n.reasons as string[]).map((r) => t(`gaps.negReason.${r}`, r)).join(' · ')}</p>}
                      {(n.coverage_missing as string[]).length > 0 && <p className="mt-1 text-xs text-warn">{t('gaps.missingDocs')}: {(n.coverage_missing as string[]).join(', ')}</p>}
                    </li>
                  )
                })}
              </ul>
            )}
            {g.corpus_coverage !== null && <p className="mt-3 text-xs text-muted">{t('gaps.corpusCoverage')}: {fmtPct(g.corpus_coverage)}</p>}
          </CaseSection>

          <CaseSection icon={Globe2} title={t('gaps.references')}>
            {refStatus?.status === 'insufficient_sources' && <p role="status" className="mb-3 flex gap-2 rounded-xl bg-warnsoft p-3 text-sm"><TriangleAlert className="h-4 w-4 shrink-0 text-warn" aria-hidden />{refStatus.message}</p>}
            {(g.references ?? []).length === 0 ? <p className="text-sm text-muted">{t('gaps.noRefs')}</p> : <ul className="grid gap-3 md:grid-cols-2">{(g.references ?? []).map((r) => {
              const ref = (r.reference ?? {}) as Record<string, unknown>
              return (<li key={r.id} className="lift rounded-xl border border-line p-4 text-sm">
                <p className="mb-1 flex items-center justify-between gap-2"><strong className="inline-flex items-center gap-1.5"><Globe2 className="h-4 w-4 text-muted" aria-hidden />{String(ref.jurisdiction ?? '')}</strong><StatusBadge status={r.status} /></p>
                <p className="font-medium">{String(ref.instrument ?? '')} {ref.article ? `Art. ${String(ref.article)}` : ''}</p>
                <p className="mt-1 text-xs text-muted">{String(ref.summary ?? '')}</p>
                <div className="mt-3 flex gap-2"><Button size="sm" icon={<Check className="h-3.5 w-3.5" aria-hidden />} onClick={() => refs.mutate({ id: r.id, status: 'accepted' })}>{t('gaps.accept')}</Button><Button size="sm" variant="ghost" onClick={() => refs.mutate({ id: r.id, status: 'rejected' })}>{t('gaps.rejectRef')}</Button></div>
              </li>)
            })}</ul>}
            {(suggestions.data ?? []).length > 0 && (
              <div className="mt-4"><p className="mb-2 text-sm font-semibold">{t('gaps.suggestions')}</p>
                <ul className="flex flex-col gap-2 text-sm">{suggestions.data!.map((s) => (
                  <li key={s.reference_id} className="flex items-center gap-3 rounded-xl bg-surface2/60 px-3 py-2">
                    <span className="flex-1">{s.jurisdiction} — {s.instrument}</span>
                    <span className="h-1.5 w-16 overflow-hidden rounded-full bg-line" title={s.fit_score.toFixed(2)}><span className="block h-full bg-brand" style={{ width: `${Math.min(100, s.fit_score * 100)}%` }} /></span>
                    <Button size="sm" onClick={() => assoc.mutate(s.reference_id)}>{t('gaps.associate')}</Button>
                  </li>))}</ul></div>
            )}
          </CaseSection>

          <ReformSection gapId={g.id} />
          <ImprovementActions g={g} institutions={institutions} />
        </div>

        <aside aria-label={t('gaps.review')} className="flex flex-col gap-6 xl:sticky xl:top-36 xl:self-start">
          <section className="panel p-5">
            <h2 className="mb-1 flex items-center gap-2 text-lg font-bold"><Scale className="h-5 w-5 text-brand" aria-hidden />{t('gaps.case.verdict')}</h2>
            <p className="mb-4 text-xs text-muted">{t('gaps.case.verdictHint')}</p>
            <form className="flex flex-col gap-4" onSubmit={(e) => { e.preventDefault(); review.mutate(undefined) }}>
              <div role="radiogroup" aria-label={t('gaps.reviewAction')} className="grid grid-cols-1 gap-2">
                {['confirm', 'dispute', 'reject', 'comment', 'reopen'].map((a) => (
                  <ChoiceCard key={a} icon={ACTION_ICON[a]} tone={ACTION_TONE[a]} title={t(`gaps.actions.${a}`)} description={action === a ? t(`gaps.case.actionDesc.${a}`) : undefined} checked={action === a} onSelect={() => setAction(a)} />
                ))}
              </div>
              <div>
                <p className="mb-2 text-sm font-medium">{t('gaps.case.realityQ')}</p>
                <div role="radiogroup" aria-label={t('gaps.reality')} className="flex flex-wrap gap-1.5">
                  {['real', 'partially_real', 'not_real'].map((a) => (
                    <button key={a} type="button" role="radio" aria-checked={reality === a} onClick={() => setReality(reality === a ? '' : a)}
                      className={`rounded-full border px-3 py-1.5 text-sm font-medium transition-all active:scale-95 ${reality === a ? 'border-brand bg-brand text-brandfg' : 'border-line hover:border-brand/50'}`}>{t(`gaps.realityLabels.${a}`)}</button>
                  ))}
                </div>
              </div>
              <Field label={t('gaps.reason')} required={needsReason} hint={needsReason ? t('gaps.reasonRequired') : undefined}><Textarea rows={3} value={comment} onChange={(e) => setComment(e.target.value)} /></Field>
              <Button type="submit" variant="primary" className="w-full" disabled={needsReason && !comment.trim()} loading={review.isPending}>{t('gaps.submitReview')}</Button>
            </form>
          </section>
          <section className="panel p-5">
            <h2 className="mb-3 flex items-center gap-2 font-bold"><History className="h-4 w-4 text-brand" aria-hidden />{t('gaps.history')}</h2>
            {(g.reviews ?? []).length === 0 ? <p className="text-sm text-muted">{t('gaps.noReviews')}</p> : (
              <ol className="relative flex flex-col gap-4 border-l-2 border-line pl-4 text-sm">{(g.reviews ?? []).map((r) => (
                <li key={r.id} className="relative"><span aria-hidden className="absolute top-1 -left-[23px] h-3 w-3 rounded-full border-2 border-surface bg-brand" />
                  <p className="flex flex-wrap items-center gap-1.5"><Badge tone="info">{t(`gaps.actions.${r.action}`, enumLabel(r.action))}</Badge><span className="text-xs text-muted">{enumLabel(r.from_status)} → {enumLabel(r.to_status)}</span>{r.reality_label && <Badge tone="neutral">{t(`gaps.realityLabels.${r.reality_label}`, enumLabel(r.reality_label))}</Badge>}</p>
                  <p className="mt-0.5 text-xs text-muted">{r.reviewer} · {fmtDateTime(r.created_at)}</p>{r.comment && <p className="mt-1">{r.comment}</p>}</li>
              ))}</ol>
            )}
          </section>
        </aside>
      </div>
    </>
  )
}

function ImprovementActions({ g, institutions }: { g: GapDetail; institutions: Institution[] }) {
  const { t } = useTranslation()
  const enumLabel = useEnumLabel()
  const toast = useToast()
  const [d, setD] = useState({ description: '', owner: '', due: '', kpi: '' })
  const add = useApiMutation(() => api.post(`/gaps/${g.id}/improvement-actions`, { description: d.description, owner_institution_id: d.owner || null, due_date: d.due || null, kpi: d.kpi || null }), {
    invalidate: [keys.gap(g.id)], onSuccess: () => setD({ description: '', owner: '', due: '', kpi: '' }), onError: (e) => toast.push(errorMessage(e, t), 'danger'),
  })
  const upd = useApiMutation((v: { id: string; status: string }) => api.patch(`/improvement-actions/${v.id}`, { status: v.status }), { invalidate: [keys.gap(g.id)] })
  const acts = (g.improvement_actions ?? []) as { id: string; description: string; status: string; due_date: string | null; kpi: string | null; owner_institution_id: string | null }[]
  return (
    <CaseSection icon={ListChecks} title={t('gaps.improvement')} hint={t('gaps.improvementHint')}>
      <ul className="mb-2 flex flex-col gap-1 text-sm">{acts.map((a) => (
        <li key={a.id} className="flex flex-wrap items-center gap-2 rounded-xl border border-line p-3">{a.description} <StatusBadge status={a.status} /> <span className="text-xs text-muted">{institutions.find((i) => i.id === a.owner_institution_id)?.code} {a.due_date} {a.kpi}</span>
          <Select aria-label={t('common.status')} className="!mt-1 !w-auto" value={a.status} onChange={(e) => upd.mutate({ id: a.id, status: e.target.value })}>{['planned', 'in_progress', 'done', 'dropped'].map((s) => <option key={s} value={s}>{enumLabel(s)}</option>)}</Select></li>
      ))}</ul>
      <form className="grid gap-2 sm:grid-cols-2" onSubmit={(e) => { e.preventDefault(); if (d.description.trim()) add.mutate(undefined) }}>
        <Field label={t('common.description')} className="sm:col-span-2"><Input value={d.description} onChange={(e) => setD({ ...d, description: e.target.value })} /></Field>
        <Field label={t('gaps.owner')}><Select value={d.owner} onChange={(e) => setD({ ...d, owner: e.target.value })}><option value="">—</option>{institutions.map((i) => <option key={i.id} value={i.id}>{i.code}</option>)}</Select></Field>
        <Field label={t('gaps.due')}><Input type="date" value={d.due} onChange={(e) => setD({ ...d, due: e.target.value })} /></Field>
        <Field label="KPI" className="sm:col-span-2"><Input value={d.kpi} onChange={(e) => setD({ ...d, kpi: e.target.value })} /></Field>
        <div><Button type="submit" loading={add.isPending}>{t('gaps.addAction')}</Button></div>
      </form>
    </CaseSection>
  )
}
