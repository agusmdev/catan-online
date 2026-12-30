import { Page } from '@/components/Page'

interface RankingPageProps {
  title: string
  /** The book of the house, or the shields of its players. */
  scene?: 'ledger' | 'shields'
  lead?: string
  /** What is about one person. Beside the list when there is room, else above it. */
  aside?: React.ReactNode
  children: React.ReactNode
}

/** The frame of the leaderboard and of the match history. */
export function RankingPage({ title, scene = 'ledger', lead, aside, children }: RankingPageProps) {
  return (
    <Page scene={scene} title={title} lead={lead}>
      {aside ? (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-[20rem_minmax(0,1fr)] lg:items-start lg:gap-6 short:grid-cols-[17rem_minmax(0,1fr)] short:items-start">
          <aside className="lg:sticky lg:top-24">{aside}</aside>
          {children}
        </div>
      ) : (
        children
      )}
    </Page>
  )
}
