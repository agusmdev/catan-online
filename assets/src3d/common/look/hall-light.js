/**
 * Puts the light of the hall into a scene, by day or by night, and says where the camera of the game is.
 * The numbers are data: /assets3d/hall_light.json, made by the family `hall`. The previews and
 * the game use the same numbers, so a model that looks right here looks right there. Plain three.js, no imports: pass THREE in.
 */
export const CAMERA = { fov: 32, tilt: 40 } // degrees; tilt 0 looks straight down

/**
 * data: the content of hall_light.json. environment: an equirectangular texture, the .hdr that it names.
 * shadow: side of the shadow picture, 0 for none. level 'low' leaves out the lights marked 'high'.
 * reach: narrows the shadow to a small scene, for close pictures. wide: a board so many times wider than the island
 * of 3 and 4 needs its lamps so many times further away, or its ends are dark. Returns the lights by name.
 */
export function lightHall(THREE, renderer, scene, time, { data, environment, shadow = 2048, level = 'high', reach, wide = 1 }) {
  const l = data[time]
  renderer.toneMapping = THREE[`${l.toneMapping}ToneMapping`]
  renderer.toneMappingExposure = l.exposure
  renderer.shadowMap.enabled = shadow > 0
  renderer.shadowMap.type = THREE.PCFSoftShadowMap
  const pmrem = new THREE.PMREMGenerator(renderer)
  scene.environment = pmrem.fromEquirectangular(environment).texture
  scene.environmentIntensity = l.environment.intensity
  pmrem.dispose()
  scene.background = new THREE.Color(l.background)
  const lights = {}
  for (const d of l.lights) {
    if (level !== 'high' && d.level === 'high') continue
    const light =
      d.type === 'hemisphere' ? new THREE.HemisphereLight(d.color, d.ground, d.intensity)
      : d.type === 'spot' ? new THREE.SpotLight(d.color, d.intensity, d.distance, d.angle, d.penumbra, d.decay)
      : d.type === 'point' ? new THREE.PointLight(d.color, d.intensity, d.distance, d.decay)
      : new THREE.DirectionalLight(d.color, d.intensity)
    if (d.position) light.position.set(...d.position)
    if (light.isSpotLight) light.position.multiplyScalar(wide)
    if (d.target) {
      light.target.position.set(...d.target)
      scene.add(light.target)
    }
    if (d.shadow && shadow) {
      const { mapSize, near, far, ...rest } = d.shadow
      light.castShadow = true
      light.shadow.mapSize.setScalar(Math.min(mapSize, shadow))
      Object.assign(light.shadow.camera, { near: near * wide, far: far * wide })
      Object.assign(light.shadow, rest)
      if (reach && light.isSpotLight) {
        light.angle = Math.atan(reach / light.position.length()) * 2 // a close picture needs a finer shadow
        light.penumbra = 0.4
        light.shadow.normalBias *= 0.2
      }
    }
    scene.add(light)
    lights[d.name] = light
  }
  return lights
}
