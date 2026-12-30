import { useId, useState } from 'react'
import { useNavigate } from '@tanstack/react-router'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { t } from '@/i18n/es'
import { findCode, showCode } from './code'

const text = t.room.start.join

/** For a code that somebody read aloud, or for a whole message with the invitation. It leads to the same page as the link. */
export function CodeForm() {
  const id = useId()
  const navigate = useNavigate()
  const [code, setCode] = useState('')
  const [isWrong, setIsWrong] = useState(false)

  const submit = (event: React.FormEvent) => {
    event.preventDefault()
    const found = findCode(code)
    if (!found) return setIsWrong(true)
    void navigate({ to: '/unirse/$code', params: { code: found } })
  }

  // From a link or a message only the code stays, so the person sees that it was understood.
  const paste = (event: React.ClipboardEvent) => {
    const found = findCode(event.clipboardData.getData('text'))
    if (!found) return
    event.preventDefault()
    setCode(showCode(found))
    setIsWrong(false)
  }

  return (
    <form noValidate onSubmit={submit} className="mt-3">
      <label htmlFor={id} className="text-sm font-bold">
        {text.label}
      </label>
      <div className="mt-1 flex flex-wrap gap-2">
        <Input
          id={id}
          value={code}
          onChange={event => {
            setCode(event.currentTarget.value)
            setIsWrong(false)
          }}
          onPaste={paste}
          aria-invalid={isWrong || undefined}
          aria-describedby={`${id}-hint`}
          autoComplete="off"
          autoCapitalize="characters"
          spellCheck={false}
          className="min-w-0 flex-1 basis-40 tracking-wider uppercase"
        />
        <Button type="submit" variant="secondary">
          {text.action}
        </Button>
      </div>
      <p
        id={`${id}-hint`}
        role={isWrong ? 'alert' : undefined}
        className={isWrong ? 'mt-1 text-sm text-link' : 'mt-1 text-sm text-muted-foreground'}
      >
        {isWrong ? text.incomplete : text.hint}
      </p>
    </form>
  )
}
