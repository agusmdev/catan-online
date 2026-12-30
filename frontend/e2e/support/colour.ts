/** How different two colours are for people who look at them, also for those who see fewer colours. */

export type Rgb = readonly [number, number, number]
type Matrix = readonly [Rgb, Rgb, Rgb]

/** Machado, Oliveira and Fernandes 2009, the strongest form: without red, green or blue cones. */
const SIGHTS: Record<string, Matrix | null> = {
  'all colours': null,
  'no red cones': [
    [0.152286, 1.052583, -0.204868],
    [0.114503, 0.786281, 0.099216],
    [-0.003882, -0.048116, 1.051998],
  ],
  'no green cones': [
    [0.367322, 0.860646, -0.227968],
    [0.280085, 0.672501, 0.047413],
    [-0.01182, 0.04294, 0.968881],
  ],
  'no blue cones': [
    [1.255528, -0.076749, -0.178779],
    [-0.078411, 0.930809, 0.147602],
    [0.004733, 0.691367, 0.3039],
  ],
}
export const sights = Object.keys(SIGHTS)

export const rgbOf = (hex: string): Rgb => [
  parseInt(hex.slice(1, 3), 16),
  parseInt(hex.slice(3, 5), 16),
  parseInt(hex.slice(5, 7), 16),
]

const linear = (value: number) => {
  const v = value / 255
  return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4
}

function lab(colour: Rgb, sight: string): Rgb {
  const light = colour.map(linear)
  const matrix = SIGHTS[sight]
  const [r, g, b] = matrix
    ? matrix.map(row =>
        Math.min(
          1,
          Math.max(
            0,
            row.reduce((sum, m, i) => sum + m * light[i], 0)
          )
        )
      )
    : light
  const f = (t: number) => (t > 0.008856 ? Math.cbrt(t) : 7.787 * t + 16 / 116)
  const x = f((0.4124564 * r + 0.3575761 * g + 0.1804375 * b) / 0.95047)
  const y = f(0.2126729 * r + 0.7151522 * g + 0.072175 * b)
  const z = f((0.0193339 * r + 0.119192 * g + 0.9503041 * b) / 1.08883)
  return [116 * y - 16, 500 * (x - y), 200 * (y - z)]
}

/** CIEDE2000. Below 2 nobody sees it, and from about 15 on two colours have different names. */
export function difference(one: Rgb, other: Rgb, sight = sights[0]): number {
  const [l1, a1, b1] = lab(one, sight)
  const [l2, a2, b2] = lab(other, sight)
  const RAD = Math.PI / 180
  const far = 25 ** 7
  const mean = (Math.hypot(a1, b1) + Math.hypot(a2, b2)) / 2
  const g = 1.5 - 0.5 * Math.sqrt(mean ** 7 / (mean ** 7 + far))
  const c1 = Math.hypot(a1 * g, b1)
  const c2 = Math.hypot(a2 * g, b2)
  const h1 = (Math.atan2(b1, a1 * g) / RAD + 360) % 360
  const h2 = (Math.atan2(b2, a2 * g) / RAD + 360) % 360
  const isGrey = c1 * c2 < 1e-9
  let turn = isGrey ? 0 : h2 - h1
  if (turn > 180) turn -= 360
  if (turn < -180) turn += 360
  const hue = isGrey ? h1 + h2 : (h1 + turn / 2 + 360) % 360
  const l = (l1 + l2) / 2
  const c = (c1 + c2) / 2
  const t =
    1 -
    0.17 * Math.cos((hue - 30) * RAD) +
    0.24 * Math.cos(2 * hue * RAD) +
    0.32 * Math.cos((3 * hue + 6) * RAD) -
    0.2 * Math.cos((4 * hue - 63) * RAD)
  const dl = (l2 - l1) / (1 + (0.015 * (l - 50) ** 2) / Math.sqrt(20 + (l - 50) ** 2))
  const dc = (c2 - c1) / (1 + 0.045 * c)
  const dh = (2 * Math.sqrt(c1 * c2) * Math.sin((turn / 2) * RAD)) / (1 + 0.015 * c * t)
  const twist =
    -2 *
    Math.sqrt(c ** 7 / (c ** 7 + far)) *
    Math.sin(60 * Math.exp(-(((hue - 275) / 25) ** 2)) * RAD)
  return Math.sqrt(dl ** 2 + dc ** 2 + dh ** 2 + twist * dc * dh)
}

/** The middle of each channel: what most of these pixels look like. */
export function middle(colours: readonly Rgb[]): Rgb {
  const of = (channel: 0 | 1 | 2) =>
    colours.map(colour => colour[channel]).sort((a, b) => a - b)[colours.length >> 1]
  return [of(0), of(1), of(2)]
}
