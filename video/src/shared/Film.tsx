import type { ReactNode } from 'react'
import { AbsoluteFill, Freeze, Sequence, useCurrentFrame } from 'remotion'
import { FictionBanner, Stage, Subtitles, type Cue } from './components'
import { Fonts } from './Fonts'
import { AlerteIntro, Chapter, CrisisTimeline, DemoReel, InstitutionWeb, Outro, ResultsScene, Scene, type Citation, type CrisisEvent, type Inst, type Question, type Results, type Slot } from './scenes'
import { FPS } from './theme'
import { MOCKS, type MockData } from './mocks'

/** Les 7 parties (secondes) : ouverture 35, crise 40, coordination 40, ALERTE 45, démonstration 100, résultats 50, conclusion 30. */
export const PARTS = [[0, 35], [35, 40], [75, 40], [115, 45], [160, 100], [260, 50], [310, 30]] as const
export const TOTAL = 340

export interface FilmSpec {
  film: 'film1' | 'film2'; color: string; mood: 'flood' | 'cyber'; opening: ReactNode; cues: Cue[]; captures: string[]
  events: CrisisEvent[]; eventsNote: string
  insts: Inst[]; instAppear: number; instStep: number; questions: Question[]; closingAt: number
  beats: Parameters<typeof AlerteIntro>[0]['beats']; citation: Citation; slots: Slot[]; results: Results; tagline: string; mock: MockData; problemPhoto?: { src: string; credit: string }; credits: string[]
  timing: { total: number; warp: number[] }
}

export const Film = ({ s }: { s: FilmSpec }) => {
  // Fondu enchaîné : chaque partie déborde de 0,8 s sur la suivante au lieu de passer par le noir.
  const X = 0.8
  const seq = (i: number, node: ReactNode) => {
    const len = PARTS[i][1] + (i < PARTS.length - 1 ? X : 0)
    return <Sequence from={PARTS[i][0] * FPS} durationInFrames={Math.round(len * FPS)}><Scene dur={len} out={i < PARTS.length - 1 ? 0.3 : 1.2}>{node}</Scene></Sequence>
  }
  // Le montage resserré : pour chaque image du film, l'instant correspondant de la composition d'origine.
  const f = useCurrentFrame()
  const w = s.timing.warp
  const src = w[Math.min(f, w.length - 1)]
  return (
    <Stage>
      <Fonts />
      <Freeze frame={src}>
      <AbsoluteFill>
      {seq(0, s.opening)}
      {seq(1, <><Chapter n="02" label="THE CRISIS" color={s.color} /><CrisisTimeline events={s.events} color={s.color} mood={s.mood} note={s.eventsNote} /></>)}
      {seq(2, <><Chapter n="03" label="WHO ACTS?" color={s.color} /><InstitutionWeb insts={s.insts} appearAt={s.instAppear} step={s.instStep} questions={s.questions} closingAt={s.closingAt} color={s.color} chips={['Overlaps', 'Duties nobody holds', 'Unanswered requests']} photo={s.problemPhoto} /></>)}
      {seq(3, <><Chapter n="04" label="ALERTE" color={s.color} /><AlerteIntro beats={s.beats} insts={s.insts} citation={s.citation} /></>)}
      {seq(4, <><Chapter n="05" label="LIVE DEMONSTRATION" color={s.color} /><DemoReel slots={s.slots} captures={s.captures} film={s.film} citation={s.citation} renderMock={(key, lt) => MOCKS[key]?.({ lt, insts: s.insts, events: s.events, results: s.results, data: s.mock, color: s.color })} /></>)}
      {seq(5, <><Chapter n="06" label="RESULTS, LIMITS, POTENTIAL GAPS" color={s.color} /><ResultsScene r={s.results} /></>)}
      {seq(6, <Outro tagline={s.tagline} color={s.color} dur={PARTS[6][1]} credits={s.credits} />)}
      </AbsoluteFill>
      </Freeze>
      <AbsoluteFill>
        <FictionBanner label="FICTIONAL SCENARIO · REAL INSTITUTIONS AND TEXTS · INVENTED EVENTS" />
        <Subtitles cues={s.cues} />
      </AbsoluteFill>
    </Stage>
  )
}
