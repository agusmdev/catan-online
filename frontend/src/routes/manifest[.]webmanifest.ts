import { createFileRoute } from '@tanstack/react-router'
import { getConfig } from '@/lib/config'

/** For phones that install the app. A route and not a file in public/, because APP_NAME names it. */
export const Route = createFileRoute('/manifest.webmanifest')({
  server: {
    handlers: {
      GET: () => {
        const { appName } = getConfig()
        return Response.json({
          name: appName,
          short_name: appName,
          lang: 'es',
          start_url: '/',
          display: 'standalone',
          // --background of the table, by day (styles/tokens.css). A manifest cannot read CSS.
          background_color: '#2a1c15',
          theme_color: '#2a1c15',
          icons: [192, 512].map(size => ({
            src: `/icon-${size}.png`,
            sizes: `${size}x${size}`,
            type: 'image/png',
          })),
        })
      },
    },
  },
})
