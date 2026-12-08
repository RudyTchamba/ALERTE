import { useEffect, useState } from 'react'
import { continueRender, delayRender, staticFile } from 'remotion'

/** Polices embarquées localement (aucun accès réseau pendant le rendu). */
export const Fonts = () => {
  const [handle] = useState(() => delayRender('fonts'))
  useEffect(() => {
    const faces = [new FontFace('Jakarta', `url(${staticFile('fonts/jakarta.woff2')})`, { weight: '200 800' }),
      new FontFace('PlexMono', `url(${staticFile('fonts/plexmono.woff2')})`, { weight: '500' })]
    Promise.all(faces.map((f) => f.load().then((l) => document.fonts.add(l)))).then(() => continueRender(handle))
  }, [handle])
  return null
}
