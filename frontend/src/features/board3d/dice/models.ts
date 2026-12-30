/** The dice and the token discs, from the file that assets/src3d/dice/build.py makes. */
import type { Mesh, Object3D } from 'three'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'

/** The low file has only the models for the low level, with smaller pictures. */
export const diceFile = (low: boolean) => `/assets3d/dice${low ? '.low' : ''}.glb`

export interface DiceModels {
  /** The pale die and the red one: the order of the results. */
  dice: [Object3D, Object3D]
  /** Two kinds of disc, in ivory and in wood. The number is not on them: see numbers.ts. */
  tokens: [Object3D, Object3D]
}

export async function loadDice(low = false): Promise<DiceModels> {
  const file = diceFile(low)
  const { scene } = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(file)
  const model = (name: string) => {
    const found = scene.getObjectByName(low ? `${name}_low` : name)
    if (!found) throw new Error(`${file} has no ${name}`)
    found.traverse(part => {
      if (!(part as Mesh).isMesh) return
      part.castShadow = true
      part.receiveShadow = true
    })
    return found
  }
  return {
    dice: [model('die'), model('die_red')],
    tokens: [model('token'), model('token_b')],
  }
}
