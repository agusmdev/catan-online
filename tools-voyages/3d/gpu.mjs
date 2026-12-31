import { createRequire } from 'node:module'
const require = createRequire('/home/agustin/.t3/worktrees/catan-online/t3-40afbeef-393bb15b7146e3c6/frontend/package.json')
const { chromium } = require('@playwright/test')
for (const args of [['--use-angle=gl-egl'], ['--use-angle=vulkan', '--enable-features=Vulkan'], ['--use-gl=egl']]) {
  const b = await chromium.launch({ channel: 'chromium', args: [...args, '--ignore-gpu-blocklist', '--enable-gpu'] }).catch(e => (console.log(args[0], e.message.slice(0, 200)), null))
  if (!b) continue
  const p = await b.newPage()
  console.log(args[0], await p.evaluate(() => { const g = document.createElement('canvas').getContext('webgl2'); if (!g) return 'no webgl2'; const e = g.getExtension('WEBGL_debug_renderer_info'); return e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : g.getParameter(g.RENDERER) }))
  await b.close()
}
