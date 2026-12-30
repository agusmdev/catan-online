/**
 * The production build of the e2e stack: the app's own config, with every output
 * in a folder of this run (E2E_BUILD_DIR). Two runs in one checkout can then
 * build at the same time, and `bun run build` keeps its own .output.
 */
import { join } from 'node:path'
import { mergeConfig, type UserConfig } from 'vite'
import appConfig from '../../vite.config'

const dir = process.env.E2E_BUILD_DIR
if (!dir) throw new Error('E2E_BUILD_DIR is not set: run `bun run test:e2e`')

const output: UserConfig & { nitro: object } = {
  // Nitro reads this key. The preset is the one the Dockerfile's build gets from Bun.
  nitro: {
    preset: 'bun',
    buildDir: join(dir, 'build'),
    output: { dir: join(dir, 'output') },
    // stack.sh writes the backend URL into the finished files. A compressed copy would keep the
    // placeholder, and the server already knows the size of each copy, so there are none here.
    compressPublicAssets: false,
  },
}

export default mergeConfig(appConfig, output)
