import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

// The module reads localStorage and sets <html lang> when it is first imported, so each case re-imports it.
async function load() {
  vi.resetModules()
  return (await import('./index')).default
}

describe('initial language', () => {
  beforeEach(() => localStorage.clear())
  afterEach(() => vi.unstubAllGlobals())

  it('is English by default, even when the browser language is French', async () => {
    vi.stubGlobal('navigator', { ...navigator, language: 'fr-FR' })
    const i18n = await load()
    expect(i18n.language).toBe('en')
    expect(document.documentElement.lang).toBe('en')
  })

  it('keeps the language the user chose earlier', async () => {
    localStorage.setItem('alerte.lang', 'fr')
    const i18n = await load()
    expect(i18n.language).toBe('fr')
    expect(document.documentElement.lang).toBe('fr')
  })

  it('ignores an unknown stored value', async () => {
    localStorage.setItem('alerte.lang', 'de')
    expect((await load()).language).toBe('en')
  })
})
