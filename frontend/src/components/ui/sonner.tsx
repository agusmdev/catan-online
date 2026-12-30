import { InfoIcon, LoaderCircleIcon, OctagonXIcon } from 'lucide-react'
import { Toaster as Sonner, type ToasterProps } from 'sonner'
import { Icon } from '@/components/Icon'
import { t } from '@/i18n/es'

// Sonner's own sheet is not in a cascade layer, so these classes need "!".
const classNames = {
  toast:
    // Its own movement takes 400 ms.
    'duration-ui! *:duration-quick! surface-vellum font-sans! text-base! gap-3! items-start! rounded-md! border-line-strong! shadow-float! bg-background! text-foreground!',
  title: 'font-bold! leading-snug!',
  description: 'text-sm! text-muted-foreground!',
  icon: 'mt-0.5! size-5!',
  success: '[&_[data-icon]]:text-success',
  info: '[&_[data-icon]]:text-info',
  warning: '[&_[data-icon]]:text-gold-ink',
  error: '[&_[data-icon]]:text-link',
}

function Toaster(props: ToasterProps) {
  return (
    <Sonner
      position="top-center"
      offset={80}
      mobileOffset={{ top: 80 }}
      className="toaster z-toast!"
      containerAriaLabel={t.common.notifications}
      toastOptions={{ classNames }}
      icons={{
        success: <Icon name="ready" />,
        info: <InfoIcon className="size-5" />,
        warning: <Icon name="warning" />,
        error: <OctagonXIcon className="size-5" />,
        loading: <LoaderCircleIcon className="size-5 animate-spin" />,
      }}
      {...props}
    />
  )
}

export { Toaster }
