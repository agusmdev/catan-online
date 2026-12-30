import { Scene } from '@/components/Scene'
import type { SceneName } from '@/lib/scenes'
import { cn } from '@/lib/utils'

const WIDTH = {
  /** Lists and boards. */
  wide: 'max-w-6xl',
  /** Reading and forms. */
  read: 'max-w-2xl short:max-w-4xl',
}

interface PageProps {
  /** Where in the hall this page is: one place for each page. */
  scene: SceneName
  title: React.ReactNode
  lead?: React.ReactNode
  /** Beside the title: an avatar, a badge. */
  mark?: React.ReactNode
  width?: keyof typeof WIDTH
  /** Which part of the picture stays when it is cut: `object-left`, `object-[70%_40%]`. */
  crop?: string
  titleRef?: React.Ref<HTMLHeadingElement>
  /**
   * From 768 px, the content begins this much higher, before the picture: for what stands in the
   * hall, behind the edge of the table. The title then goes to the top.
   */
  standing?: string
  'aria-busy'?: boolean
  children: React.ReactNode
}

/**
 * The frame of every page outside the game. Up there is a place in the hall, with the title in its
 * shade; down here is the table, and what the page is about lies on it.
 */
export function Page({
  scene,
  title,
  lead,
  mark,
  width = 'wide',
  crop,
  titleRef,
  standing,
  children,
  ...props
}: PageProps) {
  const column = cn('relative mx-auto w-full px-3 sm:px-4 lg:px-6', WIDTH[width])
  return (
    <div {...props}>
      <div
        className={cn(
          'surface-hall relative flex min-h-[13.5rem] items-end overflow-clip pt-20 md:min-h-[19rem] lg:min-h-[22rem] short:min-h-0 short:pt-18',
          standing && 'md:items-start md:pt-24 lg:min-h-[25rem] short:min-h-56'
        )}
      >
        <div aria-hidden className="absolute inset-0">
          <Scene name={scene} first className={crop} />
        </div>
        <div
          aria-hidden
          className={cn('absolute inset-0', standing ? 'shade md:shade-top' : 'shade')}
        />
        <div className={cn(column, 'pb-4 md:pb-6 short:pb-3')}>
          <div className="flex min-w-0 flex-wrap items-center gap-x-4 gap-y-2">
            {mark}
            {/* A long word fits a phone also with large text. */}
            <h1
              ref={titleRef}
              tabIndex={titleRef ? -1 : undefined}
              className="min-w-0 text-[length:min(var(--text-3xl),15vw)] leading-tight break-words outline-none md:text-4xl short:text-2xl"
            >
              {title}
            </h1>
          </div>
          {lead && <p className="mt-1 max-w-[60ch] text-pretty">{lead}</p>}
        </div>
      </div>
      <div aria-hidden className="table-edge relative" />
      <div className={cn(column, 'pt-5 pb-12 md:pt-7 short:pt-3 short:pb-4', standing)}>
        {children}
      </div>
    </div>
  )
}
