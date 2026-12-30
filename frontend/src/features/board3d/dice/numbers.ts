/**
 * The numbers on the tokens: one picture for all of them, art/numbers.webp, which
 * assets/src3d/dice/numbers.py writes. A number is a thin sheet that lies on the token.
 */
import {
  BufferAttribute,
  type BufferGeometry,
  MeshStandardMaterial,
  PlaneGeometry,
  SRGBColorSpace,
  type Texture,
  TextureLoader,
} from 'three'

export const NUMBERS_PICTURE = '/assets3d/art/numbers.webp'

const ORDER = [2, 3, 4, 5, 6, 8, 9, 10, 11, 12]
const COLUMNS = 4
const ROWS = 3
/** 6 and 8, the numbers that come most often, are red. */
export const isHot = (number: number) => number === 6 || number === 8

/**
 * Which of the two discs (models.ts) carries a number: red goes on ivory, where it is clearest by
 * candle light. The others take turns by their place on the board.
 */
export const tokenKind = (number: number, place: number): 0 | 1 =>
  isHot(number) || place % 2 === 0 ? 0 : 1

/** Half of the sheet: the flat top of the token, inside its ring. */
const REACH = 0.24
/** Just above the plate, which lies a little lower than the ring. */
const LIFT = 0.0565

/**
 * The sheet for one number, in the space of the model `token`: put it at the same place and turn.
 * The sheets of a board can be merged into one mesh, as they share their material.
 */
export function numberSheet(number: number): BufferGeometry {
  const index = ORDER.indexOf(number)
  if (index < 0) throw new Error(`no token has the number ${number}`)
  const left = (index % COLUMNS) / COLUMNS
  const top = 1 - Math.floor(index / COLUMNS) / ROWS
  const sheet = new PlaneGeometry(REACH * 2, REACH * 2).rotateX(-Math.PI / 2)
  sheet.translate(0, LIFT, 0)
  const uv = sheet.getAttribute('uv') as BufferAttribute
  for (let i = 0; i < uv.count; i++) {
    uv.setXY(i, left + uv.getX(i) / COLUMNS, top - (1 - uv.getY(i)) / ROWS)
  }
  return sheet
}

/** `sharpness` is the most that the renderer can do: `renderer.capabilities.getMaxAnisotropy()`. */
export async function loadNumbers(sharpness = 4): Promise<MeshStandardMaterial> {
  const picture: Texture = await new TextureLoader().loadAsync(NUMBERS_PICTURE)
  picture.colorSpace = SRGBColorSpace
  picture.anisotropy = sharpness
  return new MeshStandardMaterial({
    name: 'numbers',
    map: picture,
    transparent: true,
    roughness: 0.55,
    polygonOffset: true,
    polygonOffsetFactor: -2,
    polygonOffsetUnits: -2,
  })
}
