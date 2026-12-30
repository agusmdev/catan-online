import type { ReactNode } from 'react'
import { Crest } from '@/components/Crest'
import type { EndPlayer } from './players'

interface SeatTableProps {
  /** Names the table for a screen reader. */
  caption: string
  /** The title of the first column. */
  head: string
  players: EndPlayer[]
  /** `values` has one item for each player. */
  rows: { key: string | number; label: ReactNode; values: ReactNode[]; strong?: boolean }[]
}

/** A table with a column for each player. With large text it scrolls by itself. */
export function SeatTable({ caption, head, players, rows }: SeatTableProps) {
  return (
    <div className="relative overflow-x-auto">
      <table className="w-full border-collapse text-sm">
        <caption className="sr-only">{caption}</caption>
        <thead>
          <tr className="border-b border-line-strong align-bottom">
            <th scope="col" className="py-2 pr-2 text-left font-normal text-muted-foreground">
              {head}
            </th>
            {players.map(({ seat, colour, name }) => (
              <th key={seat} scope="col" className="min-w-11 px-0.5 py-2 font-bold sm:px-1">
                <Crest colour={colour} seal className="mx-auto h-6" />
                {/* The whole name is in the list of players. */}
                <span className="mx-auto block max-w-11 truncate text-xs sm:max-w-24">{name}</span>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map(({ key, label, values, strong }) => (
            <tr key={key} className={strong ? 'font-bold' : 'border-b border-line'}>
              <th scope="row" className="py-2 pr-2 text-left font-[inherit]">
                {label}
              </th>
              {values.map((value, index) => (
                <td key={players[index].seat} className="px-0.5 py-2 text-center text-base sm:px-1">
                  {value}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
