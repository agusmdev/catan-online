import { use, type ReactNode } from 'react'
import type { ExpansionType } from './parts'
import { isLoaded, loadExpansion } from './registry'

/** Shows its children when the parts of the expansion are here. Without one it does nothing. */
export function WithExpansion({
  type,
  children,
}: {
  type: ExpansionType | undefined
  children: ReactNode
}) {
  if (type && !isLoaded(type)) use(loadExpansion(type))
  return children
}
