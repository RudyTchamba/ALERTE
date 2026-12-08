import { House, MessageSquareWarning, Stethoscope, Waves } from 'lucide-react'
import type { FilmSpec } from '../shared/Film'
import { C } from '../shared/theme'
import { Opening1 } from './Opening'
import cues from './cues.json'
import captures from './captures.json'
import timing from './timing.json'
import credits from './credits.json'
import { PHOTO1 } from './photos'
import { PHOTO2 } from '../film2/photos'

const url = '/'
export const film1: FilmSpec = {
  film: 'film1', color: C.water, mood: 'flood', opening: <Opening1 />, cues, captures, timing,
  events: [
    { at: 1.5, time: 'D1 06:00', source: 'SENSORS', icon: Waves, photo: PHOTO1.chari, title: 'The Logone in flood', body: 'Torrential rain pushes the Logone up; the dykes around Kousseri are threatened.' },
    { at: 11, time: 'D1 10:00', source: 'FIELD', icon: House, photo: PHOTO1.floodStreet, title: 'Villages under water', body: 'Several villages are flooded; thousands of residents must be warned and evacuated.' },
    { at: 21, time: 'D1 14:00', source: 'SOCIAL MEDIA', icon: MessageSquareWarning, photo: PHOTO2.phone, title: 'A viral false alert', body: 'A viral message falsely announces that a dyke has failed and calls on people to flee at night.' },
    { at: 31, time: 'D3 08:00', source: 'HEALTH DISTRICT', icon: Stethoscope, photo: PHOTO1.cholera, title: 'Suspected cholera', body: 'Acute diarrhoea is reported in the displacement sites; cholera is suspected.' },
  ],
  eventsNote: 'Scenario events as written in ALERTE (exercise EX-020), translated from French. Fictional.',
  insts: [
    { code: 'PROCIV', name: 'Civil Protection Directorate (MINAT)' }, { code: 'GOUVEN', name: 'Governor, Far North Region' },
    { code: 'MINSANTE', name: 'Ministry of Public Health' }, { code: 'ART', name: 'Telecommunications Regulatory Agency' },
    { code: 'OPS', name: 'Mobile network operators' }, { code: 'MAIRIE', name: 'City of Maroua (Mayor)' }, { code: 'ANTIC', name: 'National ICT Agency' },
  ],
  instAppear: 3.3, instStep: 1.35, closingAt: 26.5,
  questions: [
    { at: 17.3, text: 'Who must warn the population?', pair: ['PROCIV', 'MAIRIE'] },
    { at: 19.3, text: 'Who answers a false alert?', pair: ['ART', 'ANTIC'] },
    { at: 21.2, text: 'Who coordinates health in the camps?', pair: ['MINSANTE', 'GOUVEN'] },
  ],
  beats: [{ at: 1.5, kind: 'logo' }, { at: 6.5, kind: 'agents' }, { at: 13.5, kind: 'citation' }, { at: 22, kind: 'gaps' }, { at: 29.5, kind: 'ledger' }, { at: 35.5, kind: 'human' }],
  citation: {
    exercise: 'EX-020', inst: 'PROCIV', inject: 'D1 06:00 · The Logone in flood',
    action: 'coordonner les moyens de protection civile pour soutenir les digues de Kousseri', actionEn: 'coordinate civil protection resources to support the Kousseri dykes',
    doc: 'IFRC, Republic of Cameroon: Mapping of International Disaster Response Laws, Rules and Principles (2021)', article: '',
    quote: 'the DPC is responsible for: • the general organization of civil protection throughout the territory, in conjunction with the administrations concerned',
  },
  slots: [
    { key: 'studio', at: 0.6, dur: 16.4, step: 'Studio', title: 'Studio · institutions and texts', desc: 'Seven Cameroonian institutions; their reference texts indexed for search.', url: url + 'studio/knowledge' },
    { key: 'scenario', at: 17, dur: 16.8, step: 'Scenario', title: 'Scenario builder', desc: 'Four events over three days: who receives what, and what is expected.', url: url + 'studio/scenarios' },
    { key: 'launch', at: 34, dur: 16.6, step: 'Launch', title: 'Exercise cockpit', desc: 'Each seat bound to an AI agent; readiness checked before launch.', url: url + 'studio/exercises' },
    { key: 'room', at: 51, dur: 17.2, step: 'Room', title: 'Simulation room', desc: 'Messages, searches and decisions between institutions, as they happen.', url: url + 'room' },
    { key: 'decision', at: 68.6, dur: 17.4, step: 'Decision', title: 'Decision', desc: '', url: '', decision: true },
    { key: 'replay', at: 86.2, dur: 13.8, step: 'Replay', title: 'Guided replay and debrief', desc: 'The exercise retold step by step, then the end-of-exercise debrief.', url: url + 'room' },
  ],
  results: {
    exercise: 'EX-020', decisions: 13, verified: 12, gaps: 18, atDecisions: 1.5, atVerified: 4.8, atGaps: 15, atLimits: 21.3, atStamp: 36,
    gapNote: 'TITLES TRANSLATED FROM FRENCH',
    gapTitles: ['Inclusion: countering false alerts online', 'Inclusion: overseeing telecom operators', 'Agent hypothesis: Logone flood · City of Maroua'],
    limits: [{ at: 21.6, text: 'Hypotheses, not verdicts.' }, { at: 23.7, text: 'The corpus may be incomplete.' }, { at: 25.5, text: 'AI agents can be wrong.' },
      { at: 27.0, text: 'A quote that exists is not proof that it is the right legal basis.' }],
  },
  tagline: 'Find the gaps in the exercise, not in the disaster.',
  problemPhoto: PHOTO1.floodWater, credits,
  mock: {
    country: 'Cameroon', scenario: "Far North flood (EX-020 scenario)",
    docs: ['IFRC, Republic of Cameroon: Mapping of International Disaster Response Laws (2021)', 'Plan National de Contingence (PNC), Cameroun, avril 2011',
      'IFRC, Disaster Risk Management Law Template, Cameroon (2022)', 'Law No. 2010/013 Regulating Electronic Communications in Cameroon',
      'Cholera Preparedness and Response Plan, Ministry of Public Health'],
    recipients: [['PROCIV', 'GOUVEN', 'MAIRIE'], ['PROCIV', 'GOUVEN', 'ART', 'OPS'], ['ANTIC', 'ART', 'OPS'], ['PROCIV', 'MINSANTE', 'MAIRIE']],
    feed: [
      { time: 'D1 06:00', inst: 'PROCIV', ok: true, translated: true, action: 'Coordinate civil protection resources to support the Kousseri dykes' },
      { time: 'D1 06:00', inst: 'GOUVEN', ok: true, translated: true, action: 'Assess the situation and trigger the ORSEC plan if necessary' },
      { time: 'D1 06:00', inst: 'MAIRIE', ok: true, translated: true, action: 'Warn Kousseri residents to leave their homes if the dykes are threatened' },
      { time: 'D1 10:00', inst: 'PROCIV', ok: true, translated: true, action: 'Coordinate civil protection resources to support the evacuation' },
      { time: 'D1 10:00', inst: 'GOUVEN', ok: false, translated: true, action: 'Activate the ORSEC plan and broadcast the alert' },
      { time: 'D1 10:00', inst: 'OPS', ok: true, translated: true, action: 'Broadcast the alert to the population over our mobile networks' },
      { time: 'D1 14:00', inst: 'ART', ok: true, translated: true, action: 'Monitor how information about the false alert is spread' },
    ],
  },
}
