/** The painted pictures of the 3D table. Each family writes its own part: docs/ART3D.md. */

// <icons> Written by assets/src3d/icons/build.sh. Do not edit by hand.
// prettier-ignore
const SHEETS_3D = {
  icons: { url: '/assets3d/art/icons-f6e9fbd2.webp', cell: 96, columns: 7, rows: 6 },
  'icons-mareas': { url: '/assets3d/art/icons-mareas-89546ee3.webp', cell: 96, columns: 4, rows: 2 },
  'icons-murallas': { url: '/assets3d/art/icons-murallas-84dbea05.webp', cell: 96, columns: 8, rows: 3 },
  shields: { url: '/assets3d/art/shields-aa180e0b.webp', cell: 192, columns: 6, rows: 1 },
  seals: { url: '/assets3d/art/seals-27e8313e.webp', cell: 96, columns: 6, rows: 1 },
  avatars: { url: '/assets3d/art/avatars-c6e3f40f.webp', cell: 256, columns: 5, rows: 4 },
  'avatars-small': { url: '/assets3d/art/avatars-small-dce5d622.webp', cell: 96, columns: 5, rows: 4 },
  'app-icon': { url: '/assets3d/art/app-icon-5d7d61ad.webp', cell: 512, columns: 1, rows: 1 },
  loading: { url: '/assets3d/art/loading-6c57ea7e.webp', cell: 512, columns: 1, rows: 1 },
} as const

/** The small painted objects. assets/src3d/icons/README.md says what each one means. For 20 to 48 px. */
// prettier-ignore
export const PAINTED_ICONS = ['angry', 'applause', 'army', 'bank', 'bot', 'build', 'buy', 'chat', 'city', 'connection', 'connection-lost', 'development', 'dice', 'discard', 'door-closed', 'door-open', 'end-turn', 'friend', 'guest', 'hand', 'happy', 'harbour', 'host', 'invite', 'knight', 'laughing', 'log', 'paused', 'points', 'ranking', 'road', 'road-length', 'robber', 'rules', 'sad', 'settlement', 'spectator', 'start', 'surprised', 'timer', 'trade', 'trophy'] as const

/** The same for an expansion, each in a sheet of its own that only its games load. The name has the expansion first: 'mareas/ship'. */
// prettier-ignore
export const PAINTED_EXPANSION_ICONS = {
  mareas: ['corsair', 'fair', 'flag', 'fog', 'island', 'lair', 'lighthouse', 'ship'],
  murallas: ['ale', 'banner', 'edict', 'event-forced-march', 'event-march', 'event-muster', 'fair', 'landmark-fair', 'landmark-watch', 'landmark-works', 'laurel', 'march', 'promote', 'raid', 'rally', 'repair', 'ruin', 'steel', 'tile', 'wall', 'watch', 'works'],
} as const
type PaintedExpansion = keyof typeof PAINTED_EXPANSION_ICONS
type ExpansionIcon = {
  [Name in PaintedExpansion]: `${Name}/${(typeof PAINTED_EXPANSION_ICONS)[Name][number]}`
}[PaintedExpansion]
export type PaintedIcon = (typeof PAINTED_ICONS)[number] | ExpansionIcon

/** The portraits. The first twelve are the keys the server knows today; the rest wait for it. For 40 to 256 px. */
// prettier-ignore
export const PAINTED_AVATARS = ['lion', 'eagle', 'wolf', 'stag', 'boar', 'bear', 'griffin', 'dragon', 'horse', 'tower', 'ship', 'oak', 'fox', 'owl', 'hare', 'cat', 'badger', 'frog', 'goose', 'ram'] as const
export type PaintedAvatar = (typeof PAINTED_AVATARS)[number]

/** The six players, by the colour codes of the rules contract. */
// prettier-ignore
export const PAINTED_CRESTS = ['blue', 'brown', 'green', 'orange', 'red', 'white'] as const
export type PaintedCrest = (typeof PAINTED_CRESTS)[number]

export interface PaintedPicture {
  url: string
  /** Width and height of the picture in the file, in px. On a sharp screen show it at half of this or less. */
  size: number
  /** Shows the picture as the background of a square element of any size. */
  style: { backgroundImage: string; backgroundSize: string; backgroundPosition: string }
}

function cell(sheet: keyof typeof SHEETS_3D, index: number): PaintedPicture {
  const { url, cell: size, columns, rows } = SHEETS_3D[sheet]
  const place = (at: number, count: number) => (count > 1 ? `${(at / (count - 1)) * 100}%` : '0%')
  return {
    url,
    size,
    style: {
      backgroundImage: `url(${url})`,
      backgroundSize: `${columns * 100}% ${rows * 100}%`,
      backgroundPosition: `${place(index % columns, columns)} ${place(Math.floor(index / columns), rows)}`,
    },
  }
}

export function paintedIcon(name: PaintedIcon): PaintedPicture {
  const [first, second] = name.split('/')
  const at = (names: readonly string[], icon: string) => names.indexOf(icon)
  if (!second) return cell('icons', at(PAINTED_ICONS, first))
  const expansion = first as PaintedExpansion
  return cell(`icons-${expansion}`, at(PAINTED_EXPANSION_ICONS[expansion], second))
}

/** `small` is the light sheet, for up to 48 px: seats, plates, lists. The large one is for the picker and the profile. */
export const paintedAvatar = (name: PaintedAvatar, small = false) =>
  cell(small ? 'avatars-small' : 'avatars', PAINTED_AVATARS.indexOf(name))

/** The shield, for 32 to 96 px. The round `seal` has a larger mark: use it from 16 to 32 px. */
export const paintedCrest = (name: PaintedCrest, seal = false) =>
  cell(seal ? 'seals' : 'shields', PAINTED_CRESTS.indexOf(name))

/** 512 px. The app icon fills its square and keeps what matters inside the round mask of a phone. */
export const APP_ICON_3D = SHEETS_3D['app-icon'].url
/** 512 px on nothing, for the time while the table loads. */
export const LOADING_3D = SHEETS_3D.loading.url
// </icons>
