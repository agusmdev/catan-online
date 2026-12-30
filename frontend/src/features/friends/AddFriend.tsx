import { useId, useState } from 'react'
import { CheckIcon, CopyIcon } from 'lucide-react'
import { ConfirmDialog } from '@/components/ConfirmDialog'
import { LoadError } from '@/components/LoadError'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Skeleton } from '@/components/ui/skeleton'
import { useCopy } from '@/hooks/useCopy'
import { useAskFriend, useFriendCode, useRenewFriendCode } from '@/hooks/useFriends'
import { t } from '@/i18n/es'
import { isWholeCode, showCode } from './code'

/** Ask somebody by the code that they gave. */
export function AddFriendForm() {
  const text = t.friends.add
  const id = useId()
  const ask = useAskFriend()
  const [code, setCode] = useState('')
  const [isWrong, setIsWrong] = useState(false)

  const submit = (event: React.FormEvent) => {
    event.preventDefault()
    if (!isWholeCode(code)) return setIsWrong(true)
    ask.mutate({ code }, { onSuccess: () => setCode('') })
  }

  return (
    <form noValidate onSubmit={submit}>
      <label htmlFor={id} className="text-sm font-bold">
        {text.label}
      </label>
      <Input
        id={id}
        value={code}
        maxLength={40}
        onChange={event => {
          setCode(event.currentTarget.value)
          setIsWrong(false)
        }}
        aria-invalid={isWrong || undefined}
        aria-describedby={`${id}-hint`}
        autoComplete="off"
        autoCapitalize="characters"
        spellCheck={false}
        className="mt-1 tracking-wider uppercase"
      />
      <p
        id={`${id}-hint`}
        role={isWrong ? 'alert' : undefined}
        className={isWrong ? 'mt-1 text-sm text-link' : 'mt-1 text-sm text-muted-foreground'}
      >
        {isWrong ? text.incomplete : text.hint}
      </p>
      <Button type="submit" className="mt-3 w-full" loading={ask.isPending}>
        {text.action}
      </Button>
    </form>
  )
}

/** The code that the player gives to others. */
export function OwnCode() {
  const text = t.friends.code
  const { data, error, refetch } = useFriendCode()
  const renew = useRenewFriendCode()
  const { copied, cannotCopy, copy } = useCopy<'code'>()
  const code = data?.code
  if (!code) {
    return error ? (
      <LoadError title={t.friends.loadFailed} error={error} onRetry={() => void refetch()} />
    ) : (
      <Skeleton className="h-11" />
    )
  }
  return (
    <>
      <p className="text-2xl leading-11 font-bold tracking-wider select-all">
        <span aria-hidden>{showCode(code)}</span>
        <span className="sr-only">{text.spelled(code)}</span>
      </p>
      <div className="mt-2 flex flex-wrap gap-2">
        <Button variant="secondary" onClick={() => void copy('code', showCode(code))}>
          {copied ? <CheckIcon aria-hidden /> : <CopyIcon aria-hidden />}
          {copied ? text.copied : text.copy}
        </Button>
        <ConfirmDialog
          trigger={
            <Button variant="ghost" loading={renew.isPending}>
              {text.renew}
            </Button>
          }
          title={text.renewTitle}
          description={text.renewText}
          confirmLabel={text.renew}
          cancelLabel={text.keep}
          closeAtOnce
          onConfirm={() => renew.mutate()}
        />
      </div>
      {cannotCopy && <p className="mt-2 text-sm text-link">{text.copyFailed}</p>}
      <p role="status" className="sr-only">
        {copied && text.copied}
      </p>
    </>
  )
}
