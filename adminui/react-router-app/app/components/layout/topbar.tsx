import * as React from "react"
import { ThemeToggle } from "~/components/theme-toggle"
import { LanguageSwitcher } from "~/components/language-switcher"

export function Topbar({
  title,
  actions,
}: {
  title: React.ReactNode
  actions?: React.ReactNode
}) {
  return (
    <div className="sticky top-0 z-30 flex h-14 items-center gap-3 border-b bg-background/95 px-6 backdrop-blur supports-[backdrop-filter]:bg-background/60">
      <div className="flex-1 text-base font-semibold">{title}</div>
      <div className="flex items-center gap-2">
        {actions}
        <LanguageSwitcher />
        <ThemeToggle />
      </div>
    </div>
  )
}
