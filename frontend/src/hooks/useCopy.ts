import { useEffect, useRef, useState } from 'react'

/** Copies, and says for two seconds which of the texts on screen it was. */
export function useCopy<What extends string>() {
  const [copied, setCopied] = useState<What | null>(null)
  const [cannotCopy, setCannotCopy] = useState(false)
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined)
  useEffect(() => () => clearTimeout(timer.current), [])

  const copy = async (what: What, value: string) => {
    try {
      // Missing on a page without HTTPS, such as a server at home.
      await navigator.clipboard.writeText(value)
    } catch {
      setCannotCopy(true)
      return
    }
    setCopied(what)
    clearTimeout(timer.current)
    timer.current = setTimeout(() => setCopied(null), 2000)
  }
  return { copied, cannotCopy, copy }
}
