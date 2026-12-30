import hashes from './scenes.json'

/** The places of the hall, from assets/src3d/pages/build.py. */
export type SceneName =
  | 'table-wide'
  | 'table-tall'
  | 'door'
  | 'gate'
  | 'hearth'
  | 'ledger'
  | 'board'
  | 'shields'
  | 'wall'
  | 'close-roll'
  | 'close-trade'
  | 'close-build'

const known: Partial<Record<string, string>> = hashes

/** The address of a file of public/assets3d/art/pages, with the hash of its content. */
export function sceneUrl(file: string): string {
  return `/assets3d/art/pages/${file}.webp?v=${known[file] ?? ''}`
}

/** For `srcset`: the widths that exist. A place painted in one light alone has it day and night. */
export function sceneSet(name: SceneName, mode: 'day' | 'night'): string {
  const files = (light: string) =>
    [800, 1600].flatMap(width => {
      const file = `${name}-${light}-${width}`
      return known[file] ? `${sceneUrl(file)} ${width}w` : []
    })
  const own = files(mode)
  return (own.length ? own : files(mode === 'day' ? 'night' : 'day')).join(', ')
}
