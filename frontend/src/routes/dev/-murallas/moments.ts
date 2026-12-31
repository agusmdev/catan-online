/** Apart from the cases: the address of the page is read before its code is here. */
export const MOMENTS = [
  'contrato',
  'turno',
  'ruina',
  'primera',
  'saqueo',
  'retirada',
  'ahuyentar',
  'descartar',
  'espera',
  'mirar',
] as const
export type Moment = (typeof MOMENTS)[number]
