import { useId, useMemo, useState, type ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import type { TFunction } from 'i18next'
import type { DecisionTimeline as Timeline, TimelineEntry, TimelineText } from '@/api/loose'
import { Badge, Button, Mono, Table, TBody, Td, Th, THead, Tr, type Tone } from '@/components/ui'

/**
 * Chronologie des décisions (annexe A5) : lecture de `content.decision_timeline` produit par le backend.
 * Règles : aucun recalcul (ordre, liens, statuts et plafonds viennent du backend) ; tout texte est un nœud React (jamais de HTML) ;
 * un statut non « disponible » n'est jamais présenté comme une chronologie vide ; le texte libre est signalé « non vérifié » et
 * n'est JAMAIS affiché pour un rapport public ; une version sans chronologie (schéma /1) n'affiche rien.
 */
const PAGE = 100
const MAX_TEXT = 400
const rec = (x: unknown): x is Record<string, unknown> => typeof x === 'object' && x !== null && !Array.isArray(x)
const clip = (x: unknown, n = 120): string => (typeof x === 'string' ? x : typeof x === 'number' && Number.isFinite(x) ? String(x) : '').slice(0, n)
const int = (x: unknown): number | null => (typeof x === 'number' && Number.isInteger(x) ? x : null)
const ints = (x: unknown): number[] => (Array.isArray(x) ? x.filter((v): v is number => int(v) !== null) : [])
const UNRECORDED = ['human_step_skip', 'human_task_cancelled', 'rejected_command', 'rejected_human_decision', 'ask_legal_answer_checks']
const MAX_RANGES = 50                    // plafond du backend : jamais plus d'éléments affichés que lui
const SAFE_KEY = /^[A-Za-z0-9_]{1,40}$/

const STATUS_TONE: Record<string, Tone> = { available: 'ok', unavailable: 'danger', unverified: 'warn', unverified_partial: 'warn', inconsistent: 'danger' }

function label(t: TFunction, ns: string, v: unknown): string {
  const s = clip(v, 60)
  return s && SAFE_KEY.test(s) ? t(`reports.timeline.${ns}.${s}`, { defaultValue: s }) : s
}
/** Texte dynamique isolé du sens de lecture environnant (le backend retire déjà les caractères de contrôle). */
const B = ({ children }: { children: ReactNode }) => <bdi>{children}</bdi>
function enumLabel(t: TFunction, v: unknown): string {
  return label(t, 'enum', v) || '—'
}

function Untrusted({ items, withhold }: { items: Record<string, TimelineText> | undefined; withhold: boolean }) {
  const { t } = useTranslation()
  const rows = rec(items) ? Object.entries(items).filter(([, v]) => rec(v)) : []
  if (rows.length === 0) return null
  if (withhold) return <p className="mt-1 text-xs text-muted">{t('reports.timeline.withheld')}</p>
  return (
    <div className="mt-1 space-y-0.5 text-xs italic">
      {rows.map(([k, v]) => {
        const text = clip(v.text, MAX_TEXT)
        const cut = v.truncated === true
        const n = int(v.original_length)
        return (
          <p key={k} className="border-l-2 border-line pl-1.5">
            <span className="not-italic font-semibold">{t('reports.timeline.untrustedShort')} </span>
            {SAFE_KEY.test(k) && <span className="not-italic text-muted">{label(t, 'field', k)} · </span>}
            <bdi>{cut ? t('reports.timeline.untrustedCut', { text, n: n ?? '?' }) : text}</bdi>
          </p>
        )
      })}
    </div>
  )
}

function List({ items }: { items: [string, ReactNode][] }) {
  return (
    <ul className="space-y-0.5 text-xs">
      {items.map(([k, v]) => <li key={k}><span className="text-muted">{k}: </span>{v}</li>)}
    </ul>
  )
}

function detail(t: TFunction, e: TimelineEntry, withhold: boolean): ReactNode {
  const f = rec(e.fields) ? e.fields : {}
  const F = (k: string) => t(`reports.timeline.field.${k}`)
  const N = (k: string) => t(`reports.timeline.notes.${k}`)
  const yes = (v: unknown) => (v === true ? t('reports.timeline.yes') : v === false ? t('reports.timeline.no') : '—')
  const more = (shown: number, total: unknown) => { const n = int(total); return n !== null && n > shown ? <span className="text-muted"> ({t('reports.timeline.moreOf', { n: n - shown, total: n })})</span> : null }
  const note = (k: string) => <p key={k} className="mt-1 text-xs font-semibold text-warn">{N(k)}</p>
  const notes: ReactNode[] = []
  let body: ReactNode
  switch (e.kind) {
    case 'DECISION': {
      const basis = Array.isArray(f.legal_basis) ? f.legal_basis.filter(rec) : []
      const checks = Array.isArray(f.citation_checks) ? f.citation_checks.filter(rec) : []
      if (f.author === 'fallback') notes.push(note('fallback'))
      if (f.status === 'not_recorded') notes.push(note('not_recorded'))
      if (f.status === 'not_verified') notes.push(note('not_verified'))
      body = <List items={[
        [F('status'), enumLabel(t, f.status)], [F('author'), enumLabel(t, f.author)], [F('outcome'), enumLabel(t, f.outcome)],
        [F('actionCode'), <B key="ac">{clip(f.action_code, 60) || '—'}</B>], [F('confidence'), enumLabel(t, f.confidence)],
        [F('rationale'), f.rationale_present === true ? t('reports.timeline.rationalePresent') : t('reports.timeline.rationaleAbsent')],
        [F(withhold ? 'legalBasis' : 'legalBasisUntrusted'), <>{basis.length === 0 ? '—' : basis.map((b, i) => (
          <span key={i} className="mr-2 inline-block"><B>{t(withhold ? 'reports.timeline.legalItemWithheld' : 'reports.timeline.legalItem', { chunk: clip(b.chunk_id, 60) || '—', article: clip(b.article, 80) || '—', check: enumLabel(t, b.check), reason: enumLabel(t, b.reason) })}</B></span>))}{more(basis.length, f.legal_basis_total)}</>],
        [F('citationChecks'), <>{checks.length === 0 ? '—' : checks.map((c, i) => <span key={i} className="mr-2 inline-block">{t('reports.timeline.ckLine', { seq: int(c.seq) ?? '?', passed: int(c.passed) ?? '?', total: int(c.total) ?? '?' })}</span>)}{more(checks.length, f.citation_checks_total)}</>],
      ]} />
      break
    }
    case 'BOARD': {
      const replies = ints(f.linked_replies)
      const items: [string, ReactNode][] = [[F('to'), <B key="to">{clip(f.to, 40) || '—'}</B>], [F('msgType'), enumLabel(t, f.msg_type)], [F('replyStatus'), enumLabel(t, f.reply_status)]]
      if (clip(f.in_reply_to, 60)) items.push([F('replyTo'), <><B>{clip(f.in_reply_to, 60)}</B> — {f.in_reply_to_resolved === true ? F('resolved') : F('unresolved')}</>])
      if (f.msg_type === 'REQUEST' && replies.length === 0 && (int(f.linked_replies_total) ?? 0) === 0 && !(rec(e.omitted_refs) && (int(e.omitted_refs.linked_replies) ?? 0) > 0)) items.push([F('replies'), F('noneLinked')])
      body = <List items={items} />
      break
    }
    case 'CORRECTION':
      body = <List items={[[F('corrects'), int(f.corrects_seq) !== null ? `#${int(f.corrects_seq)}` : '—'], [F('replacement'), yes(f.has_replacement)]]} />
      break
    case 'ERROR':
      body = <List items={[[F('component'), <B key="c">{clip(f.component, 60) || '—'}</B>], [F('nextAction'), <B key="n">{clip(f.next_action, 60) || '—'}</B>]]} />
      break
    case 'STATE':
      body = <List items={[[F('from'), enumLabel(t, f.from)], [F('to'), enumLabel(t, f.to)], [F('reason'), <B key="r">{clip(f.reason, 80) || '—'}</B>]]} />
      break
    case 'SEAT':
      if (f.changes_seat_controller === false) notes.push(note('no_change'))
      body = <List items={[[F('from'), enumLabel(t, f.from)], [F('to'), enumLabel(t, f.to)], [F('reason'), enumLabel(t, f.reason_code)]]} />
      break
    case 'HUMAN':
      body = <List items={[[F('task'), enumLabel(t, f.task_kind)], ...(clip(f.fallback, 40) ? [[F('fallback'), enumLabel(t, f.fallback)] as [string, ReactNode]] : [])]} />
      break
    case 'FACILITATOR':
      body = <List items={[[F('command'), enumLabel(t, f.command)], ...(int(f.extend_budget) !== null ? [[F('extendBudget'), String(int(f.extend_budget))] as [string, ReactNode]] : [])]} />
      break
    case 'INJECT':
      body = <List items={[
        [F('recipients'), <><B>{(Array.isArray(f.recipients) ? f.recipients : []).map((x) => clip(x, 30)).join(', ') || '—'}</B>{more(Array.isArray(f.recipients) ? f.recipients.length : 0, f.recipients_total)}</>],
        [F('tags'), <><B>{(Array.isArray(f.tags) ? f.tags : []).map((x) => clip(x, 30)).join(', ') || '—'}</B>{more(Array.isArray(f.tags) ? f.tags.length : 0, f.tags_total)}</>],
        [F('faultMode'), <B key="fm">{clip(f.fault_mode, 40) || '—'}</B>],
      ]} />
      break
    default:
      body = <span className="text-xs text-muted">—</span>
  }
  if (e.controller_basis === 'deadline_takeover') notes.push(note('takeover'))
  return <>{body}{notes}</>
}

function TimelineFrame({ title, children }: { title: string; children: ReactNode }) {
  const id = useId()
  return <section className="mt-6" aria-labelledby={id}><h3 id={id} className="mb-3 text-base font-bold">{title}</h3>{children}</section>
}

export function DecisionTimelineSection({ content, confidentiality }: { content: Record<string, unknown> | null | undefined; confidentiality?: string | null }) {
  const { t } = useTranslation()
  const [limit, setLimit] = useState(PAGE)
  const raw = rec(content) ? content.decision_timeline : undefined
  const tl = rec(raw) ? (raw as Timeline) : null
  // index de lecture des liens fournis par le backend (aucun lien n'est déduit côté client)
  const replyTo = useMemo(() => {
    const m = new Map<number, number>()
    for (const ln of Array.isArray(tl?.links) ? tl.links : []) if (rec(ln) && ln.kind === 'reply' && int(ln.from_seq) !== null && int(ln.to_seq) !== null) m.set(ln.from_seq as number, ln.to_seq as number)
    return m
  }, [tl])
  if (raw === undefined || raw === null) return null            // version /1 ou sans chronologie : rien à montrer
  const title = t('reports.timeline.title')
  if (!tl) return <TimelineFrame title={title}><p role="note" className="rounded border-2 border-warn bg-warnsoft p-2 text-sm font-semibold text-warn">{t('reports.timeline.unreadable')}</p></TimelineFrame>

  const cover = rec(content?.cover) ? content.cover : {}
  const withhold = confidentiality === 'public' || cover.confidentiality === 'public' || tl.free_text_withheld === true
  const status = clip(tl.status, 40)
  const known = Object.keys(STATUS_TONE).includes(status)
  const entries = (Array.isArray(tl.entries) ? tl.entries : []).filter(rec) as TimelineEntry[]
  const tr = rec(tl.truncation) ? tl.truncation : {}
  const cnt = rec(tl.counts) ? tl.counts : {}
  const ver = rec(tl.verification) ? tl.verification : {}
  const ai = clip(tl.ai_mode, 32)
  const policy = clip(tr.policy, 32)
  const ranges = (Array.isArray(tr.omitted_ranges) ? tr.omitted_ranges : []).filter(rec).slice(0, MAX_RANGES)
  const rangesTotal = int(tr.omitted_ranges_total) ?? ranges.length
  const counts = (o: unknown, none: string) => (rec(o) ? Object.entries(o).filter(([, n]) => int(n) !== null).map(([k, n]) => t('reports.timeline.countItem', { name: k === '' ? none : k, n })).join(' · ') : '')
  const bySeat = counts(tr.omitted_by_seat, t('reports.timeline.noSeat'))
  const byInject = counts(tr.omitted_by_inject, t('reports.timeline.noInject'))
  const byKind = rec(tr.omitted_by_kind) ? Object.entries(tr.omitted_by_kind).filter(([, n]) => int(n) !== null).map(([k, n]) => t('reports.timeline.countItem', { name: label(t, 'kind', k), n })).join(' · ') : ''
  const listed = status === 'available' || status === 'unverified_partial'
  const unrecorded = (Array.isArray(tl.unrecorded_notes) ? tl.unrecorded_notes : []).map((x) => clip(x, 60)).filter((x) => UNRECORDED.includes(x))
  const kept = int(tr.kept) ?? entries.length
  const omitted = int(tr.omitted) ?? 0
  const candidates = int(cnt.candidates) ?? kept + omitted
  const anchors = int(tr.anchors_omitted) ?? 0
  const shown = entries.slice(0, limit)
  const note = 'mb-2 rounded border-2 p-2 text-sm'
  const countsNotices = Object.fromEntries(['invalid_events', 'beyond_bound', 'corrections_target_not_projected', 'unlinked_citation_checks'].map((k) => [k, int(cnt[k]) ?? 0]).filter(([, n]) => (n as number) > 0))
  const linksOmitted = int(cnt.links_omitted) ?? 0

  return (
    <TimelineFrame title={title}>
      <p className="mb-2 text-sm text-muted">{t('reports.timeline.intro')}</p>
      <div className="mb-2 flex flex-wrap items-center gap-2">
        <Badge tone={STATUS_TONE[status] ?? 'warn'}>{t(`reports.timeline.status.${known ? status : 'unknown'}`)}</Badge>
        {listed && <span className="text-xs text-muted">{t('reports.timeline.countsLine', { candidates, kept: entries.length, asOf: int(tl.effective_to_seq) ?? int(tl.as_of_seq) ?? '—' })}</span>}
      </div>
      {listed && <p className="mb-2 text-xs text-muted">{t('reports.timeline.boundLine', { bound: int(tl.effective_to_seq) ?? int(tl.as_of_seq) ?? '—', hash: clip(tl.head_hash, 16) || '—', version: clip(tl.timeline_version, 24) || '—' })}</p>}
      {status !== 'available' && (
        <p role="note" className={`${note} border-warn bg-warnsoft font-semibold text-warn`}>
          {t(`reports.timeline.statusNote.${known ? status : 'unknown'}`)}
          {clip(tl.reason, 60) && <> {t('reports.timeline.reasonLine', { reason: label(t, 'reason', tl.reason) || t('reports.timeline.reasonUnknown') })}</>}
        </p>
      )}
      {ver.ok === false && <p role="note" className={`${note} border-danger bg-dangersoft font-semibold text-danger`}>{t('reports.timeline.verifyFailed', { seq: int(ver.first_bad_seq) ?? '?' })}</p>}
      {ai === 'scripted' ? <p role="note" className={`${note} border-warn bg-warnsoft font-semibold text-warn`}>{t('reports.timeline.noAi')}</p>
        : ai === 'cassette' ? <p role="note" className={`${note} border-info bg-infosoft text-info`}>{t('reports.timeline.replay')}</p>
        : ai !== 'ai' ? <p role="note" className={`${note} border-warn bg-warnsoft font-semibold text-warn`}>{t('reports.timeline.aiUnknown')}</p> : null}
      {withhold && <p role="note" className={`${note} border-line bg-surface2`}>{t('reports.timeline.withheld')}</p>}
      {tl.truncated === true && (
        <div role="note" className={`${note} border-warn bg-warnsoft`}>
          <p className="font-semibold">{t(policy === 'balanced-2' ? 'reports.timeline.sampled' : policy === '' ? 'reports.timeline.truncatedOld' : 'reports.timeline.truncatedGeneric', { kept, candidates, omitted })}</p>
          {anchors > 0 && <p>{t('reports.timeline.anchorsOmitted', { n: anchors })}</p>}
          {ranges.length > 0 && (
            <p className="text-xs">{t('reports.timeline.omittedRanges')}{ranges.map((r) => t('reports.timeline.rangeItem', { from: int(r.from_seq) ?? '?', to: int(r.to_seq) ?? '?', count: int(r.count) ?? '?' })).join(' · ')}
              {rangesTotal > ranges.length && ` · ${t('reports.timeline.rangesMore', { n: rangesTotal - ranges.length })}`}</p>
          )}
          {byKind && <p className="text-xs">{t('reports.timeline.omittedByKind')}{byKind}</p>}
          {bySeat && <p className="text-xs">{t('reports.timeline.omittedBySeat')}{bySeat}</p>}
          {byInject && <p className="text-xs">{t('reports.timeline.omittedByInject')}{byInject}</p>}
        </div>
      )}
      {entries.length === 0 ? (listed ? <p className="text-sm text-muted">{t('reports.timeline.empty')}</p> : null) : (
        <>
          <Table caption={t('reports.timeline.table.caption')}>
            <THead><Tr>{['seq', 'time', 'inject', 'seat', 'kind', 'controller', 'detail', 'links'].map((c) => <Th key={c}>{t(`reports.timeline.table.${c}`)}</Th>)}</Tr></THead>
            <TBody>
              {shown.map((e, i) => {
                const seq = int(e.seq)
                const om = rec(e.omitted_refs) ? e.omitted_refs : {}
                const f = rec(e.fields) ? e.fields : {}
                const to = seq !== null ? replyTo.get(seq) : undefined
                const links: string[] = []
                if (to !== undefined) links.push(t('reports.timeline.link.replyTo', { seq: to }))
                const replies = ints(f.linked_replies)
                const extra = (shownN: number, total: unknown) => { const n = int(total); return n !== null && n > shownN ? ` (+${n - shownN})` : '' }
                if (replies.length) links.push(t('reports.timeline.link.replies', { list: replies.map((n) => `#${n}`).join(', ') + extra(replies.length, f.linked_replies_total) }))
                const cb = ints(e.corrected_by)
                if (cb.length) links.push(t('reports.timeline.link.correctedBy', { list: cb.map((n) => `#${n}`).join(', ') + extra(cb.length, e.corrected_by_total) }))
                if (e.kind === 'CORRECTION' && int(f.corrects_seq) !== null) links.push(f.target_projected === true && f.target_shown === false ? t('reports.timeline.link.targetOutside', { seq: int(f.corrects_seq) }) : t('reports.timeline.link.corrects', { seq: int(f.corrects_seq) }))
                const notes: string[] = []
                if (om.in_reply_to === true) notes.push(t('reports.timeline.omittedRef.in_reply_to'))
                if ((int(om.linked_replies) ?? 0) > 0) notes.push(t('reports.timeline.omittedRef.linked_replies', { n: int(om.linked_replies) }))
                if ((int(om.corrected_by) ?? 0) > 0) notes.push(t('reports.timeline.omittedRef.corrected_by', { n: int(om.corrected_by) }))
                const who = clip(e.controller_at_act, 20)
                return (
                  <Tr key={`${seq ?? 'x'}-${i}`}>
                    <Td><Mono>{seq !== null ? `#${seq}` : '—'}</Mono></Td>
                    <Td className="text-xs">{clip(e.real_time, 40) || '—'}{clip(e.sim_time, 40) ? <div className="text-muted">{clip(e.sim_time, 40)}</div> : null}</Td>
                    <Td className="text-xs"><B>{clip(e.inject_ref, 40) || '—'}</B>{int(e.round) !== null ? ` / ${int(e.round)}` : ''}</Td>
                    <Td className="text-xs"><B>{clip(e.seat, 20) || '—'}</B>{clip(e.institution, 60) ? <div className="text-muted"><B>{clip(e.institution, 60)}</B></div> : null}</Td>
                    <Td className="text-xs font-semibold">{label(t, 'kind', e.kind) || '—'}</Td>
                    <Td className="text-xs">
                      {who ? t('reports.timeline.controllerLine', { who: enumLabel(t, who), basis: label(t, 'basis', e.controller_basis) || '—' }) : '—'}
                      {clip(e.seat_controller, 20) && e.seat_controller !== e.controller_at_act && <div className="text-muted">{t('reports.timeline.field.seatController')}: {enumLabel(t, e.seat_controller)}</div>}
                      {clip(e.provider, 40) && <div className="text-muted">{t('reports.timeline.field.provider')}: <B>{clip(e.provider, 40)}</B></div>}
                      {e.controller_conflict === true && <div><Badge tone="warn">{t('reports.timeline.conflict')}</Badge></div>}
                    </Td>
                    <Td>{detail(t, e, withhold)}<Untrusted items={e.untrusted_text} withhold={withhold} /></Td>
                    <Td className="text-xs">
                      {links.map((l, j) => <div key={j}>{l}</div>)}
                      {notes.map((n, j) => <div key={j} className="font-semibold text-warn">{n}</div>)}
                      {links.length === 0 && notes.length === 0 && '—'}
                    </Td>
                  </Tr>
                )
              })}
            </TBody>
          </Table>
          <p className="mt-2 flex flex-wrap items-center gap-2 text-xs text-muted">
            <span aria-live="polite">{t('reports.timeline.showing', { shown: shown.length, total: entries.length })}</span>
            {shown.length < entries.length && <Button size="sm" onClick={() => setLimit((n) => n + PAGE)}>{t('reports.timeline.showMore', { n: Math.min(PAGE, entries.length - shown.length) })}</Button>}
          </p>
          <div className="mt-3 space-y-1 text-xs text-muted">
            <p>{t('reports.timeline.citations')}</p>
            {!withhold && <p>{t('reports.timeline.freeText')}</p>}
          </div>
        </>
      )}
      {(Object.entries(countsNotices).length > 0 || linksOmitted > 0) && (
        <ul className="mt-3 list-disc pl-5 text-xs">
          {Object.entries(countsNotices).map(([k, n]) => <li key={k}>{t(`reports.timeline.countsNotice.${k}`, { n })}</li>)}
          {linksOmitted > 0 && <li>{t('reports.timeline.linksOmitted', { n: linksOmitted })}</li>}
        </ul>
      )}
      {unrecorded.length > 0 && (
        <div className="mt-3 text-xs">
          <p className="font-semibold">{t('reports.timeline.unrecordedTitle')}</p>
          <ul className="list-disc pl-5">{unrecorded.map((k) => <li key={k}>{label(t, 'unrecorded', k)}</li>)}</ul>
        </div>
      )}
      {withhold && tl.free_text_withheld !== true && <p role="note" className="mt-3 text-xs font-semibold text-warn">{t('reports.timeline.rawNote')}</p>}
    </TimelineFrame>
  )
}
