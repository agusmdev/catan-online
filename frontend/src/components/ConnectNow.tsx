import { Button } from '@/components/ui/button'
import { t } from '@/i18n/es'
import { connectNow, useSocket } from '@/lib/socket/hooks'

/** Beside the note of a lost connection. It blocks while a try is on its way. */
export function ConnectNow({ className }: { className?: string }) {
  const isTrying = useSocket(({ link }) => link.at === 'connecting' || link.at === 'greeting')
  return (
    <Button
      size="sm"
      variant="secondary"
      className={className}
      loading={isTrying}
      onClick={connectNow}
    >
      {t.connection.connectNow}
    </Button>
  )
}
