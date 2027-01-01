/** What is written on the tokens and on the signs of the harbours. */
import { CanvasTexture, SRGBColorSpace } from 'three'
import { pictureUrl } from '@/lib/art'
import { RESOURCE_VALUES, type DiscNumber, type Resource } from '@/lib/engine/contract'
import { NUMBERS_PICTURE } from './dice/numbers'
import { THING } from './palette'

type Cell = readonly [number, number, number, number]

/** Cells in rows, for one texture with many pictures. */
export function sheet<Key>(keys: readonly Key[], columns: number, width: number, height: number) {
  const rows = Math.ceil(keys.length / columns)
  return {
    keys,
    width,
    height,
    size: [columns * width, rows * height] as const,
    corner: (index: number) =>
      [(index % columns) * width, Math.floor(index / columns) * height] as const,
    /** Left, top, right and bottom, with V up. */
    cellOf(key: Key): Cell {
      const index = keys.indexOf(key)
      const left = (index % columns) / columns
      const top = 1 - Math.floor(index / columns) / rows
      return [left, top, left + 1 / columns, top - 1 / rows]
    },
  }
}

/** The same cells as the painted picture: dice/numbers.ts. */
export const NUMBERS = sheet<DiscNumber>([2, 3, 4, 5, 6, 8, 9, 10, 11, 12], 4, 256, 256)
export const SIGNS = sheet<Resource | 'any'>(['any', ...RESOURCE_VALUES], 2, 512, 288)

/** The display type of the game, from the design tokens. */
export const font = (size: number) =>
  `600 ${size}px ${getComputedStyle(document.documentElement).getPropertyValue('--font-display')}`

export function picture(
  [width, height]: readonly [number, number],
  draw: (brush: CanvasRenderingContext2D) => void
) {
  const canvas = document.createElement('canvas')
  canvas.width = width
  canvas.height = height
  const texture = new CanvasTexture(canvas)
  texture.colorSpace = SRGBColorSpace
  texture.anisotropy = 8
  const redraw = () => {
    const brush = canvas.getContext('2d')
    if (!brush) return
    brush.clearRect(0, 0, width, height)
    draw(brush)
    texture.needsUpdate = true
  }
  redraw()
  return { texture, redraw }
}

/** Without the font or a drawing the picture still reads, so a failure changes nothing. */
export const whenReady = (parts: Promise<unknown>[], then: () => void) =>
  parts.forEach(part => void part.then(then, () => undefined))

/** Ways to roll a number with two dice: 2 has one, 6 has five. */
const chances = (value: DiscNumber) => 6 - Math.abs(7 - value)

export async function drawing(url: string) {
  const image = new Image()
  image.src = url
  await image.decode()
  return image
}

/** The number of each hex with its dots: ours at once, and the painted ones when they are here. */
export function numberTexture(changed: () => void): CanvasTexture {
  let painted: HTMLImageElement | null = null
  const { texture, redraw } = picture(NUMBERS.size, brush => {
    if (painted) return void brush.drawImage(painted, 0, 0, ...NUMBERS.size)
    brush.textAlign = 'center'
    NUMBERS.keys.forEach((value, index) => {
      const [left, top] = NUMBERS.corner(index)
      const [x, y] = [left + 128, top + 128]
      brush.fillStyle = value === 6 || value === 8 ? THING.vermilion : THING.ink
      brush.font = font(172)
      brush.fillText(String(value), x, y + 40)
      const dots = chances(value)
      for (let dot = 0; dot < dots; dot++) {
        brush.beginPath()
        brush.arc(x + (dot - (dots - 1) / 2) * 25, y + 78, 9.5, 0, Math.PI * 2)
        brush.fill()
      }
    })
  })
  const picked = drawing(NUMBERS_PICTURE).then(image => {
    painted = image
  })
  whenReady([document.fonts.load(font(172), '8'), picked], () => {
    redraw()
    changed()
  })
  return texture
}

/** 3:1, or 2:1 next to the resource. The canvas of the sail shows between them. */
export function signTexture(changed: () => void): CanvasTexture {
  const drawings = new Map<Resource, HTMLImageElement>()
  const { width, height } = SIGNS
  const { texture, redraw } = picture(SIGNS.size, brush => {
    SIGNS.keys.forEach((cargo, index) => {
      const [left, top] = SIGNS.corner(index)
      const isAny = cargo === 'any'
      brush.fillStyle = THING.ink
      brush.textAlign = 'center'
      brush.font = font(isAny ? 290 : 240)
      brush.fillText(isAny ? '3:1' : '2:1', left + (isAny ? width / 2 : 142), top + 228)
      const image = isAny ? undefined : drawings.get(cargo)
      if (!image) return
      const size = 236
      const shape = image.naturalWidth / image.naturalHeight || 1
      const [w, h] = shape > 1 ? [size, size / shape] : [size * shape, size]
      brush.drawImage(image, left + 388 - w / 2, top + (height - h) / 2, w, h)
    })
  })
  const loaded = RESOURCE_VALUES.map(async resource => {
    drawings.set(resource, await drawing(pictureUrl(`resources/${resource}`)))
  })
  whenReady([document.fonts.load(font(232), '3'), ...loaded], () => {
    redraw()
    changed()
  })
  return texture
}
