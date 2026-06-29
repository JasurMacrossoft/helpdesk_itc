import { Languages } from "lucide-react"
import { useLocale, type Locale, LOCALES } from "~/lib/i18n"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "~/components/ui/select"

const LABELS: Record<Locale, string> = {
  uz: "Oʻz",
  ru: "Рус",
  en: "Eng",
}

const FULL_LABELS: Record<Locale, string> = {
  uz: "Oʻzbekcha",
  ru: "Русский",
  en: "English",
}

export function LanguageSwitcher() {
  const { locale, setLocale, dict } = useLocale()

  return (
    <Select
      value={locale}
      onValueChange={(v) => setLocale(v as Locale)}
    >
      <SelectTrigger size="sm" aria-label={dict.language.label}>
        <Languages className="size-4 text-muted-foreground" />
        <SelectValue>{LABELS[locale]}</SelectValue>
      </SelectTrigger>
      <SelectContent align="end">
        {LOCALES.map((l) => (
          <SelectItem key={l} value={l}>
            {FULL_LABELS[l]}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  )
}
