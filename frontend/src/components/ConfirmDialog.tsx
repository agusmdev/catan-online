import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from '@/components/ui/alert-dialog'

interface ConfirmDialogProps {
  /** The button that opens it. Without one, `open` does. */
  trigger?: React.ReactNode
  open?: boolean
  onOpenChange?: (open: boolean) => void
  /** Without a trigger: gives the focus back. */
  onClosed?: () => void
  title: string
  /** What is lost. */
  description: string
  /** The verb that names the loss. */
  confirmLabel: string
  cancelLabel: string
  isPending?: boolean
  /** What else it asks for, such as the password. */
  children?: React.ReactNode
  /** Close with the answer, when the page stays. The trigger or a toast tells how it went. */
  closeAtOnce?: boolean
  onConfirm: () => void
}

/** Asks before something that cannot be undone. The safe choice has the focus. */
export function ConfirmDialog({
  trigger,
  open,
  onOpenChange,
  onClosed,
  title,
  description,
  confirmLabel,
  cancelLabel,
  isPending = false,
  children,
  closeAtOnce = false,
  onConfirm,
}: ConfirmDialogProps) {
  return (
    <AlertDialog open={open} onOpenChange={onOpenChange}>
      {trigger && <AlertDialogTrigger asChild>{trigger}</AlertDialogTrigger>}
      <AlertDialogContent
        onCloseAutoFocus={
          onClosed &&
          (event => {
            event.preventDefault()
            onClosed()
          })
        }
      >
        <AlertDialogHeader>
          <AlertDialogTitle>{title}</AlertDialogTitle>
          <AlertDialogDescription>{description}</AlertDialogDescription>
        </AlertDialogHeader>
        {children}
        <AlertDialogFooter>
          <AlertDialogCancel variant="secondary" disabled={isPending}>
            {cancelLabel}
          </AlertDialogCancel>
          <AlertDialogAction
            variant="destructive"
            disabled={isPending}
            onClick={event => {
              // Keep the dialog open until the request ends.
              if (!closeAtOnce) event.preventDefault()
              onConfirm()
            }}
          >
            {confirmLabel}
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  )
}
