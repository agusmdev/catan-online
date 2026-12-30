import { MonitorSmartphoneIcon, MoonIcon, SunIcon } from 'lucide-react'
import { setTheme, useTheme, type Theme } from '@/components/theme'
import { useHydrated } from '@/hooks/useHydrated'
import { t } from '@/i18n/es'

const OPTIONS: { value: Theme; Icon: typeof SunIcon }[] = [
  { value: 'system', Icon: MonitorSmartphoneIcon },
  { value: 'day', Icon: SunIcon },
  { value: 'night', Icon: MoonIcon },
]

/** Day, night, or whatever the device says. */
export function ThemeSwitch() {
  const theme = useTheme()
  const hydrated = useHydrated()
  const { theme: texts } = t.design.parts
  return (
    <fieldset
      disabled={!hydrated}
      className="flex w-fit max-w-full flex-wrap rounded-md border border-line-strong bg-sunken p-0.5"
    >
      <legend className="sr-only">{texts.label}</legend>
      {OPTIONS.map(({ value, Icon }) => (
        <label
          key={value}
          className="flex min-h-touch cursor-pointer items-center gap-1.5 rounded-sm border border-transparent px-3 text-sm text-muted-foreground transition-colors duration-press hover:text-foreground has-checked:border-line-strong has-checked:bg-raised has-checked:font-bold has-checked:text-foreground has-focus-visible:outline-3 has-focus-visible:outline-ring"
        >
          <input
            type="radio"
            name="theme"
            value={value}
            checked={theme === value}
            onChange={() => setTheme(value)}
            className="sr-only"
          />
          <Icon aria-hidden className="size-4.5" />
          {texts[value]}
        </label>
      ))}
    </fieldset>
  )
}
