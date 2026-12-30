import { useState } from 'react'
import { createFileRoute, Link } from '@tanstack/react-router'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { EmailField } from '@/components/AuthFormFields'
import { Gate } from '@/components/Gate'
import { Button, buttonVariants } from '@/components/ui/button'
import { Form } from '@/components/ui/form'
import { recoverSchema, type RecoverFormData } from '@/features/auth/auth-schemas'
import { useRequestPasswordReset, useSendsEmails } from '@/hooks/useEmails'
import { useHydrated } from '@/hooks/useHydrated'
import { useOneAtATime } from '@/hooks/useOneAtATime'
import { t } from '@/i18n/es'
import { toastApiError } from '@/lib/error-handler'
import { pageHead } from '@/lib/page-head'
import { cn } from '@/lib/utils'

const texts = t.auth.recover

export const Route = createFileRoute('/recuperar')({
  head: pageHead(texts.title),
  component: Recover,
})

/** Asks for a link to choose another password, or says that this server cannot send one. */
function Recover() {
  const sendsEmails = useSendsEmails()
  const [sentTo, setSentTo] = useState<string | null>(null)

  return (
    <Gate>
      <div className="p-4 py-5 sm:p-6">
        {sendsEmails === false ? (
          <>
            <h1 className="text-3xl">{texts.offTitle}</h1>
            <p className="mt-2">{texts.offText}</p>
          </>
        ) : sentTo !== null ? (
          <div role="status">
            <h1 className="text-3xl">{texts.sentTitle}</h1>
            <p className="mt-2 break-words">{texts.sentText(sentTo)}</p>
            <p className="mt-2 text-muted-foreground">{texts.sentHint}</p>
            <Button
              variant="secondary"
              className="mt-5 max-sm:w-full"
              onClick={() => setSentTo(null)}
            >
              {texts.another}
            </Button>
          </div>
        ) : (
          <AskForLink onSent={setSentTo} />
        )}
        <Link to="/login" className={cn(buttonVariants({ variant: 'link' }), 'mt-3 px-0 text-sm')}>
          {texts.back}
        </Link>
      </div>
    </Gate>
  )
}

function AskForLink({ onSent }: { onSent: (email: string) => void }) {
  const hydrated = useHydrated()
  const request = useRequestPasswordReset()
  const form = useForm<RecoverFormData>({
    resolver: zodResolver(recoverSchema),
    defaultValues: { email: '' },
  })
  const { run, isRunning } = useOneAtATime(async ({ email }: RecoverFormData) => {
    try {
      await request.mutateAsync(email)
      onSent(email)
    } catch (error) {
      toastApiError(error, texts.failed)
    }
  })
  const disabled = isRunning || !hydrated

  return (
    <>
      <h1 className="text-3xl">{texts.title}</h1>
      <p className="mt-2 text-muted-foreground">{texts.text}</p>
      <Form {...form}>
        <form
          method="post"
          action="#"
          noValidate
          onSubmit={form.handleSubmit(data => run(data))}
          className="mt-4 space-y-4"
        >
          <EmailField control={form.control} name="email" disabled={disabled} />
          <Button type="submit" className="w-full" loading={isRunning} disabled={disabled}>
            {texts.submit}
          </Button>
        </form>
      </Form>
    </>
  )
}
