import { useId } from 'react'
import { CheckIcon, CopyIcon, Share2Icon } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { useCopy } from '@/hooks/useCopy'
import { t } from '@/i18n/es'
import { inviteMessage, invitePath, showCode } from './code'

const text = t.room.invite

/** The link and the code. Everything here is one tap, or can be read aloud. */
export function Invite({
  code,
  isFull,
  friends,
}: {
  code: string
  isFull: boolean
  /** The way to invite the friends in the player's list. */
  friends: React.ReactNode
}) {
  const id = useId()
  const url = new URL(invitePath(code), window.location.origin).href
  const { copied, cannotCopy, copy } = useCopy<'code' | 'link'>()
  const canShare = typeof navigator.share === 'function'

  // Closing the sheet without sending is an error for the browser, and nothing for the player.
  const share = () => void navigator.share(inviteMessage(url)).catch(() => undefined)

  return (
    <Card className="p-4 sm:p-5">
      <h2 className="text-2xl">{text.title}</h2>
      <p className="mt-1 text-muted-foreground">{isFull ? text.full : text.text}</p>

      <div className="mt-3 flex flex-wrap items-end justify-between gap-x-6 gap-y-3">
        <div className="flex max-w-full flex-wrap items-end gap-1">
          <div className="min-w-0">
            <p className="text-sm text-muted-foreground">{text.code}</p>
            <p className="text-3xl leading-11 font-bold tracking-wider select-all">
              <span aria-hidden>{showCode(code)}</span>
              <span className="sr-only">{text.spelled(code)}</span>
            </p>
          </div>
          <Button
            variant="ghost"
            size="icon"
            aria-label={text.copyCode}
            onClick={() => void copy('code', code)}
          >
            {copied === 'code' ? (
              <CheckIcon aria-hidden className="text-success" />
            ) : (
              <CopyIcon aria-hidden />
            )}
          </Button>
        </div>
        <div className="flex grow flex-wrap gap-2 *:grow sm:grow-0 lg:grow">
          {canShare && (
            <Button variant="secondary" onClick={share}>
              <Share2Icon aria-hidden />
              {text.share}
            </Button>
          )}
          <Button variant="secondary" onClick={() => void copy('link', url)}>
            {copied === 'link' ? <CheckIcon aria-hidden /> : <CopyIcon aria-hidden />}
            {copied === 'link' ? text.copied : text.copyLink}
          </Button>
        </div>
      </div>
      {cannotCopy && (
        <div className="mt-3">
          <label htmlFor={id} className="text-sm">
            {text.copyFailed}
          </label>
          <Input
            id={id}
            readOnly
            value={url}
            onFocus={event => event.currentTarget.select()}
            className="mt-1"
          />
        </div>
      )}
      <div className="mt-4 border-t border-line pt-4">{friends}</div>
      <p role="status" className="sr-only">
        {copied && text.copied}
      </p>
    </Card>
  )
}
