import { Moon, Sun } from "lucide-react"
import { Button } from "~/components/ui/button"
import { useTheme } from "~/lib/theme"
import { useT } from "~/lib/i18n"

export function ThemeToggle() {
  const { resolvedTheme, setTheme } = useTheme()
  const t = useT()
  const next = resolvedTheme === "dark" ? "light" : "dark"
  const label =
    next === "dark" ? t("theme.switchToDark") : t("theme.switchToLight")
  return (
    <Button
      variant="outline"
      size="icon"
      onClick={() => setTheme(next)}
      aria-label={label}
      title={label}
    >
      {resolvedTheme === "dark" ? <Sun /> : <Moon />}
    </Button>
  )
}
