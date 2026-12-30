/** Only an in-app path ('/home'), never a URL or '//host': anything else goes home after sign-in. */
export function safeRedirect(value: unknown): string | undefined {
  if (typeof value !== 'string' || !value.startsWith('/') || value.startsWith('//'))
    return undefined
  // Browsers read a backslash as a slash, and drop tabs and line breaks: '/<tab>/host' is '//host'.
  return /[\\\p{Cc}]/u.test(value) ? undefined : value
}

/** `validateSearch` of the pages that sign somebody in: ?redirect= is where they wanted to go. */
export const redirectSearch = (search: Record<string, unknown>): { redirect?: string } => ({
  redirect: safeRedirect(search['redirect']),
})
