import {
  BufferAttribute,
  BufferGeometry,
  Color,
  CustomBlending,
  DynamicDrawUsage,
  Group,
  InstancedBufferAttribute,
  InstancedMesh,
  Matrix4,
  OneFactor,
  OneMinusSrcAlphaFactor,
  PlaneGeometry,
  Points,
  ShaderMaterial,
  type Camera,
  type WebGLRenderer,
} from 'three'

const MOST = { puffs: 260, patches: 48 }
const colour = new Color()
const matrix = new Matrix4()

/** Dust and light with one kind of paint: with `glow` it only adds light. */
const paint = {
  transparent: true,
  depthWrite: false,
  premultipliedAlpha: true,
  blending: CustomBlending,
  blendSrc: OneFactor,
  blendDst: OneMinusSrcAlphaFactor,
}
const finish = '\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n'

/**
 * Soft round things: puffs of dust, smoke and sparks that face the eye, and patches of shadow and
 * light on the ground. They are painted anew for every frame, with one draw call for each kind.
 */
export class Soft {
  readonly group = new Group()
  private puffs: Points<BufferGeometry, ShaderMaterial>
  private patches: InstancedMesh<PlaneGeometry, ShaderMaterial>
  private places = new Float32Array(MOST.puffs * 3)
  private sizes = new Float32Array(MOST.puffs)
  private colours = new Float32Array(MOST.puffs * 4)
  private grounds = new Float32Array(MOST.patches * 4)
  private count = { puffs: 0, patches: 0 }

  constructor() {
    const cloud = new BufferGeometry()
    const dynamic = (values: Float32Array, each: number) =>
      new BufferAttribute(values, each).setUsage(DynamicDrawUsage)
    cloud.setAttribute('position', dynamic(this.places, 3))
    cloud.setAttribute('size', dynamic(this.sizes, 1))
    cloud.setAttribute('tint', dynamic(this.colours, 4))
    this.puffs = new Points(
      cloud,
      new ShaderMaterial({
        ...paint,
        uniforms: { uFocal: { value: 1000 } },
        vertexShader: `
          attribute vec4 tint; attribute float size; varying vec4 vTint; uniform float uFocal;
          void main() {
            vTint = tint;
            vec4 seen = modelViewMatrix * vec4(position, 1.0);
            gl_Position = projectionMatrix * seen;
            gl_PointSize = size * uFocal / -seen.z;
          }`,
        fragmentShader: `
          varying vec4 vTint;
          void main() {
            float far = length(gl_PointCoord - 0.5) * 2.0;
            float soft = 1.0 - smoothstep(0.15, 1.0, far);
            if (soft <= 0.0) discard;
            gl_FragColor = vTint * soft;
            ${finish}
          }`,
      })
    )
    const flat = new PlaneGeometry(2, 2).rotateX(-Math.PI / 2)
    const tint = new InstancedBufferAttribute(this.grounds, 4).setUsage(DynamicDrawUsage)
    flat.setAttribute('tint', tint)
    this.patches = new InstancedMesh(
      flat,
      new ShaderMaterial({
        ...paint,
        polygonOffset: true,
        polygonOffsetFactor: -4,
        polygonOffsetUnits: -4,
        vertexShader: `
          attribute vec4 tint; varying vec4 vTint; varying vec2 vAt;
          void main() {
            vTint = tint; vAt = position.xz;
            gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4(position, 1.0);
          }`,
        fragmentShader: `
          varying vec4 vTint; varying vec2 vAt;
          void main() {
            float soft = 1.0 - smoothstep(0.0, 1.0, length(vAt));
            gl_FragColor = vTint * soft;
            ${finish}
          }`,
      }),
      MOST.patches
    )
    this.patches.instanceMatrix.setUsage(DynamicDrawUsage)
    for (const thing of [this.patches, this.puffs]) {
      thing.frustumCulled = false
      thing.visible = false
      thing.renderOrder = 3
      this.group.add(thing)
    }
  }

  begin() {
    this.count.puffs = this.count.patches = 0
  }

  puff(x: number, y: number, z: number, size: number, hue: string, alpha: number, glow = false) {
    const i = this.count.puffs
    if (i >= MOST.puffs || alpha <= 0.003 || size <= 0) return
    this.count.puffs++
    colour.set(hue)
    this.places.set([x, y, z], i * 3)
    this.sizes[i] = size
    this.colours.set(
      [colour.r * alpha, colour.g * alpha, colour.b * alpha, glow ? 0 : alpha],
      i * 4
    )
  }

  patch(x: number, y: number, z: number, radius: number, hue: string, alpha: number, glow = false) {
    const i = this.count.patches
    if (i >= MOST.patches || alpha <= 0.003 || radius <= 0) return
    this.count.patches++
    colour.set(hue)
    this.patches.setMatrixAt(i, matrix.makeScale(radius, 1, radius).setPosition(x, y, z))
    this.grounds.set(
      [colour.r * alpha, colour.g * alpha, colour.b * alpha, glow ? 0 : alpha],
      i * 4
    )
  }

  flush(gl: WebGLRenderer, eye: Camera) {
    const { puffs, patches, count } = this
    puffs.visible = count.puffs > 0
    puffs.geometry.setDrawRange(0, count.puffs)
    for (const name of ['position', 'size', 'tint']) {
      puffs.geometry.getAttribute(name).needsUpdate = true
    }
    // Pixels of the canvas for one unit at a distance of one.
    puffs.material.uniforms.uFocal.value =
      (eye.projectionMatrix.elements[5] * gl.domElement.height) / 2
    patches.visible = count.patches > 0
    patches.count = count.patches
    patches.instanceMatrix.needsUpdate = true
    patches.geometry.getAttribute('tint').needsUpdate = true
  }

  dispose() {
    for (const { geometry, material } of [this.puffs, this.patches]) {
      geometry.dispose()
      material.dispose()
    }
    this.patches.dispose()
  }
}
