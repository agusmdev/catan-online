import { readFileSync, readdirSync } from 'node:fs'
import { termWords } from '/home/agustin/.t3/worktrees/catan-online/feat-expansion-horizont-47b1f5000e04da90/frontend/src/i18n/terms'
const d='/home/agustin/.t3/worktrees/catan-online/feat-expansion-horizont-47b1f5000e04da90/frontend/src/i18n/es/'
const p=new RegExp(`(?<!\\p{L})(${Object.values(termWords).flatMap(({one,many})=>[one,many]).join('|')})(?!\\p{L})`,'iu')
let n=0;for(const f of readdirSync(d))readFileSync(d+f,'utf8').split('\n').forEach((l,i)=>{l=l.trim();if(!/^(\/?\*|\/\/)/.test(l)&&p.test(l)){n++;console.log(f,i+1,l)}})
console.log('words by hand:',n)
