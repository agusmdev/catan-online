import { useEffect, useLayoutEffect, useMemo, useRef } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import { BufferAttribute, BufferGeometry, Mesh, MeshStandardMaterial, type Texture } from 'three'
import type { Stance } from './Instances'
import type { Spot } from './world'

export interface Face extends Spot {
  /** See `Stance.push`. */
  out?: Spot
  /** Its picture: left, top, right and bottom in the texture, from 0 to 1 with V up. */
  cell: readonly [number, number, number, number]
}

interface FacesProps {
  faces: readonly Face[]
  texture: Texture
  size: readonly [number, number]
  /** Above the thing it is painted on. */
  height: number
  stance: () => Stance
}

/** Pictures that lie on tokens and signs and lean with them. All of them are one draw call. */
export function Faces({ faces, texture, size, height, stance }: FacesProps) {
  const invalidate = useThree(state => state.invalidate)
  const mesh = useMemo(() => {
    const material = new MeshStandardMaterial({
      map: texture,
      transparent: true,
      roughness: 0.8,
      polygonOffset: true,
      polygonOffsetFactor: -2,
    })
    const made = new Mesh(new BufferGeometry(), material)
    made.frustumCulled = false
    made.receiveShadow = true
    const uv = faces.flatMap(({ cell: [l, t, r, b] }) => [l, t, r, t, l, b, r, b])
    const index = faces.flatMap((_, at) => [0, 2, 1, 2, 3, 1].map(corner => corner + at * 4))
    const numbers = () => new BufferAttribute(new Float32Array(faces.length * 12), 3)
    made.geometry.setAttribute('position', numbers())
    made.geometry.setAttribute('normal', numbers())
    made.geometry.setAttribute('uv', new BufferAttribute(new Float32Array(uv), 2))
    made.geometry.setIndex(index)
    return made
  }, [faces, texture])
  useEffect(
    () => () => {
      mesh.geometry.dispose()
      mesh.material.dispose()
    },
    [mesh]
  )

  const last = useRef('')
  useLayoutEffect(() => {
    last.current = ''
    invalidate()
  }, [mesh, invalidate])

  useFrame(() => {
    const { lean, scale, y, z: ahead = 0, push = 0 } = stance()
    const now = `${lean.toFixed(3)} ${scale.toFixed(3)} ${y.toFixed(3)}`
    if (now === last.current) return
    last.current = now
    const place = mesh.geometry.getAttribute('position')
    const normal = mesh.geometry.getAttribute('normal')
    const [sin, cos] = [Math.sin(lean), Math.cos(lean)]
    const [right, near, up] = [(size[0] / 2) * scale, (size[1] / 2) * scale, height * scale]
    faces.forEach((face, at) => {
      const x = face.x + (face.out?.x ?? 0) * push
      const z = face.z + ahead + (face.out?.z ?? 0) * push
      for (let corner = 0; corner < 4; corner++) {
        const side = corner % 2 === 0 ? -right : right
        const depth = corner < 2 ? -near : near
        place.setXYZ(
          at * 4 + corner,
          x + side,
          y + up * cos - depth * sin,
          z + up * sin + depth * cos
        )
        normal.setXYZ(at * 4 + corner, 0, cos, sin)
      }
    })
    place.needsUpdate = normal.needsUpdate = true
  })
  return <primitive object={mesh} dispose={null} />
}
