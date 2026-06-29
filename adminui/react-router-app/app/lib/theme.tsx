import * as React from "react"

export type Theme = "light" | "dark" | "system"

const STORAGE_KEY = "helpdesk_admin_theme"

interface ThemeCtx {
  theme: Theme
  resolvedTheme: "light" | "dark"
  setTheme: (t: Theme) => void
}

const ThemeContext = React.createContext<ThemeCtx | null>(null)

function readStored(): Theme {
  if (typeof window === "undefined") return "system"
  try {
    const v = localStorage.getItem(STORAGE_KEY)
    if (v === "light" || v === "dark" || v === "system") return v
  } catch {}
  return "system"
}

function systemPrefersDark(): boolean {
  if (typeof window === "undefined") return false
  return window.matchMedia?.("(prefers-color-scheme: dark)").matches ?? false
}

function applyTheme(theme: Theme) {
  if (typeof document === "undefined") return
  const isDark = theme === "dark" || (theme === "system" && systemPrefersDark())
  document.documentElement.classList.toggle("dark", isDark)
}

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  const [theme, setThemeState] = React.useState<Theme>(() => readStored())
  const [resolved, setResolved] = React.useState<"light" | "dark">(() =>
    theme === "dark" || (theme === "system" && systemPrefersDark())
      ? "dark"
      : "light"
  )

  React.useEffect(() => {
    applyTheme(theme)
    setResolved(
      theme === "dark" || (theme === "system" && systemPrefersDark())
        ? "dark"
        : "light"
    )
  }, [theme])

  React.useEffect(() => {
    if (theme !== "system") return
    const mq = window.matchMedia("(prefers-color-scheme: dark)")
    const handler = () => {
      applyTheme("system")
      setResolved(systemPrefersDark() ? "dark" : "light")
    }
    mq.addEventListener("change", handler)
    return () => mq.removeEventListener("change", handler)
  }, [theme])

  const setTheme = React.useCallback((t: Theme) => {
    try {
      localStorage.setItem(STORAGE_KEY, t)
    } catch {}
    setThemeState(t)
  }, [])

  const value = React.useMemo<ThemeCtx>(
    () => ({ theme, resolvedTheme: resolved, setTheme }),
    [theme, resolved, setTheme]
  )

  return (
    <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>
  )
}

export function useTheme() {
  const ctx = React.useContext(ThemeContext)
  if (!ctx) throw new Error("useTheme must be used within ThemeProvider")
  return ctx
}

// Inline script that runs before React mounts to avoid FOUC.
export const themeInitScript = `(function(){try{var t=localStorage.getItem('${STORAGE_KEY}');var s=window.matchMedia&&window.matchMedia('(prefers-color-scheme: dark)').matches;var d=t==='dark'||((t===null||t==='system')&&s);if(d)document.documentElement.classList.add('dark');}catch(e){}})();`
