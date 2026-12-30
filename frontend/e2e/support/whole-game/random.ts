/** Random choices that come again with the same seed. */
export class Random {
  private state: number

  /** The same words give the same numbers, whatever was drawn from any other one. */
  constructor(...words: (string | number)[]) {
    let hash = 2166136261
    for (const char of words.join(' ')) hash = Math.imul(hash ^ char.charCodeAt(0), 16777619)
    this.state = hash >>> 0
  }

  /** From 0 to 1 (mulberry32). */
  next = (): number => {
    this.state = (this.state + 0x6d2b79f5) | 0
    let value = Math.imul(this.state ^ (this.state >>> 15), 1 | this.state)
    value = (value + Math.imul(value ^ (value >>> 7), 61 | value)) ^ value
    return ((value ^ (value >>> 14)) >>> 0) / 4294967296
  }

  between = (from: number, to: number) => Math.round(from + (to - from) * this.next())
  chance = (probability: number) => this.next() < probability
  pick = <T>(list: readonly T[]): T => list[Math.floor(this.next() * list.length)]
}
