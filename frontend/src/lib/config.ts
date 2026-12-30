import { z } from 'zod'

const envSchema = z.object({
  VITE_API_BASE_URL: z.string().url().default('http://localhost:9095'),
  VITE_APP_NAME: z.string().min(1).default('Catan'),
  VITE_SOURCE_URL: z.string().url().default('https://github.com/agusmdev/catan-online'),
})

export function getConfig() {
  const env = envSchema.parse({
    VITE_API_BASE_URL: import.meta.env.VITE_API_BASE_URL,
    VITE_APP_NAME: import.meta.env.VITE_APP_NAME,
    VITE_SOURCE_URL: import.meta.env.VITE_SOURCE_URL,
  })
  return {
    /** @default http://localhost:9095 */
    apiBaseUrl: env.VITE_API_BASE_URL,
    /** The name players see. Never write it by hand in a page. @default Catan */
    appName: env.VITE_APP_NAME,
    /** Where the source of this very version is. */
    sourceUrl: env.VITE_SOURCE_URL,
  }
}
