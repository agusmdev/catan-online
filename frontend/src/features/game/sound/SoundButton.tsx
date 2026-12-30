import { useState } from 'react'
import { Icon } from '@/components/Icon'
import { Button } from '@/components/ui/button'
import { Sheet, SheetContent } from '@/components/ui/sheet'
import { t } from '@/i18n/es'
import { useSoundSettings } from './settings'
import { SoundSettings } from './SoundSettings'

/** The way to the sounds from the game itself. Its picture says whether there are any. */
export function SoundButton() {
  const [open, setOpen] = useState(false)
  const { effects, hall, turn } = useSoundSettings()
  const isOn = effects || hall || turn
  return (
    <>
      <Button
        type="button"
        size="icon"
        variant="secondary"
        aria-label={t.sound.open[isOn ? 'on' : 'off']}
        data-board-tools="sound"
        className="absolute top-3 left-3 z-hud"
        onClick={() => setOpen(true)}
      >
        <Icon name={isOn ? 'sound-on' : 'sound-off'} />
      </Button>
      <Sheet open={open} onOpenChange={setOpen}>
        <SheetContent title={t.sound.title}>
          <SoundSettings />
        </SheetContent>
      </Sheet>
    </>
  )
}
