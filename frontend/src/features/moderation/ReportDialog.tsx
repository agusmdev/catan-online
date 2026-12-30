import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { toast } from 'sonner'
import { LoadError } from '@/components/LoadError'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from '@/components/ui/form'
import { Select } from '@/components/ui/select'
import { Skeleton } from '@/components/ui/skeleton'
import { Textarea } from '@/components/ui/textarea'
import { useReport, useSharedGames, type Person } from '@/hooks/useModeration'
import { useOneAtATime } from '@/hooks/useOneAtATime'
import { t } from '@/i18n/es'
import { dayAndTime } from '@/i18n/format'
import { ApiError } from '@/lib/api-client'
import { toastApiError } from '@/lib/error-handler'
import { REPORT_REASONS } from '@/types/moderation'
import {
  REPORT_TEXT_MAX_LENGTH,
  reportSchema,
  type ReportFormData,
  type ReportFormInput,
} from './report-schemas'

const text = t.moderation.report

interface ReportDialogProps {
  person: Person
  /** The game that it is about, if the user sits in it. Without one, they choose. */
  gameId?: string
  open: boolean
  onOpenChange: (open: boolean) => void
}

/** Says what a person did in a game. Somebody reads it: docs/RUNBOOK.md. */
export function ReportDialog({ person, gameId, open, onOpenChange }: ReportDialogProps) {
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle className="wrap-anywhere">{text.title(person.name)}</DialogTitle>
          <DialogDescription>{text.text}</DialogDescription>
        </DialogHeader>
        {gameId ? (
          <ReportForm
            person={person}
            games={[{ id: gameId, label: '' }]}
            onDone={() => onOpenChange(false)}
          />
        ) : (
          <WithSharedGames person={person} onDone={() => onOpenChange(false)} />
        )}
      </DialogContent>
    </Dialog>
  )
}

interface FormProps {
  person: Person
  onDone: () => void
}

function WithSharedGames({ person, onDone }: FormProps) {
  const { data: games, error, refetch } = useSharedGames(person.id)
  if (error) {
    return <LoadError title={text.loadFailed} error={error} onRetry={() => void refetch()} />
  }
  if (!games) {
    return (
      <div aria-busy>
        <p className="sr-only">{text.loading}</p>
        <Skeleton className="h-40" />
      </div>
    )
  }
  if (games.length === 0) return <p>{text.noGame}</p>
  const choices = games.map(({ id, kind, created_at, finished_at }) => ({
    id,
    label: `${t.ranking.matches.kind[kind]}, ${finished_at ? dayAndTime(finished_at) : text.running(created_at)}`,
  }))
  return <ReportForm person={person} games={choices} onDone={onDone} />
}

function ReportForm({
  person,
  games,
  onDone,
}: FormProps & { games: { id: string; label: string }[] }) {
  const report = useReport()
  const form = useForm<ReportFormInput, unknown, ReportFormData>({
    resolver: zodResolver(reportSchema),
    // No reason is chosen yet: the empty option of the select.
    defaultValues: { game_id: games[0].id, reason: '' as ReportFormInput['reason'], text: '' },
  })
  const { run: send, isRunning } = useOneAtATime(async (data: ReportFormData) => {
    try {
      await report.mutateAsync({ ...data, user_id: person.id, text: data.text || null })
      toast.success(text.sent, { description: text.sentText })
      onDone()
    } catch (error) {
      if (error instanceof ApiError && error.code === 'already_reported') {
        toast.info(text.already(person.name), { description: text.alreadyText })
        onDone()
      } else toastApiError(error, text.failed)
    }
  })

  return (
    <Form {...form}>
      <form noValidate onSubmit={form.handleSubmit(data => send(data))} className="space-y-4">
        {games.length > 1 && (
          <FormField
            control={form.control}
            name="game_id"
            render={({ field }) => (
              <FormItem>
                <FormLabel>{text.game}</FormLabel>
                <FormControl>
                  <Select {...field} disabled={isRunning}>
                    {games.map(({ id, label }) => (
                      <option key={id} value={id}>
                        {label}
                      </option>
                    ))}
                  </Select>
                </FormControl>
              </FormItem>
            )}
          />
        )}
        <FormField
          control={form.control}
          name="reason"
          render={({ field }) => (
            <FormItem>
              <FormLabel>{text.reason}</FormLabel>
              <FormControl>
                <Select {...field} disabled={isRunning}>
                  <option value="" disabled>
                    {text.chooseReason}
                  </option>
                  {REPORT_REASONS.map(reason => (
                    <option key={reason} value={reason}>
                      {text.reasons[reason]}
                    </option>
                  ))}
                </Select>
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />
        <FormField
          control={form.control}
          name="text"
          render={({ field }) => (
            <FormItem>
              <FormLabel>{text.details}</FormLabel>
              <FormControl>
                <Textarea {...field} maxLength={REPORT_TEXT_MAX_LENGTH} disabled={isRunning} />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />
        <DialogFooter>
          <DialogClose asChild>
            <Button variant="secondary">{t.moderation.block.cancel}</Button>
          </DialogClose>
          <Button type="submit" loading={isRunning}>
            {text.send}
          </Button>
        </DialogFooter>
      </form>
    </Form>
  )
}
