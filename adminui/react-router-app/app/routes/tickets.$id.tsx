import * as React from "react"
import { Link, useParams } from "react-router"
import { ArrowLeft, Save, Send, Sparkles } from "lucide-react"
import { toast } from "sonner"
import { api } from "~/lib/api"
import type {
  Ticket,
  TicketMessage,
  StaffList,
  StaffMember,
  Solution,
} from "~/lib/types"
import { useFetch } from "~/lib/use-fetch"
import { useT, type TranslateFn } from "~/lib/i18n"
import { useStatusLabel } from "~/components/status-badge"
import { AdminLayout } from "~/components/layout/admin-layout"
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "~/components/ui/card"
import { Badge } from "~/components/ui/badge"
import { Button } from "~/components/ui/button"
import { Label } from "~/components/ui/label"
import { Textarea } from "~/components/ui/textarea"
import { Separator } from "~/components/ui/separator"
import { StatusBadge } from "~/components/status-badge"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "~/components/ui/select"
import { cn } from "~/lib/utils"

export default function TicketDetail() {
  const t = useT()
  const statusLabel = useStatusLabel()
  const STATUS_OPTIONS = [
    { value: "open", label: t("tickets.statusOpen") },
    { value: "in_progress", label: t("tickets.statusInProgress") },
    { value: "resolved", label: t("tickets.statusResolved") },
    { value: "closed", label: t("tickets.statusClosed") },
  ] as const

  React.useEffect(() => {
    document.title = t("ticket.metaTitle")
  }, [t])

  const { id = "" } = useParams()
  const [reloadKey, setReloadKey] = React.useState(0)
  const reload = () => setReloadKey((n) => n + 1)

  const ticketQ = useFetch<Ticket>(
    () => api.get<Ticket>(`/api/tickets/${id}`),
    [id, reloadKey]
  )
  const messagesQ = useFetch<TicketMessage[]>(
    () => api.get<TicketMessage[]>(`/api/tickets/${id}/messages`),
    [id, reloadKey]
  )
  const staffQ = useFetch<StaffList>(
    () => api.get<StaffList>("/api/staff/", { page_size: 200 }),
    []
  )
  const ticket = ticketQ.data

  const suggestionsQ = useFetch<Solution[]>(
    () => {
      if (!ticket) return Promise.resolve<Solution[]>([])
      return api.get<Solution[]>("/api/solutions/search", {
        q: ticket.description || "",
        is_name: ticket.is_name || "",
        limit: 3,
      })
    },
    [ticket?.id, ticket?.is_name]
  )

  const chatRef = React.useRef<HTMLDivElement>(null)
  React.useEffect(() => {
    if (chatRef.current) chatRef.current.scrollTop = chatRef.current.scrollHeight
  }, [messagesQ.data?.length])

  const replyRef = React.useRef<HTMLTextAreaElement>(null)

  if (ticketQ.loading) {
    return <AdminLayout title={t("common.loading")}>{t("common.loading")}</AdminLayout>
  }
  if (!ticket) {
    return (
      <AdminLayout
        title={t("ticket.title")}
        actions={
          <Button asChild variant="outline" size="sm">
            <Link to="/tickets">
              <ArrowLeft /> {t("common.back")}
            </Link>
          </Button>
        }
      >
        <Card>
          <CardContent className="py-10 text-center text-muted-foreground">
            {t("ticket.notFound")}
          </CardContent>
        </Card>
      </AdminLayout>
    )
  }

  const canChat = ticket.status !== "closed"
  const canSaveSolution =
    ticket.status === "resolved" || ticket.status === "closed"

  const title = (
    <div className="flex items-center gap-3">
      <span>
        {t("ticket.title")}{" "}
        <span className="text-muted-foreground">
          #{ticket.ticket_number}
        </span>
      </span>
      <StatusBadge status={ticket.status} />
    </div>
  )

  return (
    <AdminLayout
      title={title}
      actions={
        <Button asChild variant="outline" size="sm">
          <Link to="/tickets">
            <ArrowLeft /> {t("common.back")}
          </Link>
        </Button>
      }
    >
      <div className="grid grid-cols-1 items-start gap-5 xl:grid-cols-[1fr_340px]">
        {/* Left column */}
        <div className="space-y-4 min-w-0">
          {/* Ticket info */}
          <Card>
            <CardHeader>
              <CardTitle>{t("ticket.info")}</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 gap-x-8 gap-y-4 sm:grid-cols-2">
                <InfoField label={t("ticket.fEmployee")} value={ticket.employee_name} />
                <InfoField
                  label={t("ticket.fPhone")}
                  value={ticket.phone || t("common.dash")}
                />
                <InfoField
                  label={t("ticket.fOrg")}
                  value={ticket.organisation_name || t("common.dash")}
                />
                <InfoField
                  label={t("ticket.fIs")}
                  value={
                    <Badge variant="secondary">
                      {ticket.system_name || ticket.is_name}
                    </Badge>
                  }
                />
                <InfoField
                  label={t("ticket.fLanguage")}
                  value={ticket.language || t("common.dash")}
                />
                <InfoField
                  label={t("ticket.fCreated")}
                  value={
                    <span className="text-sm">
                      {(ticket.created_at || "")
                        .slice(0, 19)
                        .replace("T", " ")}
                    </span>
                  }
                />
              </div>
              <Separator className="my-5" />
              <InfoField
                label={t("ticket.fProblem")}
                value={
                  <div className="whitespace-pre-wrap leading-relaxed text-foreground">
                    {ticket.description}
                  </div>
                }
              />
              {ticket.resolved_by_user !== null &&
                ticket.resolved_by_user !== undefined && (
                  <>
                    <Separator className="my-5" />
                    <InfoField
                      label={t("ticket.userResolution")}
                      value={
                        <span
                          className={
                            ticket.resolved_by_user
                              ? "text-foreground"
                              : "text-destructive"
                          }
                        >
                          {ticket.resolved_by_user
                            ? t("ticket.confirmedResolved")
                            : t("ticket.notResolved")}
                        </span>
                      }
                    />
                  </>
                )}
            </CardContent>
          </Card>

          {/* Chat thread */}
          <Card className="gap-0 py-0">
            <CardHeader className="border-b py-4">
              <CardTitle>{t("ticket.thread")}</CardTitle>
            </CardHeader>
            <div
              ref={chatRef}
              className="flex max-h-[420px] flex-col gap-3 overflow-y-auto p-5"
            >
              {messagesQ.loading && (
                <div className="py-6 text-center text-sm text-muted-foreground">
                  {t("ticket.loadingMsgs")}
                </div>
              )}
              {!messagesQ.loading && (messagesQ.data?.length ?? 0) === 0 && (
                <div className="py-6 text-center text-sm text-muted-foreground">
                  {t("ticket.noMsgs")}
                </div>
              )}
              {messagesQ.data?.map((m) => (
                <MessageBubble key={m.id} m={m} />
              ))}
            </div>
            {canChat && (
              <ReplyForm
                ticketId={ticket.id}
                textareaRef={replyRef}
                onSent={reload}
                t={t}
              />
            )}
          </Card>

          {/* Save solution */}
          {canSaveSolution && (
            <SaveSolutionCard
              ticket={ticket}
              onSaved={() => toast.success(t("ticket.savedToKb"))}
              t={t}
            />
          )}
        </div>

        {/* Right column */}
        <div className="space-y-4">
          <ManageStatusCard
            ticket={ticket}
            staff={staffQ.data?.items ?? []}
            onUpdated={(status) => {
              toast.success(
                t("ticket.statusUpdated", { status: statusLabel(status) })
              )
              reload()
            }}
            t={t}
            statusOptions={STATUS_OPTIONS}
          />
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Sparkles className="size-4" /> {t("ticket.aiHints")}
              </CardTitle>
              <CardDescription>{t("ticket.fromKb")}</CardDescription>
            </CardHeader>
            <CardContent>
              {suggestionsQ.loading && (
                <div className="py-5 text-center text-sm text-muted-foreground">
                  {t("common.loading")}
                </div>
              )}
              {!suggestionsQ.loading &&
                (suggestionsQ.data?.length ?? 0) === 0 && (
                  <div className="py-4 text-center text-sm text-muted-foreground">
                    {t("ticket.noSimilar")}
                  </div>
                )}
              {(suggestionsQ.data?.length ?? 0) > 0 && (
                <div className="space-y-2">
                  <p className="text-xs text-muted-foreground">
                    {t("ticket.clickToInsert")}
                  </p>
                  {suggestionsQ.data!.map((s, i) => (
                    <button
                      key={i}
                      type="button"
                      onClick={() => {
                        if (replyRef.current) {
                          replyRef.current.value = s.solution_text
                          replyRef.current.focus()
                        }
                      }}
                      className="group block w-full cursor-pointer rounded-md border bg-muted/30 p-3 text-left transition-colors hover:bg-muted/60"
                    >
                      <div className="flex items-center justify-between gap-2 mb-1.5">
                        <Badge variant="outline" className="text-[10px]">
                          {s.is_name}
                        </Badge>
                        {s.score !== undefined && (
                          <span className="text-xs text-muted-foreground tabular-nums">
                            {t("ticket.matchPct", {
                              n: Math.round((s.score || 0) * 100),
                            })}
                          </span>
                        )}
                      </div>
                      <div className="mb-1 text-xs text-muted-foreground line-clamp-2">
                        {s.problem_summary}
                      </div>
                      <div className="text-sm leading-relaxed text-foreground line-clamp-3">
                        {s.solution_text}
                      </div>
                    </button>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </AdminLayout>
  )
}

function InfoField({
  label,
  value,
}: {
  label: string
  value: React.ReactNode
}) {
  return (
    <div>
      <div className="mb-1 text-xs text-muted-foreground">{label}</div>
      <div className="text-sm text-foreground">{value}</div>
    </div>
  )
}

function MessageBubble({ m }: { m: TicketMessage }) {
  const isUser = m.sender === "user"
  const isAgent = m.sender === "agent"

  const bubbleClass = cn(
    "max-w-[82%] rounded-lg px-3.5 py-2.5 text-sm leading-relaxed whitespace-pre-wrap break-words",
    isUser && "bg-muted text-foreground",
    isAgent && "bg-primary text-primary-foreground",
    !isUser && !isAgent && "bg-accent text-accent-foreground"
  )

  return (
    <div
      className={cn("flex flex-col", isUser ? "items-start" : "items-end")}
    >
      <div className={bubbleClass}>{m.body}</div>
      <div
        className={cn(
          "mt-1 px-1 text-xs text-muted-foreground",
          !isUser && "text-right"
        )}
      >
        {m.sender} · {(m.created_at || "").slice(11, 16)}
      </div>
    </div>
  )
}

function ReplyForm({
  ticketId,
  textareaRef,
  onSent,
  t,
}: {
  ticketId: string
  textareaRef: React.RefObject<HTMLTextAreaElement | null>
  onSent: () => void
  t: TranslateFn
}) {
  const [submitting, setSubmitting] = React.useState(false)

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    const body = textareaRef.current?.value.trim() ?? ""
    if (!body) {
      toast.error(t("ticket.emptyMsg"))
      return
    }
    setSubmitting(true)
    try {
      await api.post(`/api/tickets/${ticketId}/messages`, {
        body,
        sender: "agent",
      })
      try {
        await api.post(`/api/tickets/${ticketId}/notify-message`, { body })
      } catch {
        /* non-fatal */
      }
      if (textareaRef.current) textareaRef.current.value = ""
      onSent()
    } catch (e) {
      toast.error(e instanceof Error ? e.message : t("ticket.failSend"))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <form
      onSubmit={onSubmit}
      className="flex items-end gap-2.5 border-t p-4"
    >
      <Textarea
        ref={textareaRef}
        placeholder={t("ticket.replyPlaceholder")}
        className="min-h-[60px] flex-1 resize-none"
        required
      />
      <Button type="submit" disabled={submitting}>
        <Send /> {t("ticket.send")}
      </Button>
    </form>
  )
}

function ManageStatusCard({
  ticket,
  staff,
  onUpdated,
  t,
  statusOptions,
}: {
  ticket: Ticket
  staff: StaffMember[]
  onUpdated: (status: string) => void
  t: TranslateFn
  statusOptions: ReadonlyArray<{ value: string; label: string }>
}) {
  const [status, setStatus] = React.useState(ticket.status)
  const [assignedTo, setAssignedTo] = React.useState(
    ticket.assigned_to || "none"
  )
  const [submitting, setSubmitting] = React.useState(false)

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setSubmitting(true)
    try {
      await api.patch(`/api/tickets/${ticket.id}/status`, {
        status,
        assigned_to: assignedTo === "none" ? null : assignedTo,
      })
      if (status === "resolved") {
        try {
          await api.post(`/api/tickets/${ticket.id}/notify-resolved`)
        } catch {
          /* non-fatal */
        }
      }
      onUpdated(status)
    } catch (e) {
      toast.error(e instanceof Error ? e.message : t("ticket.failUpdateStatus"))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>{t("ticket.manageStatus")}</CardTitle>
      </CardHeader>
      <CardContent>
        <form onSubmit={onSubmit} className="space-y-4">
          <div className="space-y-2">
            <Label>{t("table.status")}</Label>
            <Select
              value={status}
              onValueChange={(v) => setStatus(v as Ticket["status"])}
            >
              <SelectTrigger>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {statusOptions.map((o) => (
                  <SelectItem key={o.value} value={o.value}>
                    {o.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <div className="space-y-2">
            <Label>{t("ticket.assignTo")}</Label>
            <Select value={assignedTo} onValueChange={setAssignedTo}>
              <SelectTrigger>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="none">{t("ticket.unassigned")}</SelectItem>
                {staff.map((s) => (
                  <SelectItem key={s.id} value={s.id}>
                    {s.full_name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <Button type="submit" disabled={submitting} className="w-full">
            {t("ticket.updateStatus")}
          </Button>
          {status === "resolved" && (
            <p className="text-xs leading-relaxed text-muted-foreground">
              {t("ticket.resolvedHintPrefix")}
              <strong>{t("ticket.resolvedHintBold")}</strong>
              {t("ticket.resolvedHintSuffix")}
            </p>
          )}
        </form>
      </CardContent>
    </Card>
  )
}

function SaveSolutionCard({
  ticket,
  onSaved,
  t,
}: {
  ticket: Ticket
  onSaved: () => void
  t: TranslateFn
}) {
  const [text, setText] = React.useState("")
  const [submitting, setSubmitting] = React.useState(false)

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!text.trim()) {
      toast.error(t("ticket.solutionRequired"))
      return
    }
    setSubmitting(true)
    try {
      await api.post("/api/solutions/", {
        ticket_id: ticket.id,
        is_name: ticket.is_name,
        problem_summary: ticket.description,
        solution_text: text.trim(),
      })
      setText("")
      onSaved()
    } catch (e) {
      toast.error(e instanceof Error ? e.message : t("ticket.failSaveSolution"))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>{t("ticket.saveKb")}</CardTitle>
        <CardDescription>{t("ticket.saveKbDesc")}</CardDescription>
      </CardHeader>
      <CardContent>
        <form onSubmit={onSubmit} className="space-y-3">
          <div className="space-y-2">
            <Label>{t("ticket.solutionDesc")}</Label>
            <Textarea
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder={t("ticket.solutionPlaceholder")}
              className="min-h-[100px]"
            />
          </div>
          <Button type="submit" disabled={submitting}>
            <Save /> {t("ticket.saveKb")}
          </Button>
        </form>
      </CardContent>
    </Card>
  )
}
