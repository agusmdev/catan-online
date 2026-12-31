/**
 * Plays the sounds of the table. One for the whole tab, outside React, as the socket is.
 *
 * Nothing ever waits here: a sound that cannot be heard at its moment is never heard. So the first
 * tap in a page, which is when a browser allows sound, brings no burst of old ones.
 */
import { HALL, FILES, SOUNDS, type SoundName, type SoundPack } from './files'
import { getSoundSettings, subscribeToSound } from './settings'

/** One sound that belongs to a move. */
export interface Cue {
  /** Of the base game, or of the pack of the expansion that is played. A name belongs to one pack. */
  sound: SoundName | (string & {})
  /** In ms from the start of the move. */
  at: number
  /** 1 is as loud as it was made. */
  strength?: number
  /** Higher and shorter above 1. */
  rate?: number
}

/** What became of a sound that was asked for. */
export type Outcome =
  | 'played'
  /** The player does not want it. */
  | 'off'
  | 'hidden'
  /** No tap or key in this page yet. */
  | 'blocked'
  /** The file is not here yet, or did not arrive. */
  | 'loading'
  /** This browser has no Web Audio. */
  | 'no_audio'
  /** Enough sounds already. */
  | 'crowded'
  /** The device woke up too slowly. */
  | 'late'
  /** Its scene ended before it. */
  | 'cut'

export interface Heard {
  id: number
  sound: Cue['sound']
  outcome: Outcome
  /** `performance.now()`. */
  at: number
}

/** Each sound that was asked for is also an event of the window, for the tests. */
export const SOUND_EVENT = 'comarca-sound'

/** The rest of a scene that was cut dies in this time, as its pictures do. In s. */
const SOON = 0.15
/** Faster would be a click. */
const AT_ONCE = 0.03
/** More than this at a time is noise. */
const MOST_VOICES = 6
/** The same sound again within this time is one sound, in ms. */
const SAME = 55
/** A sound that comes later than this does not belong to what is seen any more, in ms. */
const LATE = 250
/** The device rests after so long without a sound: a table where nothing moves costs nothing. */
const REST = 8000
const RETRY = 30_000
/** Who tries a sound waits this long for its file, in ms. */
const SAMPLE = 4000
const KEPT = 80
/** The loudest volume of the settings makes the files this much louder. */
const FULL = 1.8
/** Two copies of the bed, half a round apart, one at each side: the hall is wide. */
const SIDES = [-0.6, 0.6]

const isHidden = () => document.visibilityState === 'hidden'
/** Half of the way sounds half as loud. */
const gainOf = (volume: number) => FULL * (volume / 100) ** 2

interface Voice {
  source: AudioBufferSourceNode
  gain: GainNode
  /** It ends with the scene that it belongs to. */
  isOfScene: boolean
}

type File = keyof typeof FILES | 'pack'

const isOfGame = (sound: string): sound is SoundName => Object.hasOwn(SOUNDS, sound)

class Sounds {
  private context: AudioContext | null = null
  private out: GainNode | null = null
  private effects: GainNode | null = null
  private hall: GainNode | null = null
  private bed: AudioBufferSourceNode[] = []

  private data = new Map<File, ArrayBuffer>()
  private clips = new Map<File, AudioBuffer>()
  private loading = new Set<File>()
  private failedAt = new Map<File, number>()

  private waiting = new Map<ReturnType<typeof setTimeout>, Cue>()
  private voices = new Set<Voice>()
  private lastAt = new Map<Cue['sound'], number>()
  private rest: ReturnType<typeof setTimeout> | undefined
  /** Tables on screen. Without one there is nothing to hear. */
  private tables = 0
  /** The sounds of the expansion that is played here, beside those of every game. */
  private pack: SoundPack | null = null
  /** The game can be played, so its sounds may come now. */
  private isReady = false

  private list: readonly Heard[] = []
  private lastId = 0
  private listeners = new Set<() => void>()

  // ---- What was asked for: for the page for developers ----

  subscribe = (notify: () => void) => {
    this.listeners.add(notify)
    return () => void this.listeners.delete(notify)
  }
  getHeard = () => this.list
  get canPlay() {
    return typeof AudioContext !== 'undefined' && !this.isBroken
  }
  /** There is Web Audio, and it could not start: no sound device, for example. */
  private isBroken = false

  private note(sound: Cue['sound'], outcome: Outcome) {
    const heard = { id: ++this.lastId, sound, outcome, at: performance.now() }
    this.list = [...this.list, heard].slice(-KEPT)
    this.listeners.forEach(notify => notify())
    window.dispatchEvent(new CustomEvent(SOUND_EVENT, { detail: heard }))
  }

  /** Hears what goes to the speakers. Returns its loudest value since the last call, from 0 to 1. */
  listen(): (() => number) | null {
    const { context, out } = this
    if (!context || !out) return null
    const ear = context.createAnalyser()
    ear.fftSize = 32768
    out.connect(ear)
    const wave = new Float32Array(ear.fftSize)
    return () => {
      ear.getFloatTimeDomainData(wave)
      return wave.reduce((most, value) => Math.max(most, Math.abs(value)), 0)
    }
  }

  // ---- The table comes and goes ----

  /** A table is on screen. Returns the function for when it leaves. */
  open(pack: SoundPack | null = null): () => void {
    this.tables++
    if (pack && pack.url !== this.pack?.url) {
      this.data.delete('pack')
      this.clips.delete('pack')
    }
    this.pack = pack
    if (this.tables === 1) {
      // A tap ends with these. `pointerdown` allows no sound on a phone.
      for (const type of ['pointerup', 'click', 'keydown'] as const)
        window.addEventListener(type, this.unlock, { capture: true, passive: true })
      document.addEventListener('visibilitychange', this.look)
      this.stopFollowing = subscribeToSound(this.update)
      if (navigator.userActivation?.hasBeenActive) this.unlock()
    }
    return () => {
      this.tables--
      if (this.tables > 0) return
      for (const type of ['pointerup', 'click', 'keydown'] as const)
        window.removeEventListener(type, this.unlock, { capture: true })
      document.removeEventListener('visibilitychange', this.look)
      this.stopFollowing()
      this.isReady = false
      this.clear()
      this.update()
    }
  }
  private stopFollowing: () => void = () => undefined

  /** The game can be played: what it needs is here, and its sounds may be fetched. */
  ready() {
    this.isReady = true
    this.update()
  }

  /** The player did something, and from now on the browser allows sound. */
  private unlock = () => {
    const { effects, hall, turn } = getSoundSettings()
    if (!this.canPlay || !(effects || hall || turn) || isHidden()) return
    if (!this.context) this.build()
    else if (this.context.state !== 'running' && (this.bed.length > 0 || !this.isResting))
      this.context.resume().catch(() => undefined)
    this.update()
  }
  /** It was put to sleep here, and wakes up with the next sound. */
  private isResting = false

  private build() {
    try {
      const context = new AudioContext({ latencyHint: 'interactive' })
      this.context = context
      this.out = context.createGain()
      this.out.connect(context.destination)
      // Only when much comes together: then it is not louder, and never breaks.
      const limit = context.createDynamicsCompressor()
      limit.threshold.value = -8
      limit.ratio.value = 12
      limit.attack.value = 0.002
      limit.release.value = 0.12
      // A browser makes louder what it compresses. This takes that back.
      const trim = context.createGain()
      trim.gain.value = 0.6
      limit.connect(trim).connect(this.out)
      this.effects = context.createGain()
      this.effects.connect(limit)
      this.hall = context.createGain()
      this.hall.connect(this.out)
      const { effectsVolume, hallVolume } = getSoundSettings()
      this.effects.gain.value = gainOf(effectsVolume)
      this.hall.gain.value = gainOf(hallVolume)
      this.restLater()
    } catch {
      // The game goes on in silence.
      this.context = null
      this.isBroken = true
    }
  }

  private look = () => {
    if (isHidden()) {
      this.stopScene(AT_ONCE)
      this.voices.forEach(voice => this.end(voice, AT_ONCE))
    }
    this.update()
  }

  /** Brings everything in line with the settings, the tab and the table. */
  private update = () => {
    const { effects, effectsVolume, hall, hallVolume, turn } = getSoundSettings()
    const isHere = this.tables > 0 && this.isReady && this.canPlay
    if (!effects) this.stopScene(AT_ONCE)
    // The tap that turned a sound on is one that allows it.
    if (isHere && !this.context && (effects || turn || hall) && navigator.userActivation?.isActive)
      this.build()
    if (isHere && (effects || turn)) this.load('effects')
    if (isHere && effects && this.pack) this.load('pack')
    if (isHere && hall) this.load('hall')
    const { context } = this
    if (!context) return
    const soon = context.currentTime
    this.effects?.gain.setTargetAtTime(gainOf(effectsVolume), soon, 0.03)
    this.hall?.gain.setTargetAtTime(gainOf(hallVolume), soon, 0.05)
    if (isHere && hall && !isHidden()) this.startBed()
    else this.stopBed()
  }

  // ---- Files ----

  private fileOf = (sound: string): File => (isOfGame(sound) ? 'effects' : 'pack')

  private load(file: File) {
    if (this.clips.has(file) || this.loading.has(file)) return
    if (performance.now() - (this.failedAt.get(file) ?? -RETRY) < RETRY) return
    this.loading.add(file)
    void this.fetch(file)
      .catch(() => void this.failedAt.set(file, performance.now()))
      .finally(() => {
        this.loading.delete(file)
        if (this.clips.has(file)) this.update()
      })
  }

  private async fetch(file: File) {
    if (!this.data.has(file)) {
      const url = file === 'pack' ? this.pack?.url : FILES[file]
      if (!url) return
      const answer = await fetch(url, { priority: 'low' })
      if (!answer.ok) throw new Error(`HTTP ${answer.status}`)
      this.data.set(file, await answer.arrayBuffer())
    }
    // Only a context can read it, and there is none before the first tap: `unlock` comes back here.
    const data = this.data.get(file)
    if (!this.context || !data) return
    // It takes the bytes away. A second table finds the finished sound.
    this.data.delete(file)
    this.clips.set(file, await this.context.decodeAudioData(data))
  }

  // ---- Sounds of a move ----

  /** The sounds of the move that begins now. What is left of the last one makes room. */
  perform(cues: Cue[]) {
    this.hurry()
    if (!getSoundSettings().effects) return cues.forEach(({ sound }) => this.note(sound, 'off'))
    for (const cue of cues) {
      const timer = setTimeout(() => {
        this.waiting.delete(timer)
        this.play(cue, true)
      }, cue.at)
      this.waiting.set(timer, cue)
    }
  }

  /** The scene ends in a moment, because of a tap or of the next move. */
  hurry() {
    this.stopScene(SOON)
  }

  /** The scene is gone. */
  clear() {
    this.stopScene(AT_ONCE)
  }

  private stopScene(within: number) {
    for (const [timer, { sound }] of this.waiting) {
      clearTimeout(timer)
      this.note(sound, 'cut')
    }
    this.waiting.clear()
    for (const voice of this.voices) if (voice.isOfScene) this.end(voice, within)
  }

  private end(voice: Voice, within: number) {
    const { context } = this
    if (!context) return
    const { gain, source } = voice
    const now = context.currentTime
    this.voices.delete(voice)
    gain.gain.cancelScheduledValues(now)
    gain.gain.setValueAtTime(gain.gain.value, now)
    gain.gain.linearRampToValueAtTime(0, now + within)
    source.stop(now + within)
  }

  // ---- One sound ----

  /** Something that is no scene: my turn, the clock, a message. A tap does not end it. */
  signal(sound: 'turn' | 'time' | 'message') {
    this.play({ sound, at: 0 }, false)
  }

  /** For the settings, and for the page that plays each one: the player asks for it right now. */
  sample(sound: Cue['sound']) {
    if (!this.canPlay) return this.note(sound, 'no_audio')
    if (!this.context) this.build()
    const file = this.fileOf(sound)
    this.load(file)
    const asked = performance.now()
    const start = () => {
      if (this.clips.has(file)) this.play({ sound, at: 0 }, false, true)
      else if (performance.now() - asked > SAMPLE) this.note(sound, 'loading')
      else setTimeout(start, 50)
    }
    start()
  }

  private whyNot(sound: Cue['sound'], isSample: boolean): Outcome | null {
    const { effects, turn } = getSoundSettings()
    if (!isSample && (sound === 'turn' ? !turn : !effects)) return 'off'
    if (isHidden() && sound !== 'turn') return 'hidden'
    if (!this.canPlay) return 'no_audio'
    if (!this.context) return 'blocked'
    if (!this.clips.has(this.fileOf(sound))) return 'loading'
    const isSame = performance.now() - (this.lastAt.get(sound) ?? -SAME) < SAME
    return isSame || this.voices.size >= MOST_VOICES ? 'crowded' : null
  }

  private play(cue: Cue, isOfScene: boolean, isSample = false) {
    const { sound } = cue
    const why = this.whyNot(sound, isSample)
    if (why || !this.context) {
      // The file may have failed before.
      if (why === 'loading') this.update()
      return this.note(sound, why ?? 'blocked')
    }
    this.lastAt.set(sound, performance.now())
    if (this.context.state === 'running') return this.start(cue, isOfScene)
    const asked = performance.now()
    const wasHidden = isHidden()
    this.context.resume().then(
      () => {
        const isLate = performance.now() - asked > LATE || (isHidden() && !wasHidden)
        if (isLate) this.note(sound, 'late')
        else this.start(cue, isOfScene)
      },
      () => this.note(sound, 'blocked')
    )
  }

  private start({ sound, strength = 1, rate = 1 }: Cue, isOfScene: boolean) {
    const { context, effects } = this
    const clip = this.clips.get(this.fileOf(sound))
    if (!context || !effects || !clip) return
    const place = isOfGame(sound) ? SOUNDS[sound] : this.pack?.sounds[sound]
    if (!place) return
    const { start, seconds } = place
    const source = context.createBufferSource()
    source.buffer = clip
    source.playbackRate.value = rate
    const gain = context.createGain()
    gain.gain.value = strength
    source.connect(gain).connect(effects)
    const voice = { source, gain, isOfScene }
    this.voices.add(voice)
    source.onended = () => {
      this.voices.delete(voice)
      gain.disconnect()
      this.restLater()
    }
    // A little of the silence after it: some browsers put a moment of silence before an MP3.
    source.start(0, start, seconds + 0.05)
    this.isResting = false
    clearTimeout(this.rest)
    this.note(sound, 'played')
  }

  private restLater() {
    clearTimeout(this.rest)
    this.rest = setTimeout(() => {
      if (this.voices.size > 0 || this.bed.length > 0 || !this.context) return
      this.isResting = true
      this.context.suspend().catch(() => undefined)
    }, REST)
  }

  // ---- The bed of the hall ----

  private bedGain: GainNode | null = null

  private startBed() {
    const { context, hall } = this
    const clip = this.clips.get('hall')
    if (!context || !hall || !clip || this.bed.length > 0) return
    clearTimeout(this.rest)
    this.isResting = false
    if (context.state !== 'running') context.resume().catch(() => undefined)
    const fade = context.createGain()
    fade.gain.setValueAtTime(0, context.currentTime)
    fade.gain.linearRampToValueAtTime(Math.SQRT1_2, context.currentTime + 2)
    fade.connect(hall)
    this.bedGain = fade
    this.bed = SIDES.map((side, index) => {
      const source = context.createBufferSource()
      source.buffer = clip
      source.loop = true
      source.loopStart = HALL.start
      source.loopEnd = HALL.start + HALL.seconds
      const pan = context.createStereoPanner()
      pan.pan.value = side
      source.connect(pan).connect(fade)
      source.start(0, HALL.start + (index * HALL.seconds) / SIDES.length)
      return source
    })
  }

  private stopBed() {
    const { context, bed, bedGain } = this
    if (!context || bed.length === 0) return
    const now = context.currentTime
    const within = isHidden() ? AT_ONCE : 0.4
    bedGain?.gain.cancelScheduledValues(now)
    bedGain?.gain.setValueAtTime(bedGain.gain.value, now)
    bedGain?.gain.linearRampToValueAtTime(0, now + within)
    bed.forEach(source => source.stop(now + within))
    this.bed = []
    this.restLater()
  }

  get isBedPlaying() {
    return this.bed.length > 0 && this.context?.state === 'running'
  }
}

export const sounds = new Sounds()
