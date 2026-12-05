import { afterEach, describe, expect, it } from 'vitest'
import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import i18n from '@/i18n'
import { axeViolations, mockFetch, renderPage } from '@/test/utils'
import { DecisionTimelineSection } from './DecisionTimeline'
import { ReportsPage } from './ReportsPage'
import source from './DecisionTimeline.tsx?raw'

// Statut : AUTOMATED_TESTS_PASS sur des DTO SYNTHÉTIQUES (aucun vrai agent, aucun vrai ledger : validation réelle = NOT TESTED).
const ID = (n: string) => n.padEnd(26, '0').toUpperCase()

const entry = (seq: number, kind: string, over: Record<string, unknown> = {}) => ({
  seq, kind, real_time: `2026-11-21T08:${String(seq % 60).padStart(2, '0')}:00.000Z`, sim_time: null, inject_ref: 'inj-001', round: 1, seat: 'MET', institution: 'Météo',
  controller_at_act: 'agent', controller_basis: 'act_author', seat_controller: 'agent', controller_conflict: false, provider: 'scripted',
  refs: { seq, msg_id: null, decision_id: null }, fields: {}, untrusted_text: {}, corrected_by: [], corrected_by_total: 0,
  omitted_refs: { in_reply_to: false, linked_replies: 0, corrected_by: 0, corrects: false }, ...over,
})
const decision = (seq: number, over: Record<string, unknown> = {}) => entry(seq, 'DECISION', {
  fields: { status: 'recorded', author: 'agent', outcome: 'act', action_code: 'act_a', confidence: 'high', rationale_present: true, legal_basis: [{ chunk_id: 'c1', article: 'Art. 12', check: 'pass', reason: 'ok' }], legal_basis_total: 1, citation_checks: [{ seq: 40, total: 2, passed: 1 }], citation_checks_total: 1 },
  untrusted_text: { action: { text: 'Activer le plan crue', truncated: false, original_length: 20 } }, ...over,
})
const timeline = (over: Record<string, unknown> = {}) => ({
  timeline_version: 'timeline-1.1', status: 'available', reason: null, as_of_seq: 9, ai_mode: 'ai', truncated: false,
  verification: { ok: true, first_bad_seq: null, reason: null },
  truncation: { truncated: false, kept: 3, omitted: 0, policy: 'all', omitted_by_kind: {}, omitted_ranges: [], omitted_ranges_total: 0, anchors_omitted: 0, omitted_by_seat: {}, omitted_by_inject: {} },
  counts: { candidates: 3, kept: 3, omitted: 0 }, links: [], entries: [entry(1, 'INJECT', { fields: { recipients: ['MET'], recipients_total: 1, tags: ['flood'], tags_total: 1, fault_mode: 'none' }, controller_at_act: null }), decision(2), entry(3, 'STATE', { fields: { from: 'running', to: 'paused', reason: 'r' } })],
  ...over,
})
const show = (tl: unknown, extra: { conf?: string | null; cover?: Record<string, unknown> } = {}) =>
  render(<DecisionTimelineSection content={{ schema: 'alerte.report/2', cover: extra.cover ?? {}, ...(tl === undefined ? {} : { decision_timeline: tl }) }} confidentiality={extra.conf} />)

afterEach(async () => { await i18n.changeLanguage('en') })

describe('DecisionTimeline — lecture', () => {
  it('1. une version sans chronologie (schéma /1) n\'affiche rien', () => {
    const { container } = render(<DecisionTimelineSection content={{ schema: 'alerte.report/1', title: 'old' }} />)
    expect(container).toBeEmptyDOMElement()
    expect(render(<DecisionTimelineSection content={null} />).container).toBeEmptyDOMElement()
  })

  it('2. affiche un tableau légendé dans l\'ORDRE du backend, sans tri ni recalcul', () => {
    show(timeline({ entries: [entry(30, 'STATE'), entry(2, 'STATE'), entry(11, 'STATE')], counts: { candidates: 3 } }))
    const table = screen.getByRole('table', { name: /decision timeline entries, in ledger order/i })
    const rows = within(table).getAllByRole('row').slice(1)
    expect(rows.map((r) => within(r).getAllByRole('cell')[0].textContent)).toEqual(['#30', '#2', '#11'])
    expect(screen.getByText('Available')).toBeInTheDocument()
  })

  it('3. détaille chaque type d\'entrée (décision, message, correction, erreur, siège, commande)', () => {
    show(timeline({ entries: [
      decision(2), entry(3, 'BOARD', { fields: { to: 'DPC', msg_type: 'OBJECTION', reply_status: 'refused' } }),
      entry(4, 'CORRECTION', { fields: { corrects_seq: 2, has_replacement: true, target_shown: true } }), entry(5, 'ERROR', { fields: { component: 'llm', next_action: 'retry' } }),
      entry(6, 'SEAT', { fields: { from: 'agent', to: 'human', reason_code: 'seat_switch' } }), entry(7, 'FACILITATOR', { fields: { command: 'pause', extend_budget: null } })] }))
    expect(screen.getByText('c1 · Art. 12 · pass (ok)')).toBeInTheDocument()
    expect(screen.getByText('#40: 1 of 2 citation(s) passed')).toBeInTheDocument()
    expect(screen.getByText(/^Legal basis \(article text unverified\)/)).toBeInTheDocument()
    expect(screen.getByText(/recorded \(text never shown here\)/)).toBeInTheDocument()
    expect(screen.getByText('objection')).toBeInTheDocument()
    expect(screen.getByText('refused')).toBeInTheDocument()
    expect(screen.getByText('llm')).toBeInTheDocument()
    expect(screen.getByText('pause')).toBeInTheDocument()
    expect(screen.getByText(/^Corrects seq:|^Corrects:/).parentElement).toHaveTextContent('#2')   // CORRECTION : cible
    expect(screen.getByText('seat switch')).toBeInTheDocument()                          // SEAT : motif traduit
  })

  it('3b. une tâche humaine, une décision de repli, une reprise après échéance et une absence de changement sont expliquées', () => {
    show(timeline({ entries: [
      entry(2, 'HUMAN', { fields: { task_kind: 'expired', fallback: 'agent_takeover' } }),
      decision(3, { fields: { ...decision(3).fields, author: 'fallback', status: 'not_verified' }, controller_basis: 'deadline_takeover', controller_at_act: 'agent' }),
      decision(4, { fields: { ...decision(4).fields, status: 'not_recorded' } }),
      entry(5, 'SEAT', { fields: { from: 'agent', to: 'agent', reason_code: 'deadline_expired', changes_seat_controller: false } }),
      entry(6, 'BOARD', { fields: { to: 'DPC', msg_type: 'REQUEST', linked_replies: [], linked_replies_total: 0, in_reply_to: 'm0', in_reply_to_resolved: false } })] }))
    expect(screen.getByText('expired')).toBeInTheDocument()
    expect(screen.getByText('agent takeover')).toBeInTheDocument()
    expect(screen.getByText(/substituted by the runtime, not an institutional decision/)).toBeInTheDocument()
    expect(screen.getByText(/citation verification did not succeed/)).toBeInTheDocument()
    expect(screen.getByText(/no decision was recorded for this activation/)).toBeInTheDocument()
    expect(screen.getByText(/seat controller stays human/)).toBeInTheDocument()
    expect(screen.getByText(/does not change the seat controller/)).toBeInTheDocument()
    expect(screen.getByText(/reference NOT resolved in the ledger/)).toBeInTheDocument()
    expect(screen.getByText(/no linked reply recorded \(not a refusal\)/)).toBeInTheDocument()
  })

  it('4. un statut « indisponible » n\'est JAMAIS présenté comme une chronologie vide', () => {
    show(timeline({ status: 'unavailable', reason: 'source_changed', entries: [], counts: {} }))
    expect(screen.getByText('Unavailable')).toBeInTheDocument()
    expect(screen.getByText(/TIMELINE UNAVAILABLE: it is not presented as complete/)).toBeInTheDocument()
    expect(screen.getByText(/ledger changed during the read/)).toBeInTheDocument()
    expect(screen.queryByText(/candidate entries/)).toBeNull()                          // jamais « 0 entrées » à côté d'un statut dégradé
    expect(screen.queryByText(/no entry to show/i)).toBeNull()
    expect(screen.queryByRole('table')).toBeNull()
  })

  it.each([['unverified', /NOT VERIFIABLE.*no entry is shown/i], ['unverified_partial', /PARTIAL: only the verified part/i], ['inconsistent', /INCONSISTENT: the ledger data is contradictory; no entry is shown/i]])('5. le statut %s a son propre avertissement', (status, re) => {
    show(timeline({ status, reason: status === 'unverified' ? 'verification_incomplete' : null }))
    expect(screen.getAllByRole('note').filter((n) => re.test(n.textContent ?? ''))).toHaveLength(1)
  })

  it('6. mode IA : « SANS IA » pour scripted, rejeu pour cassette, indéterminé sinon', () => {
    const { unmount } = show(timeline({ ai_mode: 'scripted' }))
    expect(screen.getByText(/NO AI/)).toBeInTheDocument(); unmount()
    const b = show(timeline({ ai_mode: 'cassette' }))
    expect(screen.getByText(/REPLAY/)).toBeInTheDocument(); b.unmount()
    const c = show(timeline({ ai_mode: null }))
    expect(screen.getByText(/AI MODE UNDETERMINED/)).toBeInTheDocument(); c.unmount()
    show(timeline({ ai_mode: 'ai' }))
    expect(screen.queryByText(/NO AI|REPLAY|AI MODE UNDETERMINED/)).toBeNull()
  })

  it('7. une chronologie échantillonnée est expliquée : comptes, plages, omissions, entrées prioritaires', () => {
    show(timeline({ truncated: true, truncation: { truncated: true, kept: 3, omitted: 700, policy: 'balanced-2', anchors_omitted: 185, omitted_by_kind: { BOARD: 450, DECISION: 250 },
      omitted_ranges: [{ from_seq: 5, to_seq: 5, count: 1 }, { from_seq: 7, to_seq: 12, count: 6 }], omitted_ranges_total: 30, omitted_by_seat: { MET: 5, '': 2 }, omitted_by_inject: { 'inj-1': 7 } }, counts: { candidates: 703 } }))
    expect(screen.getByText(/Sampled timeline: 3 of 703 entries are shown \(700 omitted\)/)).toBeInTheDocument()
    expect(screen.getByText(/does not prove that nothing happened/)).toBeInTheDocument()
    expect(screen.getByText(/185 priority entries did not fit/)).toBeInTheDocument()
    expect(screen.getByText(/#5–#5 \(1\) · #7–#12 \(6\) · \+28 more ranges/)).toBeInTheDocument()
    expect(screen.getByText(/MET 5 · no seat 2/)).toBeInTheDocument()
    expect(screen.getByText(/Board message 450 · Decision 250/)).toBeInTheDocument()
  })

  it('8. l\'ancien libellé de troncature est conservé pour une chronologie sans politique', () => {
    show(timeline({ truncated: true, truncation: { truncated: true, kept: 3, omitted: 4 }, counts: { candidates: 7 } }))
    expect(screen.getByText(/Truncated timeline: the first 3 of 7 entries/)).toBeInTheDocument()
    expect(screen.queryByText(/Sampled timeline/)).toBeNull()
  })

  it('9. les références hors sélection sont signalées, les liens viennent du backend', () => {
    show(timeline({ links: [{ kind: 'reply', from_seq: 4, to_seq: 3 }], entries: [
      entry(3, 'BOARD', { fields: { to: 'DPC', msg_type: 'REQUEST', linked_replies: [4, 8] }, omitted_refs: { in_reply_to: false, linked_replies: 1, corrected_by: 0, corrects: false } }),
      entry(4, 'BOARD', { fields: { to: 'MET', msg_type: 'INFO', reply_status: 'accepted' }, omitted_refs: { in_reply_to: true, linked_replies: 0, corrected_by: 2, corrects: false } }),
      entry(5, 'CORRECTION', { fields: { corrects_seq: 99, target_projected: true, target_shown: false, has_replacement: false }, omitted_refs: { in_reply_to: false, linked_replies: 0, corrected_by: 0, corrects: true } })] }))
    expect(screen.getByText('reply to #3')).toBeInTheDocument()
    expect(screen.getByText('replies: #4, #8')).toBeInTheDocument()
    expect(screen.getByText(/1 reply\(ies\) not in this selection/)).toBeInTheDocument()
    expect(screen.getByText(/the request it answers is not in this selection/)).toBeInTheDocument()
    expect(screen.getByText(/2 correction\(s\) not in this selection/)).toBeInTheDocument()
    expect(screen.getByText('target #99 is not in this selection')).toBeInTheDocument()
  })

  it('10. le texte libre est du TEXTE : jamais de HTML, marqué « non vérifié »', () => {
    const hostile = '<img src=x onerror=alert(1)><script>alert(2)</script><b>gras</b> ‮ [lien](javascript:alert(3))'
    const { container } = show(timeline({ entries: [decision(2, { untrusted_text: { action: { text: hostile, truncated: false, original_length: hostile.length } } })] }))
    expect(container.querySelector('script, img, b')).toBeNull()
    expect(screen.getByText(/<img src=x onerror=alert\(1\)>/)).toBeInTheDocument()
    expect(screen.getByText(/Unverified text:/)).toBeInTheDocument()
    expect(container.querySelector('a')).toBeNull()
  })

  it('11. un texte coupé est signalé avec sa longueur d\'origine', () => {
    show(timeline({ entries: [decision(2, { untrusted_text: { action: { text: 'début', truncated: true, original_length: 900 } } })] }))
    expect(screen.getByText(/début \[…cut, 900 characters in the original\]/)).toBeInTheDocument()
  })

  it.each([
    ['prop public', { conf: 'public' }, {}],
    ['cover public', { cover: { confidentiality: 'public' } }, {}],
    ['free_text_withheld', {}, { free_text_withheld: true }],
  ])('12. rapport public (%s) : AUCUN texte libre affiché', (_n, extra, over) => {
    const { container } = show(timeline({ entries: [decision(2, { untrusted_text: { action: { text: 'SECRET-PERSONNE', truncated: false, original_length: 15 }, article: { text: 'SECRET-ARTICLE', truncated: false, original_length: 14 } } })], ...over }), extra)
    expect(container.textContent).not.toMatch(/SECRET/)
    expect(screen.getAllByText(/are withheld|ne sont pas reproduits/).length).toBeGreaterThan(0)
    expect(screen.queryByText(/Unverified text:/)).toBeNull()
  })

  it('13. une chronologie non publique n\'affiche jamais la justification ni un corps de message', () => {
    const { container } = show(timeline({ entries: [decision(2, { fields: { ...decision(2).fields, rationale: 'RATIONALE-SECRETE', body: 'CORPS-SECRET' } })] }))
    expect(container.textContent).not.toMatch(/SECRETE|SECRET/)
  })

  it('14. libellés français, valeurs inchangées', async () => {
    await i18n.changeLanguage('fr')
    show(timeline({ ai_mode: 'scripted', truncated: true, truncation: { truncated: true, kept: 3, omitted: 7, policy: 'balanced-2' }, counts: { candidates: 10 } }))
    expect(screen.getByRole('heading', { name: 'Chronologie des décisions' })).toBeInTheDocument()
    expect(screen.getByText(/SANS IA/)).toBeInTheDocument()
    expect(screen.getByText(/Chronologie échantillonnée : 3 entrées sur 10/)).toBeInTheDocument()
    expect(screen.getByText('Disponible')).toBeInTheDocument()
    expect(screen.getByText('Décision')).toBeInTheDocument()
    expect(screen.getByText('c1 · Art. 12 · réussi (ok)')).toBeInTheDocument()
  })

  it('15. valeurs inconnues et DTO déformé : affichés tels quels ou ignorés, jamais de plantage', () => {
    const { container } = show(timeline({ status: 'weird', entries: [entry(1, 'ZZZ', { fields: 'x', untrusted_text: 4, corrected_by: 'a', omitted_refs: null }), null, 7, { seq: 'a', kind: { x: 1 } }, decision(3, { fields: { status: 'brand.new:value', citation_checks: 5, legal_basis: [null, 3] } })], links: 'x', truncation: 4, counts: [], verification: 'bad' }))
    expect(screen.getByText('Unknown status')).toBeInTheDocument()
    expect(container.textContent).toContain('brand.new:value')
    expect(screen.getByRole('table')).toBeInTheDocument()
  })

  it('16. une chronologie illisible (non objet) est signalée, pas masquée', () => {
    show('oops')
    expect(screen.getByText(/could not be read/)).toBeInTheDocument()
  })

  it('17. pagination d\'affichage : 100 lignes puis « afficher plus », ordre conservé', async () => {
    const user = userEvent.setup()
    const entries = Array.from({ length: 250 }, (_v, i) => entry(250 - i, 'STATE', { fields: { from: 'running', to: 'paused', reason: 'r' } }))
    show(timeline({ entries, counts: { candidates: 250 } }))
    expect(screen.getAllByRole('row')).toHaveLength(101)
    expect(screen.getByText('Showing 100 of 250 entries')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Show 100 more entries' }))
    expect(screen.getAllByRole('row')).toHaveLength(201)
    expect(screen.getAllByRole('row')[1].textContent).toContain('#250')
    await user.click(screen.getByRole('button', { name: 'Show 50 more entries' }))
    expect(screen.queryByRole('button', { name: /more entries/ })).toBeNull()
  })

  it('18. échec de vérification et conflit de contrôleur sont visibles', () => {
    show(timeline({ verification: { ok: false, first_bad_seq: 12, reason: 'hash' }, entries: [decision(2, { controller_conflict: true, controller_at_act: 'human', controller_basis: 'act_actor' })] }))
    expect(screen.getByText(/first altered entry: #12/)).toBeInTheDocument()
    expect(screen.getByText('Controller conflict')).toBeInTheDocument()
    expect(screen.getByText(/human \(basis: from the recorded actor class\)/)).toBeInTheDocument()
  })

  it('12b. rapport public : le texte d\'article du fondement juridique n\'est jamais affiché (identifiant de l\'extrait seulement)', () => {
    const d = decision(2, { fields: { ...decision(2).fields, legal_basis: [{ chunk_id: 'chunk-77', article: 'SECRET-ARTICLE-NOM', check: 'pass', reason: 'ok' }], legal_basis_total: 1 } })
    const { container } = show(timeline({ entries: [d] }), { conf: 'public' })
    expect(container.textContent).not.toMatch(/SECRET-ARTICLE-NOM/)
    expect(screen.getByText('chunk-77 · pass (ok)')).toBeInTheDocument()
    expect(screen.getByText(/^Legal basis:/)).toBeInTheDocument()
    expect(screen.queryByText(/article text unverified/)).toBeNull()
    expect(screen.getByText(/raw content and the JSON export are not filtered/i)).toBeInTheDocument()   // brouillon passé public : JSON non filtré, signalé
  })

  it('12c. hors rapport public, le texte d\'article est présenté comme non vérifié', () => {
    const d = decision(2, { fields: { ...decision(2).fields, legal_basis: [{ chunk_id: 'chunk-77', article: 'Art. 5 loi X', check: 'fail', reason: 'article_mismatch' }], legal_basis_total: 1 } })
    show(timeline({ entries: [d] }))
    expect(screen.getByText('chunk-77 · Art. 5 loi X · fail (article mismatch)')).toBeInTheDocument()
    expect(screen.getByText(/^Legal basis \(article text unverified\)/)).toBeInTheDocument()
  })

  it('12d. ce que la chronologie ne dit pas : avis de comptes, liens omis, faits non enregistrés, avertissement de citations', () => {
    show(timeline({ counts: { candidates: 3, invalid_events: 2, beyond_bound: 1, corrections_target_not_projected: 4, unlinked_citation_checks: 5, links_omitted: 6 }, unrecorded_notes: ['human_step_skip', 'rejected_command'] }))
    for (const re of [/2 malformed ledger event\(s\) were ignored/, /1 event\(s\) after the read bound were ignored/, /4 correction\(s\) target an event not shown/, /5 citation check\(s\) could not be attached/, /6 link\(s\) with an omitted end are not shown/,
      /a human step skipped at its deadline/, /a rejected facilitator command/, /They are not a legal validation/, /untrusted content, not a qualification validated by ALERTE/]) expect(screen.getByText(re)).toBeInTheDocument()
    expect(screen.getByText(/Facts the ledger does not record/)).toBeInTheDocument()
  })

  it('12e. une chronologie partielle montre la borne effective, pas la tête du ledger', () => {
    show(timeline({ status: 'unverified_partial', reason: 'beyond_verified_head', as_of_seq: 900, effective_to_seq: 420, head_hash: 'f'.repeat(64) }))
    expect(screen.getByText(/ledger bound #420/)).toBeInTheDocument()
    expect(screen.getByText(/ledger seq ≤ #420 \(head hash f{16}\)/)).toBeInTheDocument()
    expect(screen.getByText(/events beyond the verified head were ignored/)).toBeInTheDocument()
  })

  it('12f. un motif connu est traduit en français, un motif inconnu reste lisible', async () => {
    await i18n.changeLanguage('fr')
    const { unmount } = show(timeline({ status: 'unavailable', reason: 'source_read_failed', entries: [] }))
    expect(screen.getByText(/lecture du ledger impossible/)).toBeInTheDocument(); unmount()
    show(timeline({ status: 'unavailable', reason: 'brand_new_reason', entries: [] }))
    expect(screen.getByText(/brand_new_reason/)).toBeInTheDocument()
  })

  it('12g. une politique inconnue n\'est jamais présentée comme un préfixe ni comme complète', () => {
    show(timeline({ truncated: true, truncation: { truncated: true, kept: 3, omitted: 7, policy: 'future-9' }, counts: { candidates: 10 } }))
    expect(screen.getByText(/Incomplete timeline: 3 of 10 entries are shown/)).toBeInTheDocument()
    expect(screen.queryByText(/the first 3 of 10/)).toBeNull()
  })

  it('12h. le titre de la chronologie est un h3 (sous le titre de la version) ; la vue FR traduit statuts et énumérations', async () => {
    await i18n.changeLanguage('fr')
    show(timeline({ status: 'unverified', entries: [], ai_mode: 'ai' }))
    expect(screen.getByRole('heading', { level: 3, name: 'Chronologie des décisions' })).toBeInTheDocument()
    expect(screen.getByText(/NON VÉRIFIABLE : la vérification du ledger a échoué ou manque ; aucune entrée affichée/)).toBeInTheDocument()
  })

  it('12i. cible de correction hors chronologie ≠ omise par l\'échantillonnage ; totaux de liens dépassant l\'affichage ; notes inconnues ignorées', () => {
    show(timeline({ unrecorded_notes: ['rejected_command', '<script>x</script>'], entries: [
      entry(5, 'CORRECTION', { fields: { corrects_seq: 99, target_projected: false, target_shown: false, has_replacement: false } }),
      entry(6, 'BOARD', { fields: { to: 'DPC', msg_type: 'REQUEST', linked_replies: [7], linked_replies_total: 60 }, corrected_by: [8], corrected_by_total: 3 })] }))
    expect(screen.getByText('corrects #99')).toBeInTheDocument()
    expect(screen.queryByText(/target #99 is not in this selection/)).toBeNull()
    expect(screen.getByText('replies: #7 (+59)')).toBeInTheDocument()
    expect(screen.getByText('corrected by #8 (+2)')).toBeInTheDocument()
    expect(screen.getByText(/a rejected facilitator command/)).toBeInTheDocument()
    expect(screen.queryByText(/<script>/)).toBeNull()
  })

  it('19. le composant n\'utilise jamais dangerouslySetInnerHTML ni un tri côté client', () => {
    expect(source).not.toMatch(/dangerouslySetInnerHTML|innerHTML|\.sort\(|\.toSorted\(|\.reverse\(/)
  })
})

describe('Report Center — chronologie intégrée', () => {
  const version = (content: Record<string, unknown>) => ({ id: ID('V1'), report_id: ID('R1'), version_no: 1, status: 'published', content_sha256: 'a'.repeat(64), ledger_head_seq: 9, ledger_head_hash: 'b'.repeat(64), parent_version_id: null, generator_version: 'reports-1.2', created_at: '2026-01-01T00:00:00Z', published_at: null, content, artifacts: [{ format: 'md', sha256: 'c'.repeat(64), bytes: 10, renderer: null }] })
  const routes = (content: Record<string, unknown>, conf = 'internal') => ({
    'GET /workspaces/current': { id: ID('W'), name: 'Demo', slug: 'demo', created_at: '2026-01-01T00:00:00Z', archived_at: null }, 'GET /tokens': [],
    [`GET /reports/${ID('R1')}`]: { id: ID('R1'), title: 'Rapport 1', kind: 'generated', confidentiality: conf, document: null, created_at: '2026-01-01T00:00:00Z', version_list: [{ ...version({}), content: undefined, artifacts: undefined }] },
    [`GET /report-versions/${ID('V1')}`]: version(content),
  })
  const open = () => renderPage(<ReportsPage />, { route: `/reports/${ID('R1')}`, path: '/reports/:reportId' })

  it('20. la chronologie apparaît dans le détail, le JSON brut reste disponible mais replié, les exports sont conservés', async () => {
    const user = userEvent.setup()
    mockFetch(routes({ schema: 'alerte.report/2', cover: {}, decision_timeline: timeline() }))
    open()
    expect(await screen.findByRole('heading', { name: 'Decision timeline' })).toBeInTheDocument()
    expect(screen.getByRole('table', { name: /decision timeline entries/i })).toBeInTheDocument()
    for (const f of ['PDF', 'MD', 'JSON', 'CSV', 'XLSX']) expect(screen.getByRole('button', { name: `Download ${f}` })).toBeInTheDocument()
    expect(screen.queryByText(/"timeline_version"/)).toBeNull()                 // JSON brut non construit tant qu'il est replié
    await user.click(screen.getByText('Structured content (JSON)'))
    expect(await screen.findByText(/"timeline_version": "timeline-1.1"/)).toBeInTheDocument()
  })

  it('21. une version /1 : pas de section chronologie, JSON brut intact', async () => {
    mockFetch(routes({ schema: 'alerte.report/1', title: 'ancien' }))
    open()
    expect(await screen.findByText('Structured content (JSON)')).toBeInTheDocument()
    expect(screen.queryByRole('heading', { name: 'Decision timeline' })).toBeNull()
  })

  it('22. rapport public côté page : texte libre jamais affiché dans la vue lisible', async () => {
    mockFetch(routes({ schema: 'alerte.report/2', cover: { confidentiality: 'public' }, decision_timeline: timeline({ entries: [decision(2, { untrusted_text: { action: { text: 'SECRET-PUBLIC', truncated: false, original_length: 13 } } })] }) }, 'public'))
    const { container } = open()
    expect(await screen.findByRole('heading', { name: 'Decision timeline' })).toBeInTheDocument()
    expect(container.textContent).not.toMatch(/SECRET-PUBLIC/)
  })

  it('23. aucune violation axe (statut, bandeaux, tableau, pagination)', async () => {
    mockFetch(routes({ schema: 'alerte.report/2', cover: {}, decision_timeline: timeline({ ai_mode: 'scripted', truncated: true, truncation: { truncated: true, kept: 3, omitted: 5, policy: 'balanced-2', omitted_ranges: [{ from_seq: 4, to_seq: 8, count: 5 }], omitted_ranges_total: 1 }, counts: { candidates: 8 } }) }))
    const { container } = open()
    await screen.findByRole('heading', { name: 'Decision timeline' })
    expect(await axeViolations(container)).toEqual([])
  })
})
