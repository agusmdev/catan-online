import { Link } from '@tanstack/react-router'
import { Button, buttonVariants } from '@/components/ui/button'
import { Sheet, SheetContent } from '@/components/ui/sheet'
import { useAuth } from '@/contexts/AuthContext'
import { useGuestStart } from '@/features/auth/useGuestStart'
import { t } from '@/i18n/es'

interface EndingProps {
  title: string
  text: string
  remember: string
  tips: string[]
  open: boolean
  onOpenChange: (open: boolean) => void
  onAgain: () => void
}

/** The lesson is over: what to keep in mind, and the way to a real game. */
export function Ending({ title, text, remember, tips, open, onOpenChange, onAgain }: EndingProps) {
  const { isAuthenticated } = useAuth()
  const { start, isLoading } = useGuestStart('/home?nuevo=true')
  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent
        title={title}
        description={text}
        footer={
          <>
            <Button variant="secondary" onClick={onAgain}>
              {t.tutorial.again}
            </Button>
            {isAuthenticated ? (
              <Link to="/home" className={buttonVariants()}>
                {t.tutorial.home}
              </Link>
            ) : (
              <Button loading={isLoading} onClick={() => void start({})}>
                {t.home.landing.playAsGuest}
              </Button>
            )}
          </>
        }
      >
        <h3 className="mt-2 font-bold">{remember}</h3>
        <ul className="mt-1 list-disc space-y-1.5 pl-5">
          {tips.map(tip => (
            <li key={tip}>{tip}</li>
          ))}
        </ul>
      </SheetContent>
    </Sheet>
  )
}
