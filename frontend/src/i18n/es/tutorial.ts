import { number } from '../format'
import type { Terms } from '../terms'

/**
 * The ways into the tutorial and its buttons. The lesson itself is in tutorial-lesson.ts, which only
 * the tutorial loads: whatever is here is part of the first load of every page.
 */
export const tutorial = (_terms: Terms) => ({
  title: 'Aprende a jugar',
  /** The landing page and the home page. */
  enter: 'Aprende a jugar en cinco minutos',
  firstTime: '¿Primera vez?',
  loading: 'Preparando el tablero…',
  failed: 'No cargaron las reglas del juego',
  failedHint: 'Revisa tu conexión e intenta de nuevo.',
  step: (step: number, of: number) => `Paso ${number(step)} de ${number(of)}`,
  back: 'Volver al paso anterior',
  next: 'Siguiente',
  skip: 'Saltar',
  skipNamed: 'Saltar este paso',
  leave: 'Salir del tutorial',
  again: 'Repetir',
  home: 'Ir al inicio',
})
