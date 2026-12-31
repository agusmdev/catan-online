/**
 * Every text a player reads, in neutral Latin American Spanish with "tú".
 *
 *   import { t } from '@/i18n/es'
 *   <h1>{t.auth.login.title}</h1>
 *   <p>{t.account.signedInAs(name)}</p>
 *
 * Each area has its own file in ./es/, already listed here. Add a text to the
 * file of its area; only a new area changes this file. How to write one: frontend/AGENTS.md, "Texts".
 *
 * This folder is pure data: no React, no settings, no '@/' imports. The e2e
 * specs import it too. The app's name is a setting, so a text that needs it
 * takes it as a value: `(appName: string) => …`.
 */
import { account } from './es/account'
import { aloud } from './es/aloud'
import { auth } from './es/auth'
import { board } from './es/board'
import { caravanas } from './es/caravanas'
import { chat } from './es/chat'
import { common } from './es/common'
import { connection } from './es/connection'
import { design } from './es/design'
import { dev } from './es/dev'
import { end } from './es/end'
import { errors } from './es/errors'
import { friends } from './es/friends'
import { game } from './es/game'
import { hand } from './es/hand'
import { history } from './es/history'
import { home } from './es/home'
import { mareas } from './es/mareas'
import { wallsNames } from './es/murallas'
import { matchmaking } from './es/matchmaking'
import { moderation } from './es/moderation'
import { phrases } from './es/phrases'
import { placing } from './es/placing'
import { ranking } from './es/ranking'
import { robber } from './es/robber'
import { room } from './es/room'
import { sound } from './es/sound'
import { spectator } from './es/spectator'
import { status } from './es/status'
import { trade } from './es/trade'
import { tutorial } from './es/tutorial'
import { voyages } from './es/voyages'
import { createTerms, termWords, type TermWords } from './terms'

/** The whole catalogue for a set of words. The app uses `t`; the tests swap a word. */
export function createCatalogue(words: TermWords) {
  const terms = createTerms(words)
  return {
    terms,
    account,
    aloud: aloud(terms),
    auth,
    board: board(terms),
    caravanas: caravanas(terms),
    chat,
    common,
    connection,
    design: design(terms),
    dev,
    end: end(terms),
    errors,
    friends: friends(terms),
    game: game(terms),
    hand: hand(terms),
    history: history(terms),
    home: home(terms),
    mareas: mareas(terms),
    murallas: wallsNames(terms),
    matchmaking: matchmaking(terms),
    moderation: moderation(terms),
    phrases: phrases(terms),
    placing: placing(terms),
    ranking: ranking(terms),
    robber: robber(terms),
    room: room(terms),
    sound: sound(terms),
    spectator: spectator(terms),
    status: status(terms),
    trade: trade(terms),
    tutorial: tutorial(terms),
    voyages: voyages(terms),
  }
}

export const t = createCatalogue(termWords)

/** Parts of the catalogue that only some pages need. Each is a file that comes when it is asked for. */
export const later = {
  murallas: async () => (await import('@/features/expansions/murallas/texts')).words,
  murallasSounds: async () => (await import('./es/murallas-sounds')).murallasSounds(t.terms),
}
