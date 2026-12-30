import { GoogleSignIn } from '@/features/auth/GoogleSignIn'
import { t } from '@/i18n/es'

/** For an account without a password, when the server asks who is there: sign in once more. */
export function ConfirmWithGoogle() {
  return (
    <div role="alert" className="space-y-3 rounded-md border border-line p-4 text-left">
      <div>
        <p className="font-medium">{t.account.confirm.title}</p>
        <p className="mt-1 text-muted-foreground">{t.account.confirm.text}</p>
      </div>
      <GoogleSignIn redirect="/perfil" isOnlyWay />
    </div>
  )
}
