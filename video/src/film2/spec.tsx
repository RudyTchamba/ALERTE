import { Building2, CreditCard, FileWarning, Landmark, Megaphone, ServerCrash } from 'lucide-react'
import type { FilmSpec } from '../shared/Film'
import { Opening2 } from './Opening'
import cues from './cues.json'
import captures from './captures.json'
import timing from './timing.json'
import credits from './credits.json'
import { PHOTO2 } from './photos'

const CYAN = '#22d3ee'
const url = '/'
export const film2: FilmSpec = {
  film: 'film2', color: CYAN, mood: 'cyber', opening: <Opening2 />, cues, captures, timing,
  events: [
    { at: 1.5, time: 'D1 07:40', source: 'CBUAE SECURITY OPERATIONS CENTRE', icon: ServerCrash, photo: PHOTO2.servers, title: 'Settlement systems go dark', body: 'Ransomware spreads across the systems of the national interbank settlement platform. Settlement has stopped.' },
    { at: 12.5, time: 'D1 09:30', source: 'BANK OPERATIONS', icon: CreditCard, photo: PHOTO2.abuDhabi, title: 'Cards and ATMs fail', body: 'Card payments and ATM withdrawals fail across several banks; branches see long queues.' },
    { at: 19, time: 'D1 12:00', source: 'THREAT INTELLIGENCE', icon: FileWarning, photo: PHOTO2.dubaiNight, title: 'Customer data on a leak site', body: 'Attackers publish a sample of customer records and threaten to release more.' },
    { at: 24, time: 'D1 15:00', source: 'SOCIAL MEDIA MONITORING', icon: Megaphone, photo: PHOTO2.phone, title: 'Viral rumours of a bank collapse', body: 'A fake audio recording claims deposits are frozen. Crowds gather at branches.' },
    { at: 31.5, time: 'D1 18:00', source: 'BANK TREASURY', icon: Landmark, photo: PHOTO2.dubaiBlue, title: 'Liquidity squeeze', body: 'Withdrawals and failed settlements drain a bank’s liquidity; it requests emergency support.' },
    { at: 35.3, time: 'D2 08:00', source: 'CABINET SECRETARIAT', icon: Building2, photo: PHOTO2.abuDhabi, title: 'National coordination', body: 'Ministries ask who leads the response and what the public should be told.' },
  ],
  eventsNote: 'Scenario events as written in ALERTE (exercise EX-027). Fictional.',
  insts: [
    { code: 'CBUAE', name: 'Central Bank of the UAE' }, { code: 'CSC', name: 'UAE Cybersecurity Council' }, { code: 'TDRA', name: 'Telecom & Digital Government Regulatory Authority' },
    { code: 'UAEDO', name: 'UAE Data Office' }, { code: 'NCEMA', name: 'National Emergency Crisis & Disasters Mgmt Authority' },
    { code: 'DFSA', name: 'Dubai Financial Services Authority (DIFC)' }, { code: 'FSRA', name: 'Financial Services Regulatory Authority (ADGM)' },
    { code: 'BANK', name: 'Commercial bank (generic, fictional)' }, { code: 'MOF', name: 'Ministry of Finance' },
  ],
  instAppear: 3.4, instStep: 1.3, closingAt: 29.5,
  questions: [
    { at: 22.2, text: 'Who orders what?', pair: ['CBUAE', 'CSC'] },
    { at: 23.6, text: 'Who must be told about the data leak?', pair: ['UAEDO', 'BANK'] },
    { at: 26.0, text: 'Who speaks to the public?', pair: ['NCEMA', 'TDRA'] },
  ],
  beats: [{ at: 1.5, kind: 'disclaimer' }, { at: 9, kind: 'agents' }, { at: 15, kind: 'citation' }, { at: 23, kind: 'gaps' }, { at: 30, kind: 'ledger' }, { at: 33.6, kind: 'human' }],
  citation: {
    exercise: 'EX-027', inst: 'CBUAE', inject: 'D1 07:40 · Settlement systems go dark',
    action: 'Initiate emergency response protocols and coordinate with relevant authorities',
    doc: 'Decretal Federal Law No. (14) of 2018 regarding the Central Bank & Organization of Financial Institutions and Activities (consolidated, CBUAE, 2021)', article: 'Article (4)',
    quote: 'Contribute to the promotion and protection of the stability of the financial system in the State.',
  },
  slots: [
    { key: 'studio', at: 0.6, dur: 16.4, step: 'Studio', title: 'Studio · institutions and texts', desc: 'Nine institutions; laws and regulations indexed for search.', url: url + 'studio/knowledge' },
    { key: 'scenario', at: 17, dur: 16.8, step: 'Scenario', title: 'Scenario builder', desc: 'Six events over two days: who receives what, and what is expected.', url: url + 'studio/scenarios' },
    { key: 'launch', at: 34, dur: 16.6, step: 'Launch', title: 'Exercise cockpit', desc: 'Each seat bound to an AI agent; readiness checked before launch.', url: url + 'studio/exercises' },
    { key: 'room', at: 51, dur: 17.2, step: 'Room', title: 'Simulation room', desc: 'Messages, searches and decisions between institutions, as they happen.', url: url + 'room' },
    { key: 'decision', at: 68.6, dur: 17.4, step: 'Decision', title: 'Decision', desc: '', url: '', decision: true },
    { key: 'replay', at: 86.2, dur: 13.8, step: 'Debrief', title: 'Coordination board, gaps and replay', desc: 'The tools that support the debrief with the real teams.', url: url + 'gaps' },
  ],
  results: {
    exercise: 'EX-027', decisions: 25, verified: 25, gaps: 35, atDecisions: 1.5, atVerified: 4.5, atGaps: 10.5, atLimits: 16, atStamp: 30,
    gapTitles: ['Inclusion gap: Activate business continuity and disaster recovery arrangements', 'Inclusion gap: Coordinate supervisory action with the financial free zone regulators (DIFC, ADGM)', 'Inclusion gap: Coordinate the national crisis response across authorities'],
    limits: [{ at: 16.3, text: 'Mandates were proposed from the texts; people must validate them.' }, { at: 20.6, text: 'Several legal texts were not yet in the corpus.' },
      { at: 23.4, text: 'AI agents can be wrong.' }, { at: 30.2, text: 'Starting points for experts, not conclusions.' }],
  },
  tagline: 'Rehearse the response before the attack.',
  problemPhoto: PHOTO2.dubaiNight, credits,
  mock: {
    country: 'United Arab Emirates', scenario: 'BLACKOUT · UAE financial cyber crisis (EX-027 scenario)',
    docs: ['Decretal Federal Law No. (14) of 2018 regarding the Central Bank & Organization of Financial Institutions', 'Dubai Law No. (5) of 2021 concerning the Dubai International Financial Centre',
      'Federal Decree-Law No. (45) of 2021 concerning the Protection of Personal Data', 'Federal Decree-Law No. (3) of 2003 Regulating Telecommunications'],
    recipients: [['CBUAE', 'CSC'], ['CBUAE', 'DFSA', 'FSRA', 'BANK'], ['CBUAE', 'CSC', 'UAEDO', 'DFSA', 'BANK'], ['CBUAE', 'CSC', 'TDRA', 'NCEMA'], ['CBUAE', 'DFSA', 'FSRA', 'BANK', 'MOF'], ['CBUAE', 'CSC', 'TDRA', 'NCEMA', 'MOF']],
    feed: [
      { time: 'D1 07:40', inst: 'CBUAE', ok: true, action: 'Initiate emergency response protocols and coordinate with relevant authorities' },
      { time: 'D1 07:40', inst: 'CSC', ok: true, action: 'Inform NCEMA and coordinate with CBUAE' },
      { time: 'D1 09:30', inst: 'DFSA', ok: true, action: 'Coordinate with CBUAE and FSRA (ADGM) to assess the situation and take necessary actions' },
      { time: 'D1 09:30', inst: 'FSRA', ok: true, action: 'Inform CBUAE about the failure and request assistance' },
      { time: 'D1 09:30', inst: 'BANK', ok: true, action: 'Notify CBUAE about the core banking connection issue and request assistance' },
      { time: 'D1 12:00', inst: 'CBUAE', ok: true, action: 'Notify the relevant authorities and coordinate with them to address the data breach' },
      { time: 'D1 12:00', inst: 'CSC', ok: true, action: 'Inform NCEMA and CBUAE about the data breach' },
    ],
  },
}
