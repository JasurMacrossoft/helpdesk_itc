import * as React from "react"
import { useSearchParams } from "react-router"
import { api } from "~/lib/api"
import type { System, Ticket, TicketList } from "~/lib/types"
import { useFetch } from "~/lib/use-fetch"
import { UZ_REGIONS } from "~/lib/constants"
import { useT } from "~/lib/i18n"
import { AdminLayout } from "~/components/layout/admin-layout"
import {
  PAGE_SIZE_OPTIONS,
  TablePagination,
} from "~/components/table-pagination"
import { Badge } from "~/components/ui/badge"
import { Button } from "~/components/ui/button"
import { StatusBadge } from "~/components/status-badge"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "~/components/ui/select"
import { Tabs, TabsList, TabsTrigger } from "~/components/ui/tabs"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "~/components/ui/table"

const DEFAULT_PAGE_SIZE = 20

export default function TicketsIndex() {
  const t = useT()
  const STATUS_OPTIONS: { value: string; label: string }[] = [
    { value: "all", label: t("tickets.statusAll") },
    { value: "open", label: t("tickets.statusOpen") },
    { value: "in_progress", label: t("tickets.statusInProgress") },
    { value: "resolved", label: t("tickets.statusResolved") },
    { value: "closed", label: t("tickets.statusClosed") },
    { value: "escalated", label: t("tickets.statusEscalated") },
  ]

  React.useEffect(() => {
    document.title = t("tickets.metaTitle")
  }, [t])

  const [searchParams, setSearchParams] = useSearchParams()
  const view = searchParams.get("view") || ""
  const status = searchParams.get("status") || ""
  const systemId = searchParams.get("system_id") || ""
  const region = searchParams.get("region") || ""
  const page = Math.max(1, Number(searchParams.get("page") || 1))
  const pageSize = (() => {
    const raw = Number(searchParams.get("page_size") || DEFAULT_PAGE_SIZE)
    return PAGE_SIZE_OPTIONS.includes(raw as (typeof PAGE_SIZE_OPTIONS)[number])
      ? raw
      : DEFAULT_PAGE_SIZE
  })()

  const systemsQ = useFetch<System[]>(() => api.get("/api/systems/"))
  const systems = systemsQ.data ?? []

  const query = useFetch<TicketList>(
    () =>
      api.get<TicketList>("/api/tickets/", {
        page,
        page_size: pageSize,
        status: view === "escalated" ? undefined : status || undefined,
        system_id: systemId || undefined,
        region: region || undefined,
        escalated: view === "escalated" ? true : undefined,
      }),
    [view, status, systemId, region, page, pageSize]
  )
  const data = query.data

  const patch = (updates: Record<string, string | undefined>) => {
    const next = new URLSearchParams(searchParams)
    for (const [k, v] of Object.entries(updates)) {
      if (v === undefined || v === "") next.delete(k)
      else next.set(k, v)
    }
    const pageTouched = "page" in updates || "page_size" in updates
    if (!pageTouched) next.delete("page")
    setSearchParams(next)
  }

  const clearAll = () => setSearchParams(new URLSearchParams())

  const total = data?.total ?? 0
  const items = data?.items ?? []

  const hasFilter = Boolean(view || status || region || systemId)

  return (
    <AdminLayout title={t("tickets.title")}>
      <div className="space-y-4">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <Tabs
            value={view === "escalated" ? "escalated" : status || "all"}
            onValueChange={(v) => {
              if (v === "escalated") {
                patch({ view: "escalated", status: undefined })
              } else {
                patch({ view: undefined, status: v === "all" ? undefined : v })
              }
            }}
          >
            <TabsList>
              {STATUS_OPTIONS.map((o) => (
                <TabsTrigger key={o.value} value={o.value}>
                  {o.label}
                </TabsTrigger>
              ))}
            </TabsList>
          </Tabs>

          <div className="flex items-center gap-2">
            <Select
              value={region || "all"}
              onValueChange={(v) =>
                patch({ region: v === "all" ? undefined : v })
              }
            >
              <SelectTrigger size="sm">
                <SelectValue placeholder={t("tickets.regionLabel")} />
              </SelectTrigger>
              <SelectContent position="popper" align="end" sideOffset={4}>
                <SelectItem value="all">{t("tickets.allRegions")}</SelectItem>
                {UZ_REGIONS.map((r) => (
                  <SelectItem key={r} value={r}>
                    {r}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>

            <Select
              value={systemId || "all"}
              onValueChange={(v) =>
                patch({ system_id: v === "all" ? undefined : v })
              }
            >
              <SelectTrigger size="sm">
                <SelectValue placeholder={t("tickets.systemLabel")} />
              </SelectTrigger>
              <SelectContent position="popper" align="end" sideOffset={4}>
                <SelectItem value="all">{t("tickets.allSystems")}</SelectItem>
                {systems.map((s) => (
                  <SelectItem key={s.id} value={s.id}>
                    {s.name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>

            {hasFilter && (
              <Button variant="outline" size="sm" onClick={clearAll}>
                {t("tickets.clearFilters")}
              </Button>
            )}
          </div>
        </div>

        <div className="overflow-hidden rounded-lg border">
          <Table>
            <TableHeader className="bg-muted">
              <TableRow>
                <TableHead>{t("table.number")}</TableHead>
                <TableHead>{t("table.employee")}</TableHead>
                <TableHead>{t("table.organisation")}</TableHead>
                <TableHead>{t("table.region")}</TableHead>
                <TableHead>{t("table.system")}</TableHead>
                <TableHead>{t("table.description")}</TableHead>
                <TableHead>{t("table.status")}</TableHead>
                <TableHead>{t("table.assigned")}</TableHead>
                <TableHead>{t("table.created")}</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {query.loading && (
                <TableRow>
                  <TableCell
                    colSpan={9}
                    className="text-muted-foreground py-10 text-center"
                  >
                    {t("common.loading")}
                  </TableCell>
                </TableRow>
              )}
              {!query.loading && items.length === 0 && (
                <TableRow>
                  <TableCell
                    colSpan={9}
                    className="text-muted-foreground py-10 text-center"
                  >
                    {t("tickets.noTickets")}
                  </TableCell>
                </TableRow>
              )}
              {items.map((row: Ticket) => (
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
                  <TableCell className="text-muted-foreground">
                    {row.region || t("common.dash")}
                  </TableCell>
                  <TableCell>
                    <Badge variant="secondary">{row.is_name}</Badge>
                  </TableCell>
                  <TableCell className="max-w-[260px] text-muted-foreground">
                    <span className="block truncate">{row.description}</span>
                  </TableCell>
                  <TableCell>
                    <div className="flex flex-wrap items-center gap-1">
                      <StatusBadge status={row.status} />
                      {row.resolved_by_user === false && (
                        <Badge
                          variant="destructive"
                          className="font-normal"
                          title={t("tickets.reopenedTooltip")}
                        >
                          {t("tickets.reopened")}
                        </Badge>
                      )}
                    </div>
                  </TableCell>
                  <TableCell className="text-muted-foreground">
                    {row.assigned_to
                      ? `${row.assigned_to.slice(0, 8)}…`
                      : t("common.dash")}
                  </TableCell>
                  <TableCell className="text-muted-foreground">
                    {(row.created_at || "").slice(0, 10)}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>

        <TablePagination
          page={page}
          pageSize={pageSize}
          total={total}
          onPageChange={(p) =>
            patch({ page: p === 1 ? undefined : String(p) })
          }
          onPageSizeChange={(s) =>
            patch({
              page_size: s === DEFAULT_PAGE_SIZE ? undefined : String(s),
              page: undefined,
            })
          }
          id="tickets"
        />
      </div>
    </AdminLayout>
  )
}
