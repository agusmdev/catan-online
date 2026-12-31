import { readdirSync, readFileSync } from 'fs'
// Texts that spell a word of the game by hand. Run in frontend/: bun run ../handoff-mareas/tools/terms.ts (silent = fine)
import { termWords } from '../../frontend/src/i18n/terms'
const d='src/i18n/es/'
const words = Object.values(termWords).flatMap(({ one, many }) => [one, many])
const pattern = new RegExp(`(?<!\\p{L})(${words.join('|')})(?!\\p{L})`, 'iu')
for (const f of readdirSync(d)) readFileSync(d+f,'utf8').split('\n').forEach((l,i)=>{ if(!/^(\/?\*|\/\/)/.test(l.trim())&&pattern.test(l.trim())) console.log(f,i+1,l.trim()) })
