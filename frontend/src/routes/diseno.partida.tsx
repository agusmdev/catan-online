import { createFileRoute } from '@tanstack/react-router'
import { GameSample } from '@/features/design/GameSample'

// A still game screen made of the real components: the reference for its layout.
export const Route = createFileRoute('/diseno/partida')({
  ssr: false,
  component: GameSample,
})
