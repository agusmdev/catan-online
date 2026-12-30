import { Link } from '@tanstack/react-router'
import { Gate } from '@/components/Gate'
import { PaintedIcon } from '@/components/PaintedPicture'
import { buttonVariants } from '@/components/ui/button'
import { t } from '@/i18n/es'

export function NotFound() {
  return (
    <Gate>
      <div className="px-4 py-8 text-center sm:px-6">
        <PaintedIcon name="road-length" className="size-12" />
        <h1 className="mt-2 text-3xl">{t.errors.notFound.title}</h1>
        <p className="mt-2 text-muted-foreground">{t.errors.notFound.description}</p>
        <Link to="/" className={buttonVariants({ className: 'mt-6' })}>
          {t.errors.notFound.backHome}
        </Link>
      </div>
    </Gate>
  )
}
