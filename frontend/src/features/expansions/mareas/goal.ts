import type { MareasView, Seat } from '@/lib/engine/contract'

export const flagsOf = ({ flags }: MareasView, seat: Seat) => flags[seat]
