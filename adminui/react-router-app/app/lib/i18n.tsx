import * as React from "react"
import { en, type Dict } from "./locales/en"
import { uz } from "./locales/uz"
import { ru } from "./locales/ru"

export type Locale = "en" | "uz" | "ru"

export const LOCALES: Locale[] = ["uz", "ru", "en"]

const STORAGE_KEY = "helpdesk_admin_locale"
const DEFAULT_LOCALE: Locale = "uz"

const dictionaries: Record<Locale, Dict> = { en, uz, ru }

interface LocaleCtx {
  locale: Locale
  setLocale: (l: Locale) => void
  dict: Dict
  t: TranslateFn
}

const LocaleContext = React.createContext<LocaleCtx | null>(null)

function readStored(): Locale {
  if (typeof window === "undefined") return DEFAULT_LOCALE
  try {
    const v = localStorage.getItem(STORAGE_KEY)
    if (v === "en" || v === "uz" || v === "ru") return v
  } catch {}
  return DEFAULT_LOCALE
}

type Leaf = string
type DotPath<T, P extends string = ""> = {
  [K in keyof T & string]: T[K] extends Leaf
    ? `${P}${K}`
    : DotPath<T[K], `${P}${K}.`>
}[keyof T & string]

export type TKey = DotPath<Dict>

function lookup(dict: Dict, key: string): string {
  const parts = key.split(".")
  let cur: unknown = dict
  for (const p of parts) {
    if (cur && typeof cur === "object" && p in (cur as Record<string, unknown>)) {
      cur = (cur as Record<string, unknown>)[p]
    } else {
      return key
    }
  }
  return typeof cur === "string" ? cur : key
}

function interpolate(s: string, vars?: Record<string, string | number>): string {
  if (!vars) return s
  return s.replace(/\{(\w+)\}/g, (_, k) =>
    k in vars ? String(vars[k]) : `{${k}}`
  )
}

export type TranslateFn = (
  key: TKey,
  vars?: Record<string, string | number>
) => string

export function LocaleProvider({ children }: { children: React.ReactNode }) {
  const [locale, setLocaleState] = React.useState<Locale>(() => readStored())

  const setLocale = React.useCallback((l: Locale) => {
    try {
      localStorage.setItem(STORAGE_KEY, l)
    } catch {}
    setLocaleState(l)
  }, [])

  React.useEffect(() => {
    if (typeof document !== "undefined") {
      document.documentElement.lang = locale
    }
  }, [locale])

  const value = React.useMemo<LocaleCtx>(() => {
    const dict = dictionaries[locale]
    const t: TranslateFn = (key, vars) => interpolate(lookup(dict, key), vars)
    return { locale, setLocale, dict, t }
  }, [locale, setLocale])

  return (
    <LocaleContext.Provider value={value}>{children}</LocaleContext.Provider>
  )
}

export function useLocale(): LocaleCtx {
  const ctx = React.useContext(LocaleContext)
  if (!ctx) throw new Error("useLocale must be used within LocaleProvider")
  return ctx
}

export function useT(): TranslateFn {
  return useLocale().t
}

export const localeInitScript = `(function(){try{var v=localStorage.getItem('${STORAGE_KEY}');if(v==='en'||v==='uz'||v==='ru'){document.documentElement.lang=v;}else{document.documentElement.lang='${DEFAULT_LOCALE}';}}catch(e){}})();`
