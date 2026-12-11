/**
 * Dark or light, remembered per device.
 *
 * The attribute goes on <html> rather than <body> so the token block applies
 * before React mounts — see the inline script in index.html, which sets it
 * from storage on first paint. Without that the app flashes the default
 * theme for a frame on every load.
 *
 * Storage can throw outright in a locked-down browser, so every read and
 * write is guarded: a shop phone with site data blocked still gets a working
 * app, it just forgets the choice between visits.
 */
export type Theme = 'dark' | 'light'

const KEY = 'kygsmoto-theme'

export function storedTheme(): Theme | null {
  try {
    const v = localStorage.getItem(KEY)
    return v === 'dark' || v === 'light' ? v : null
  } catch {
    return null
  }
}

/**
 * Dark until told otherwise.
 *
 * Deliberately not the device's prefers-color-scheme: the shop's site and
 * logo are built on near-black, and most phones ship set to light, so
 * following the device would hand the majority of staff a theme that does
 * not look like the business. Light is a choice, and it sticks once made.
 */
export function initialTheme(): Theme {
  return storedTheme() ?? 'dark'
}

export function applyTheme(theme: Theme) {
  document.documentElement.dataset.theme = theme
  // The phone's own chrome around the page follows this, so a light app in a
  // dark browser frame does not look half-finished.
  document.querySelector('meta[name="theme-color"]')
    ?.setAttribute('content', theme === 'light' ? '#f4f4f5' : '#0b0b0b')
  try {
    localStorage.setItem(KEY, theme)
  } catch {
    /* no storage: the choice lasts for this visit only */
  }
}
