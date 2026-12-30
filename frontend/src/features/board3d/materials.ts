import {
  AdditiveBlending,
  BackSide,
  CanvasTexture,
  MeshBasicMaterial,
  MeshStandardMaterial,
  RepeatWrapping,
  SRGBColorSpace,
  Vector2,
  type Material,
} from 'three'
import { randomFrom } from './build'
import { THING } from './palette'
import playerFragment from './player.fragment.glsl?raw'
import playerLight from './player.light.glsl?raw'
import playerVertex from './player.vertex.glsl?raw'
import { shared, sharedLike } from './shared'

/** All simple shapes: their colours are in their corners. */
export const simpleMaterial = shared(
  new MeshStandardMaterial({ vertexColors: true, roughness: 0.82 })
)

/**
 * The parts of a piece that carry its player. The colour is the colour of the instance and the mark
 * is its number `pattern`: see palette.ts. A finished model brings a map for the mark (`uv1`, in
 * units of the table); on a simple shape the mark follows its faces.
 */
export function playerMaterial(finished?: MeshStandardMaterial, hasMarkUv = false) {
  const material = finished?.clone() ?? new MeshStandardMaterial({ roughness: 0.5 })
  if (hasMarkUv) material.defines = { ...material.defines, USE_MARK_UV: '' }
  material.onBeforeCompile = shader => {
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', playerVertex)
      .replace(
        '#include <begin_vertex>',
        '#include <begin_vertex>\nvPattern = pattern; vPatternAt = position; vPatternFacing = normal;\n' +
          '#ifdef USE_MARK_UV\nvPatternUv = vec2(uv1.x, 1.0 - uv1.y);\n#endif'
      )
    shader.fragmentShader = shader.fragmentShader
      .replace(
        '#include <common>',
        '#include <common>\nvarying float vPattern; varying vec3 vPatternAt; varying vec3 vPatternFacing; varying vec2 vPatternUv; vec3 ownColour; float ownShade;'
      )
      .replace('#include <color_fragment>', playerFragment)
      .replace('#include <tonemapping_fragment>', playerLight)
  }
  material.customProgramCacheKey = () => 'player'
  return material
}

/** A copy that also draws the same: three.js leaves out what we add to the program. */
export function sameMaterial<T extends Material>(source: T): T {
  const copy = source.clone()
  copy.defines = { ...source.defines }
  copy.onBeforeCompile = source.onBeforeCompile
  copy.customProgramCacheKey = source.customProgramCacheKey
  return copy
}

const ghosts = new WeakMap<Material, Material>()

/** The same material, pale: a piece where it may go. */
export function ghostOf(material: Material): Material {
  const known = ghosts.get(material)
  if (known) return known
  const ghost = sharedLike(material, sameMaterial(material))
  ghost.transparent = true
  ghost.opacity = 0.55
  ghosts.set(material, ghost)
  return ghost
}

export const goldMark = shared(new MeshBasicMaterial({ color: '#ffc845', toneMapped: false }))
export const inkMark = shared(new MeshBasicMaterial({ color: THING.ink, toneMapped: false }))

/** Of `rimMaterial`, as a share of half the picture: Scene.tsx keeps it even on the screen. */
export const rimWidth = { value: new Vector2(0.01, 0.01) }

/** The edge around a figure: its own shape a little larger, seen from inside. */
export const rimMaterial = shared(
  new MeshBasicMaterial({ color: '#ffdf9e', side: BackSide, toneMapped: false })
)
rimMaterial.onBeforeCompile = shader => {
  shader.uniforms.uRim = rimWidth
  shader.vertexShader =
    'uniform vec2 uRim;\n' +
    shader.vertexShader.replace(
      '#include <project_vertex>',
      `#include <project_vertex>
      vec4 outward = projectionMatrix * modelViewMatrix * instanceMatrix * vec4(normal, 0.0);
      gl_Position.xy += normalize(outward.xy / uRim + 1e-6) * uRim * gl_Position.w;`
    )
}

/** A pool of warm light on the ground. It only adds light, so it never hides what is under it. */
export function glow(strength: number): MeshBasicMaterial {
  const size = 128
  const canvas = document.createElement('canvas')
  canvas.width = canvas.height = size
  const brush = canvas.getContext('2d')
  if (brush) {
    const light = brush.createRadialGradient(size / 2, size / 2, 4, size / 2, size / 2, size / 2)
    light.addColorStop(0, 'rgb(255 176 84 / 0.95)')
    light.addColorStop(0.45, 'rgb(255 150 60 / 0.42)')
    light.addColorStop(1, 'rgb(255 130 40 / 0)')
    brush.fillStyle = light
    brush.fillRect(0, 0, size, size)
  }
  const map = shared(new CanvasTexture(canvas))
  map.colorSpace = SRGBColorSpace
  return shared(
    new MeshBasicMaterial({
      map,
      opacity: strength,
      transparent: true,
      blending: AdditiveBlending,
      depthWrite: false,
      // It lies on the ground, which is not quite flat.
      polygonOffset: true,
      polygonOffsetFactor: -6,
      polygonOffsetUnits: -6,
    })
  )
}

// ---- Wood and water ----

/** Long planks with a grain, to be tinted. */
export function woodTexture(): CanvasTexture {
  const canvas = document.createElement('canvas')
  canvas.width = canvas.height = 512
  const brush = canvas.getContext('2d')
  const random = randomFrom(3)
  if (brush) {
    for (let plank = 0; plank < 4; plank++) {
      const light = 72 + random() * 14
      brush.fillStyle = `hsl(30 12% ${light}%)`
      brush.fillRect(0, plank * 128, 512, 128)
      for (let line = 0; line < 90; line++) {
        const y = plank * 128 + random() * 128
        brush.strokeStyle = `hsl(26 25% ${light - 10 - random() * 25}% / ${0.08 + random() * 0.2})`
        brush.lineWidth = 0.5 + random() * 2
        brush.beginPath()
        brush.moveTo(0, y)
        brush.bezierCurveTo(170, y + random() * 10 - 5, 340, y + random() * 10 - 5, 512, y)
        brush.stroke()
      }
      brush.fillStyle = 'hsl(24 40% 14% / 0.75)'
      brush.fillRect(0, plank * 128, 512, 2.5)
    }
  }
  const texture = new CanvasTexture(canvas)
  texture.colorSpace = SRGBColorSpace
  texture.wrapS = texture.wrapT = RepeatWrapping
  texture.repeat.set(5, 5)
  texture.anisotropy = 4
  return texture
}

/** Small waves as a normal map that repeats. */
export function waveTexture(): CanvasTexture {
  const size = 128
  const canvas = document.createElement('canvas')
  canvas.width = canvas.height = size
  const brush = canvas.getContext('2d')
  const random = randomFrom(11)
  const waves = Array.from({ length: 14 }, () => ({
    x: Math.round(random() * 10 - 5),
    y: Math.round(random() * 10 - 5),
    phase: random() * 6.3,
  }))
  if (brush) {
    const image = brush.createImageData(size, size)
    for (let y = 0; y < size; y++) {
      for (let x = 0; x < size; x++) {
        let dx = 0
        let dy = 0
        for (const wave of waves) {
          const slope = Math.cos(((x * wave.x + y * wave.y) / size) * Math.PI * 2 + wave.phase)
          dx += slope * wave.x
          dy += slope * wave.y
        }
        image.data.set([128 + dx * 2.2, 128 + dy * 2.2, 255, 255], (y * size + x) * 4)
      }
    }
    brush.putImageData(image, 0, 0)
  }
  const texture = new CanvasTexture(canvas)
  texture.wrapS = texture.wrapT = RepeatWrapping
  texture.repeat.set(4, 4)
  return texture
}
