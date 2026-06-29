import { Badge } from "~/components/ui/badge"
import type { TicketStatus } from "~/lib/types"
import { useT, type TranslateFn } from "~/lib/i18n"

const labelKeys: Record<TicketStatus, Parameters<TranslateFn>[0]> = {
  open: "status.open",
  in_progress: "status.inProgress",
  resolved: "status.resolved",
  closed: "status.closed",
}

const variants: Record<
  TicketStatus,
  "default" | "secondary" | "outline" | "destructive"
> = {
  open: "default",
  in_progress: "secondary",
  resolved: "outline",
  closed: "outline",
}

export function StatusBadge({ status }: { status: TicketStatus | string }) {
  const t = useT()
  const s = (status as TicketStatus) in labelKeys ? (status as TicketStatus) : "closed"
  return (
    <Badge
      variant={variants[s]}
      className={s === "closed" ? "text-muted-foreground" : undefined}
    >
      {t(labelKeys[s])}
    </Badge>
  )
}

export function useStatusLabel() {
  const t = useT()
  return (status: TicketStatus | string) => {
    const s = (status as TicketStatus) in labelKeys ? (status as TicketStatus) : null
    return s ? t(labelKeys[s]) : status
  }
}
