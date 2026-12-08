import { Composition } from 'remotion'
import { Film, TOTAL } from './shared/Film'

// La composition garde la longueur d'origine (l'instant rejoué ne peut pas dépasser sa durée) ;
// build.py ne rend que les images du montage resserré (timing.json → total).
import { FPS, H, W } from './shared/theme'
import { film1 } from './film1/spec'
import { film2 } from './film2/spec'

// Les specs contiennent des composants React (icônes, ouverture) : on ne les passe pas en props sérialisées.
const Film1 = () => <Film s={film1} />
const Film2 = () => <Film s={film2} />

export const Root = () => (
  <>
    <Composition id="Film1" component={Film1} durationInFrames={TOTAL * FPS} fps={FPS} width={W} height={H} />
    <Composition id="Film2" component={Film2} durationInFrames={TOTAL * FPS} fps={FPS} width={W} height={H} />
  </>
)
