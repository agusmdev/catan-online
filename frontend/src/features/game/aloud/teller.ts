/**
 * Decides when to speak. Bots play faster than anybody can listen, so news waits for a pause, is
 * said together, and the least of it is left out: the log has everything.
 */
import { t } from '@/i18n/es'
import { countOf, mapResources } from '../hand/resources'
import type { Change, News } from './news'

export interface Speech {
  text: string
  /** It may interrupt what the screen reader is saying. */
  urgent: boolean
}

/** No news for this long: say what there is. */
const PAUSE_MS = 400
/** Said even if there is no pause. */
const LONGEST_WAIT_MS = 2000
/** What arrives together is said together, and the focus has moved by then. */
const URGENT_MS = 200
/** About 15 characters a second: a normal pace. */
const MS_PER_CHARACTER = 65
const LONGEST_SPEECH_MS = 7000
/** Sentences in one go. */
const MOST = 5

export class Teller {
  private waiting: News[] = []
  private said = new Set<string>()
  private since = 0
  private busyUntil = 0
  /** What is being said must be heard to its end. */
  private isWeighty = false
  private timer: ReturnType<typeof setTimeout> | undefined

  constructor(private speak: (speech: Speech) => void) {}

  add(changes: Change[]) {
    const now = performance.now()
    if (this.waiting.length === 0) this.since = now
    for (const change of changes) this.apply(change)
    clearTimeout(this.timer)
    if (this.waiting.length === 0) return
    if (this.waiting.some(({ isAnswer }) => isAnswer)) this.busyUntil = now
    const wait = this.waiting.some(({ urgent }) => urgent)
      ? URGENT_MS
      : Math.max(Math.min(PAUSE_MS, this.since + LONGEST_WAIT_MS - now), this.busyUntil - now)
    this.timer = setTimeout(() => this.flush(), wait)
  }

  stop() {
    clearTimeout(this.timer)
  }

  private take(topics: string[]): boolean {
    const before = this.waiting.length
    this.waiting = this.waiting.filter(({ topic }) => !topic || !topics.includes(topic))
    return this.waiting.length < before
  }

  private apply(change: Change) {
    if (change.type === 'forget') {
      this.take(change.topics)
      change.topics.forEach(topic => this.said.delete(topic))
      return
    }
    const { news } = change
    if (change.type === 'close') {
      const wasWaiting = this.take([change.topic])
      if (this.said.delete(change.topic) && !wasWaiting) this.waiting.push(news)
      return
    }
    if (news.topic === 'end') this.waiting = []
    if (news.topic) this.take([news.topic])
    const { gains } = news
    const earlier = gains && this.waiting.find(other => other.gains)?.gains
    if (!gains || !earlier) {
      this.waiting.push(news)
      return
    }
    const sum = mapResources(kind => countOf(earlier, kind) + countOf(gains, kind))
    this.waiting = this.waiting.filter(other => !other.gains)
    this.waiting.push({ ...news, gains: sum, text: t.aloud.received(sum) })
  }

  private flush() {
    const now = performance.now()
    const isUrgent = this.waiting.some(({ urgent }) => urgent)
    let news = isUrgent ? this.waiting.filter(({ weight }) => weight > 1) : this.waiting
    while (news.length > MOST) {
      const least = Math.min(...news.map(({ weight }) => weight))
      const index = news.findIndex(({ weight }) => weight === least)
      news = news.filter((_, position) => position !== index)
    }
    this.waiting = []
    for (const { topic } of news) if (topic) this.said.add(topic)
    const text = news.map(({ text }) => text).join(' ')
    // Two weighty things in a row: the second one waits its turn in the screen reader.
    const urgent = isUrgent && !(this.isWeighty && now < this.busyUntil)
    const length = Math.min(text.length * MS_PER_CHARACTER, LONGEST_SPEECH_MS)
    this.busyUntil = urgent ? now + length : Math.max(now, this.busyUntil) + length
    this.isWeighty = news.some(({ weight }) => weight === 3)
    this.speak({ text, urgent })
  }
}
