/** How the player wants to see the board. The e2e fixtures set it too. */
export const BOARD_VIEW_KEY = 'board-view'
/** What the last measurement of this device said: features/board3d/level.ts. */
export const BOARD_VIEW_MEASURED_KEY = 'board-view.measured'
/** With any value: a level goes on however slowly it draws. For the tests and for taking pictures. */
export const BOARD_VIEW_PATIENT_KEY = 'board-view.patient'
export const BOARD_VIEWS = ['auto', 'high', 'medium', 'low', 'flat'] as const
export type BoardView = (typeof BOARD_VIEWS)[number]
