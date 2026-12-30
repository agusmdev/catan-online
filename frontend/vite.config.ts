import { defineConfig, type Plugin } from 'vite'
import { devtools } from '@tanstack/devtools-vite'
import { tanstackStart } from '@tanstack/react-start/plugin/vite'
import viteReact from '@vitejs/plugin-react'
import viteTsConfigPaths from 'vite-tsconfig-paths'
import { nitro } from 'nitro/vite'
import tailwindcss from '@tailwindcss/vite'
import { assets3d } from './src/features/board3d/vite-plugin'
import { engineWasm } from './src/lib/engine/vite-plugin'
import { licenses } from './src/lib/licenses/vite-plugin'

// In development nitro takes a request for a JSON module (/src/x.json?import) or a shader for a page and
// answers 404, so no page that imports one starts. It leaves addresses that begin with /@ alone.
const jsonModules: Plugin = {
  name: 'json-modules',
  apply: 'serve',
  enforce: 'pre',
  configureServer({ config: { root }, middlewares }) {
    middlewares.use((request, _response, next) => {
      if (/^\/src\/[^?]*\.(json|glsl)(\?|$)/.test(request.url ?? ''))
        request.url = `/@fs${root}${request.url}`
      next()
    })
  },
}

const config = defineConfig({
  // The production server sends each file as it is on disk, so SVG, JavaScript and CSS are
  // compressed at build time. WebP and WOFF2 are compressed formats already and stay as they are.
  // e2e/support/vite.config.ts turns this off.
  nitro: { compressPublicAssets: { gzip: true, brotli: true } },
  plugins: [
    jsonModules,
    // The devtools server event bus always listens on port 42069. The e2e stack
    // (E2E_RUNNER_PID is set by playwright.config.ts) turns it off, so a test
    // run can start while `bun run dev` or another checkout's e2e run is up.
    devtools({ eventBusConfig: { enabled: !process.env.E2E_RUNNER_PID } }),
    engineWasm(),
    assets3d(),
    licenses(),
    nitro({ plugins: ['./src/nitro-plugin.ts'] }),
    // this is the plugin that enables path aliases
    viteTsConfigPaths({
      projects: ['./tsconfig.json'],
    }),

    tanstackStart(),
    viteReact(),
    tailwindcss(),
  ],
  optimizeDeps: {
    // TanStack Start has no index.html, so Vite finds dependencies only when a
    // page first imports them, then re-bundles and reloads the page (and old
    // module requests fail with "504 Outdated Optimize Dep"). Scanning all app
    // sources at startup bundles everything up front.
    entries: ['src/**/*.{ts,tsx}'],
  },
})

export default config
