// Replay the cases of native.py through the WebAssembly builds, as the browser will.
import fs from 'node:fs'

const [engineFile, parityFile, casesFile] = process.argv.slice(2)
const load = (file) => {
  const e = new WebAssembly.Instance(new WebAssembly.Module(fs.readFileSync(file)), {}).exports
  e.__wasm_call_ctors?.()
  return e
}
const builds = { engine: load(engineFile), parity: load(parityFile) }
const cases = fs.readFileSync(casesFile)
let count = 0
let bad = 0
let traps = 0
for (let at = 0; at < cases.length; count++) {
  const nameSize = cases.readUInt8(at)
  const [inputSize, room, size, answerSize] = [1, 5, 9, 13].map((i) => cases.readUInt32LE(at + i))
  at += 17
  const take = (n) => cases.subarray(at, (at += n))
  const name = take(nameSize).toString()
  const input = take(inputSize)
  const want = take(answerSize)
  const kind = name.split('_')[0]
  const e = builds[kind]
  // One byte more than needed, so that neither pointer is null.
  const from = e.blood_alloc(inputSize + 1, 16) >>> 0
  const to = e.blood_alloc(room + 1, 16) >>> 0
  new Uint8Array(e.memory.buffer).set(input, from)
  try {
    const got = Number(e[name](from, inputSize, to, room))
    const answer = Buffer.from(new Uint8Array(e.memory.buffer, to, answerSize))
    if (got !== size || !answer.equals(want)) {
      if (bad++ < 5) console.log(`wasm: ${name} differs: ${input.subarray(0, 200)}\n  ${answer.subarray(0, 200)}\n  ${want.subarray(0, 200)}`)
    }
    e.blood_free(to, room + 1)
    e.blood_free(from, inputSize + 1)
  } catch (error) {
    if (traps++ < 5) console.log(`wasm: trap in ${name}: ${error}: ${input.subarray(0, 200)}`)
    builds[kind] = load(kind === 'engine' ? engineFile : parityFile)
  }
}
console.log(`parity: ${count} cases, ${bad} mismatches, ${traps} traps`)
process.exit(count > 0 && bad === 0 && traps === 0 ? 0 : 1)
