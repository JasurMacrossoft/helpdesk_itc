import * as React from "react"
import { Link } from "react-router"
import { ArrowRight, Inbox, Clock, CheckCircle2, Layers } from "lucide-react"
import { api } from "~/lib/api"
import type { Ticket, TicketList, TicketStats } from "~/lib/types"
import { useFetch } from "~/lib/use-fetch"
import { useT } from "~/lib/i18n"
import { AdminLayout } from "~/components/layout/admin-layout"
import {
  Card,
  CardAction,
  CardDescription,
  CardHeader,
  CardTitle,
} from "~/components/ui/card"
import { Badge } from "~/components/ui/badge"
import { Button } from "~/components/ui/button"
import { StatusBadge } from "~/components/status-badge"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "~/components/ui/table"

export default function Dashboard() {
  const t = useT()
  const statsQ = useFetch<TicketStats>(() =>
    api.get<TicketStats>("/api/tickets/stats")
  )
  const ticketsQ = useFetch<TicketList>(() =>
    api.get<TicketList>("/api/tickets/", { status: "open", page_size: 10 })
  )
  const stats = statsQ.data ?? {}
  const tickets = ticketsQ.data?.items ?? []

  React.useEffect(() => {
    document.title = t("dashboard.metaTitle")
  }, [t])

  return (
    <AdminLayout title={t("dashboard.title")}>
      <div className="@container/main space-y-6">
        <div className="grid grid-cols-1 gap-4 *:data-[slot=card]:bg-gradient-to-t *:data-[slot=card]:from-primary/5 *:data-[slot=card]:to-card *:data-[slot=card]:shadow-xs @xl/main:grid-cols-2 @5xl/main:grid-cols-4 dark:*:data-[slot=card]:bg-card">
          <StatCard
            label={t("dashboard.statOpen")}
            value={stats.open ?? 0}
            icon={Inbox}
          />
          <StatCard
            label={t("dashboard.statInProgress")}
            value={stats.in_progress ?? 0}
            icon={Clock}
          />
          <StatCard
            label={t("dashboard.statResolved")}
            value={stats.resolved ?? 0}
            icon={CheckCircle2}
          />
          <StatCard
            label={t("dashboard.statTotal")}
            value={stats.total ?? 0}
            icon={Layers}
          />
        </div>

        <div className="space-y-3">
          <div className="flex items-end justify-between gap-2">
            <div>
              <h2 className="text-base font-semibold leading-none">
                {t("dashboard.recentTitle")}
              </h2>
              <p className="mt-1.5 text-sm text-muted-foreground">
                {t("dashboard.recentDesc")}
              </p>
            </div>
            <Button asChild variant="outline" size="sm">
              <Link to="/tickets">
                {t("dashboard.viewAll")} <ArrowRight />
              </Link>
            </Button>
          </div>
          <div className="overflow-hidden rounded-lg border">
            <Table>
              <TableHeader className="bg-muted">
                <TableRow>
                  <TableHead>{t("table.number")}</TableHead>
                  <TableHead>{t("table.employee")}</TableHead>
                  <TableHead>{t("table.organisation")}</TableHead>
                  <TableHead>{t("table.system")}</TableHead>
                  <TableHead>{t("table.created")}</TableHead>
                  <TableHead>{t("table.status")}</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {ticketsQ.loading && (
                  <TableRow>
                    <TableCell
                      colSpan={6}
                      className="text-muted-foreground py-10 text-center"
                    >
                      {t("common.loading")}
                    </TableCell>
                  </TableRow>
                )}
                {!ticketsQ.loading && tickets.length === 0 && (
                  <TableRow>
                    <TableCell
                      colSpan={6}
                      className="text-muted-foreground py-10 text-center"
                    >
                      {t("dashboard.noOpenTickets")}
                    </TableCell>
                  </TableRow>
                )}
                {tickets.map((row: Ticket) => (
                  <TableRow
                    key={row.id}
                    className="cursor-pointer"
                    onClick={() => {
                      window.location.href = `/tickets/${row.id}`
                    }}
                  >
                    <TableCell className="text-xs text-muted-foreground">
                      {row.ticket_number}
                    </TableCell>
                    <TableCell className="font-medium">
                      {row.employee_name}
                    </TableCell>
                    <TableCell className="text-muted-foreground">
                      {row.organisation_name || t("common.dash")}
                    </TableCell>
                    <TableCell>
                      <Badge variant="secondary">{row.is_name}</Badge>
                    </TableCell>
                    <TableCell className="text-muted-foreground">
                      {(row.created_at || "").slice(0, 10)}
                    </TableCell>
                    <TableCell>
                      <StatusBadge status={row.status} />
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
        </div>
      </div>
    </AdminLayout>
  )
}

function StatCard({
  label,
  value,
  icon: Icon,
}: {
  label: string
  value: number
  icon: React.ComponentType<{ className?: string }>
}) {
  return (
    <Card className="@container/card">
      <CardHeader>
        <CardDescription>{label}</CardDescription>
        <CardTitle className="text-2xl font-semibold tabular-nums @[250px]/card:text-3xl">
          {value}
        </CardTitle>
        <CardAction>
          <Icon className="size-4 text-muted-foreground" />
        </CardAction>
      </CardHeader>
    </Card>
  )
}
