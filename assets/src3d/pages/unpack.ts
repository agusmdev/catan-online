/**
 * The models of the game as Blender can read them, in ~/.cache/comarca-models: the packed files use a
 * compression for meshes that it does not know. Run by make.sh.
 */
import { NodeIO } from '@gltf-transform/core'
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions'
import { MeshoptDecoder } from 'meshoptimizer'
import { mkdir, readdir } from 'node:fs/promises'
import { homedir } from 'node:os'
import { join } from 'node:path'

const FROM = process.env.ASSETS!
const TO = join(homedir(), '.cache/comarca-models')

await MeshoptDecoder.ready
await mkdir(TO, { recursive: true })
const io = new NodeIO()
  .registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ 'meshopt.decoder': MeshoptDecoder })
for (const file of await readdir(FROM)) {
  if (!file.endsWith('.glb') || file.endsWith('.low.glb')) continue
  const model = await io.read(join(FROM, file))
  for (const extension of model.getRoot().listExtensionsUsed()) {
    if (extension instanceof EXTMeshoptCompression) extension.dispose()
  }
  await io.write(join(TO, file), model)
  console.log(file)
}
