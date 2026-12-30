import { sceneSet, type SceneName } from '@/lib/scenes'
import { cn } from '@/lib/utils'

interface SceneProps {
  name: SceneName
  /** Another picture where the words stand under it: where the variant `beside` is off. */
  tall?: SceneName
  /** What a screen reader says. Leave it out for a picture that is only the place. */
  alt?: string
  /** The width it takes, for the browser's choice of file. */
  sizes?: string
  /** The largest thing on the first screen. */
  first?: boolean
  className?: string
}

/**
 * A place in the hall, by day and by night. Both pictures are in the page and the browser fetches
 * only the one that shows: a lazy picture that is not displayed is never loaded. Until it is here
 * there is dark wood, so text on it is readable from the first moment.
 */
export function Scene({
  name,
  tall,
  alt = '',
  sizes = '100vw',
  first = false,
  className,
}: SceneProps) {
  return (['day', 'night'] as const).map(mode => (
    <picture key={mode} className={mode === 'day' ? 'only-day' : 'only-night'}>
      {tall && (
        <source
          media="(min-width: 64rem), (orientation: landscape) and (max-height: 500px)"
          srcSet={sceneSet(name, mode)}
          sizes={sizes}
        />
      )}
      <img
        srcSet={sceneSet(tall ?? name, mode)}
        sizes={sizes}
        alt={alt}
        loading="lazy"
        decoding="async"
        fetchPriority={first ? 'high' : 'auto'}
        draggable={false}
        className={cn('size-full object-cover', className)}
      />
    </picture>
  ))
}
