/** What the player wants to hear, kept in this browser. The e2e specs read and set it too. */
export const SOUND_KEY = 'sound'

export interface SoundSettings {
  /** What happens on the table. */
  effects: boolean
  /** From 0 to 100. */
  effectsVolume: number
  /** The fire and the sea, all the time. */
  hall: boolean
  hallVolume: number
  /** A sound when the game waits for the player, also from a tab that is not in view. */
  turn: boolean
}

export const FIRST_SOUND: SoundSettings = {
  effects: true,
  effectsVolume: 60,
  hall: false,
  hallVolume: 50,
  turn: false,
}
