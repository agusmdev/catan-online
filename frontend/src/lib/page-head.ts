import { getConfig } from '@/lib/config'

/** The browser tab of a page: "Tu perfil · <app name>". Use it as the route's `head`. */
export const pageHead = (title: string) => () => ({
  meta: [{ title: `${title} · ${getConfig().appName}` }],
})
