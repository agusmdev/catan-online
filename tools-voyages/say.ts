import { t } from '/home/agustin/.t3/worktrees/catan-online/feat-expansion-horizont-47b1f5000e04da90/frontend/src/i18n/es'
const v=t.voyages
console.log(v.board.ship('blanco',1,'mar, al este de bosque 11',[{type:'crew'},{type:'crew'}])); console.log(v.board.ship('azul',2,'mar',[{type:'crate',resource:'wool'},{type:'crew'}])); console.log(v.board.crews('escondite 8 de fuerza 3',[{colour:'azul',count:2},{colour:'rojo',count:1}])); console.log(v.hex.den(8,3,2)); v.guide.list.forEach(x=>console.log('-',x)); console.log(v.guide.banner)
