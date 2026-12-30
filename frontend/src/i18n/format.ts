/** Latin American Spanish: the same rules on the server and in every browser. */
const LOCALE = 'es-419'

const pluralRules = new Intl.PluralRules(LOCALE)
const numberFormat = new Intl.NumberFormat(LOCALE)
const dayFormat = new Intl.DateTimeFormat(LOCALE, { day: 'numeric', month: 'long' })
const monthFormat = new Intl.DateTimeFormat(LOCALE, { month: 'long', year: 'numeric' })
const dayAndTimeFormat = new Intl.DateTimeFormat(LOCALE, {
  day: 'numeric',
  month: 'long',
  hour: 'numeric',
  minute: '2-digit',
})
const andList = new Intl.ListFormat(LOCALE, { type: 'conjunction' })
const orList = new Intl.ListFormat(LOCALE, { type: 'disjunction' })

export interface PluralForms {
  one: string
  other: string
}

/** 12500 -> "12,500" */
export const number = (value: number) => numberFormat.format(value)

/** An ISO date -> "27 de diciembre", in the player's time zone. */
export const day = (iso: string) => dayFormat.format(new Date(iso))

/** An ISO date -> "27 de diciembre, 9:40 p. m.", in the player's time zone. */
export const dayAndTime = (iso: string) => dayAndTimeFormat.format(new Date(iso))

/** An ISO date -> "diciembre de 2026", in the player's time zone. */
export const month = (iso: string) => monthFormat.format(new Date(iso))

/** The form that goes with `count`, without the number: plural(1, …) -> "Falta", plural(3, …) -> "Faltan". */
export const plural = (count: number, forms: PluralForms) =>
  pluralRules.select(count) === 'one' ? forms.one : forms.other

/** The number and its form: count(3, { one: 'turno', other: 'turnos' }) -> "3 turnos". */
export const count = (value: number, forms: PluralForms) =>
  `${number(value)} ${plural(value, forms)}`

/** "1.er lugar", "2.º lugar", "3.er lugar": before a masculine noun the first and the third are short. */
export const placeNumber = (place: number) =>
  `${number(place)}.${[1, 3].includes(place % 10) && place % 100 !== 11 ? 'er' : 'º'} lugar`

/** "a, b y c" ("e" before an i sound). */
export const listAnd = (items: string[]) => andList.format(items)

/** "a, b o c" ("u" before an o sound). */
export const listOr = (items: string[]) => orList.format(items)

/** First letter in upper case, for the start of a sentence, a title or a label. */
export const capitalize = (text: string) => text.charAt(0).toLocaleUpperCase(LOCALE) + text.slice(1)
