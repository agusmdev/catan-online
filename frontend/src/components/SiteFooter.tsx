import { t } from '@/i18n/es'
import { getConfig } from '@/lib/config'
import { cn } from '@/lib/utils'

const link = 'focus-ring flex min-h-touch items-center text-link underline'

/** The source of the running version, which the AGPL asks to offer, and the notices of others. */
export function SiteFooter({ className }: { className?: string }) {
  return (
    <footer className={cn('flex flex-wrap gap-x-6 text-sm', className)}>
      <a href={getConfig().sourceUrl} className={link}>
        {t.common.footer.source}
      </a>
      <a href="/licenses.txt" className={link}>
        {t.common.footer.licenses}
      </a>
    </footer>
  )
}
