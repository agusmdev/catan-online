import { t } from '@/i18n/es'

/** For the page of a link in an email that lost its token on the way. */
export function BrokenLink() {
  return (
    <>
      <h1 className="text-3xl">{t.auth.brokenLink.title}</h1>
      <p className="mt-2">{t.auth.brokenLink.text}</p>
    </>
  )
}
