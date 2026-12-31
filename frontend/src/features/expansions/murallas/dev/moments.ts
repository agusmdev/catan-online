/** Apart from the examples: the address of the page is read before they are here. */
export const MOMENTS = [
  'turno',
  'ventajas',
  'pobre',
  'tranquila',
  'llena',
  'seis',
  'espera',
  'tarde',
  'oferta',
  'descartar',
  'ladron',
  'final',
  'mirar',
] as const
export type Moment = (typeof MOMENTS)[number]
