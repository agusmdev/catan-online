import { createFileRoute } from '@tanstack/react-router'
import { DesignPage } from '@/features/design/DesignPage'

// The living page of the design system. No menu links to it.
export const Route = createFileRoute('/diseno/')({
  component: DesignPage,
})
