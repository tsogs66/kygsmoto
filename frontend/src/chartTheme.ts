import { useEffect, useState } from 'react'

/**
 * What the charts are allowed to look like, read from the live theme.
 *
 * Recharts takes plain values, not CSS — it paints ticks and tooltips into
 * SVG attributes, so it cannot see a custom property. These used to be
 * literal darks, which was fine until the app grew a light mode and the axis
 * labels turned invisible on white. So the values are read back out of the
 * computed stylesheet at render time and re-read whenever the theme changes.
 */

const read = (name: string, fallback: string) =>
  getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fallback

function snapshot() {
  const grid = read('--line', '#2a2a2a')
  const soft = read('--ink-soft', '#b5b5b5')
  const ink = read('--ink', '#f4f4f4')
  const surface = read('--bg-elevated', '#161616')
  return {
    grid,
    tick: { fontSize: 11, fill: soft },
    tickLarge: { fontSize: 12, fill: soft },
    /** Series colours, ordered so neighbours stay distinguishable. */
    colors: [
      read('--accent', '#e11d1d'),
      read('--accent-2', '#ffc400'),
      read('--info', '#4ea8ff'),
      read('--ok', '#3ccf7a'),
      '#a78bfa',
      '#ff8c42',
    ],
    /** A raised card, not a white box punched into the page. */
    tooltip: {
      contentStyle: {
        background: surface,
        border: `1px solid ${grid}`,
        borderRadius: 10,
        color: ink,
      },
      labelStyle: { color: soft },
      itemStyle: { color: ink },
      cursor: { fill: read('--accent-tint', 'rgba(225, 29, 29, 0.14)') },
    },
  }
}

export type ChartTheme = ReturnType<typeof snapshot>

/**
 * Re-reads when the theme attribute flips. A MutationObserver rather than
 * lifting theme state through every page: the charts only care that it
 * changed, not who changed it.
 */
export function useChartTheme(): ChartTheme {
  const [tokens, setTokens] = useState(snapshot)

  useEffect(() => {
    const observer = new MutationObserver(() => setTokens(snapshot()))
    observer.observe(document.documentElement, {
      attributes: true,
      attributeFilter: ['data-theme'],
    })
    return () => observer.disconnect()
  }, [])

  return tokens
}
