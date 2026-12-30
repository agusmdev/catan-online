import { useEffect } from 'react'
import { createFileRoute, useNavigate } from '@tanstack/react-router'
import { LandingPage } from '@/features/home/LandingPage'
import { getAuthToken } from '@/lib/auth'

export const Route = createFileRoute('/')({
  head: () => ({
    links: [
      // The title is the largest thing on a phone's first screen, next to the board.
      {
        rel: 'preload',
        href: '/fonts/grenze-gotisch-600.woff2',
        as: 'font',
        type: 'font/woff2',
        crossOrigin: 'anonymous',
      },
    ],
  }),
  component: Index,
})

/** The landing page. Somebody who is already signed in goes straight to their games. */
function Index() {
  const navigate = useNavigate()

  // In an effect: the server cannot know, and a redirect during hydration breaks it. Only on
  // arrival: somebody who becomes a guest here goes where the button sends them.
  useEffect(() => {
    if (getAuthToken()) void navigate({ to: '/home', replace: true })
  }, [navigate])

  return <LandingPage />
}
