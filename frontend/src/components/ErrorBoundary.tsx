import React, { useEffect, useState } from 'react'
import { Icon } from '@/components/Icon'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { toast } from 'sonner'
import { LostPage } from '@/components/LostPage'
import { useHydrated } from '@/hooks/useHydrated'
import { t } from '@/i18n/es'
import { isLostFile } from '@/lib/page-files'

function createErrorId() {
  // crypto.randomUUID only exists in secure contexts (https/localhost); on
  // plain http a throw here would crash the error screen itself.
  const uuid =
    typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function'
      ? crypto.randomUUID()
      : `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 10)}`
  return `error-${uuid}`
}

/** Like createErrorId, it must work on plain http, where navigator.clipboard does not exist. */
async function copyText(text: string) {
  if (navigator.clipboard) return navigator.clipboard.writeText(text)
  const field = document.createElement('textarea')
  field.value = text
  field.style.position = 'fixed' // no scroll to the end of the page
  document.body.append(field)
  field.select()
  const copied = document.execCommand('copy')
  field.remove()
  if (!copied) throw new Error('The browser refused to copy')
}

interface CrashScreenProps {
  /** Anything can be thrown, also something that is not an Error. */
  error: unknown
  onRetry: () => void
}

/** What a player sees when a page breaks, or when a part of it did not arrive. */
export function CrashScreen(props: CrashScreenProps) {
  return isLostFile(props.error) ? <LostPage /> : <Crash {...props} />
}

/** The error's own text goes only to the console and the copied details. */
function Crash({ error, onRetry }: CrashScreenProps) {
  const [errorId] = useState(createErrorId)
  // The server and the browser make different ids: show it only in the browser.
  const hydrated = useHydrated()

  useEffect(() => {
    console.error('Error ID:', errorId, error)
  }, [errorId, error])

  const copyErrorDetails = () => {
    const stack = error instanceof Error ? error.stack : undefined
    copyText([errorId, String(error), stack].join('\n'))
      .then(() => toast.success(t.errors.crash.copied))
      .catch(() => toast.error(t.errors.crash.copyFailed))
  }

  return (
    <div className="flex min-h-dvh items-center justify-center px-3 py-20">
      <Card role="alert" className="w-full max-w-md space-y-4 px-4 py-8 text-center sm:px-6">
        <h1 className="text-3xl">{t.errors.crash.title}</h1>
        <p className="text-muted-foreground">{t.errors.crash.description}</p>
        {hydrated && (
          <p className="text-xs text-muted-foreground font-mono">{t.errors.crash.id(errorId)}</p>
        )}
        <div className="flex flex-wrap gap-2 justify-center">
          <Button onClick={onRetry}>{t.common.retry}</Button>
          <Button variant="secondary" onClick={copyErrorDetails}>
            <Icon name="copy" />
            {t.errors.crash.copy}
          </Button>
        </div>
      </Card>
    </div>
  )
}

interface Props {
  children: React.ReactNode
  onError?: (error: Error, errorInfo: React.ErrorInfo) => void
}

interface State {
  error: Error | null
}

// Class component is intentional: React's error boundary API (getDerivedStateFromError /
// componentDidCatch) has no functional equivalent and requires a class component.
export class ErrorBoundary extends React.Component<Props, State> {
  state: State = { error: null }

  static getDerivedStateFromError(error: Error): State {
    return { error }
  }

  componentDidCatch(error: Error, errorInfo: React.ErrorInfo) {
    console.error('ErrorBoundary caught:', error, errorInfo)
    this.props.onError?.(error, errorInfo)
  }

  render() {
    if (this.state.error) {
      return <CrashScreen error={this.state.error} onRetry={() => this.setState({ error: null })} />
    }
    return this.props.children
  }
}
