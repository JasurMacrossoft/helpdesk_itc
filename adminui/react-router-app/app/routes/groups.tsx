import * as React from "react"
import { useSearchParams } from "react-router"
import { Radio, MessageSquare } from "lucide-react"
import { api } from "~/lib/api"
import type { TelegramGroup, TelegramGroupMessage } from "~/lib/types"
import { useFetch } from "~/lib/use-fetch"
import { useT } from "~/lib/i18n"
import { AdminLayout } from "~/components/layout/admin-layout"
import { Badge } from "~/components/ui/badge"
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "~/components/ui/card"
import { cn } from "~/lib/utils"

export default function GroupsPage() {
  const t = useT()
  const [searchParams, setSearchParams] = useSearchParams()
  const selected = searchParams.get("group_id") || ""

  React.useEffect(() => {
    document.title = t("groups.metaTitle")
  }, [t])

  const groupsQ = useFetch<TelegramGroup[]>(() =>
    api.get("/api/group-messages/groups")
  )
  const messagesQ = useFetch<TelegramGroupMessage[]>(
    () =>
      selected
        ? api.get(`/api/group-messages/by-group/${selected}`)
        : Promise.resolve<TelegramGroupMessage[]>([]),
    [selected]
  )

  const groups = groupsQ.data ?? []
  const messages = messagesQ.data ?? []

  const active = groups.find((g) => String(g.group_id) === selected)

  const chatRef = React.useRef<HTMLDivElement>(null)
  React.useEffect(() => {
    if (chatRef.current) chatRef.current.scrollTop = chatRef.current.scrollHeight
  }, [messages.length])

  const select = (id: number | string) => {
    const next = new URLSearchParams(searchParams)
    next.set("group_id", String(id))
    setSearchParams(next)
  }

  const groupCount =
    groups.length === 1
      ? t("groups.countOne", { n: groups.length })
      : t("groups.countMany", { n: groups.length })
  const mentionCount =
    messages.length === 1
      ? t("groups.mentionsOne", { n: messages.length })
      : t("groups.mentionsMany", { n: messages.length })

  return (
    <AdminLayout title={t("groups.title")} requireAdmin>
      <div className="grid h-[calc(100svh-140px)] grid-cols-1 gap-4 md:grid-cols-[300px_1fr]">
        <Card className="flex flex-col gap-0 overflow-hidden py-0">
          <CardHeader className="border-b py-4">
            <CardTitle>{t("groups.activeGroups")}</CardTitle>
            <CardDescription>{groupCount}</CardDescription>
          </CardHeader>
          <div className="flex-1 overflow-y-auto">
            {groupsQ.loading && (
              <div className="py-10 text-center text-sm text-muted-foreground">
                {t("common.loading")}
              </div>
            )}
            {!groupsQ.loading && groups.length === 0 && (
              <div className="px-4 py-10 text-center text-sm text-muted-foreground">
                {t("groups.noGroups")}
                <div className="mt-1 text-xs">
                  {t("groups.botMentionsHere")}
                </div>
              </div>
            )}
            {groups.map((g) => {
              const primary =
                g.system_name ||
                g.title ||
                t("groups.groupLabel", { id: g.group_id })
              const lastSeen = g.last_message || g.last_seen_at
              return (
                <button
                  key={g.group_id}
                  type="button"
                  onClick={() => select(g.group_id)}
                  className={cn(
                    "flex w-full flex-col gap-1 border-b px-4 py-3 text-left transition-colors last:border-b-0",
                    String(g.group_id) === selected
                      ? "bg-accent text-accent-foreground"
                      : "hover:bg-muted/60",
                    g.is_active === false && "opacity-60"
                  )}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="truncate text-sm font-medium">
                      {primary}
                    </span>
                    <Badge variant="secondary">{g.message_count}</Badge>
                  </div>
                  <div className="flex items-center gap-2 text-xs text-muted-foreground">
                    <span>{g.group_id}</span>
                    {lastSeen && (
                      <span>· {lastSeen.slice(0, 16).replace("T", " ")}</span>
                    )}
                  </div>
                </button>
              )
            })}
          </div>
        </Card>

        <Card className="flex flex-col gap-0 overflow-hidden py-0">
          {selected ? (
            <>
              <CardHeader className="border-b py-4">
                <CardTitle className="flex items-center gap-2">
                  {active?.system_name ||
                    active?.title ||
                    t("groups.groupLabel", { id: selected })}
                  <Badge variant="outline">{selected}</Badge>
                </CardTitle>
                <CardDescription>{mentionCount}</CardDescription>
              </CardHeader>
              <div
                ref={chatRef}
                className="flex flex-1 flex-col gap-3 overflow-y-auto p-5"
              >
                {messagesQ.loading && (
                  <div className="py-10 text-center text-sm text-muted-foreground">
                    {t("common.loading")}
                  </div>
                )}
                {!messagesQ.loading && messages.length === 0 && (
                  <EmptyState
                    icon={<MessageSquare className="size-10" />}
                    title={t("groups.noMentions")}
                    sub={t("groups.noMentionsSub")}
                  />
                )}
                {messages.map((m) => (
                  <div
                    key={m.id}
                    className="max-w-[75%] self-start rounded-lg border bg-muted/30 px-3.5 py-2.5"
                  >
                    <div className="mb-1 text-xs font-medium text-foreground">
                      {m.username ? `@${m.username}` : `user:${m.user_id}`}
                    </div>
                    <div className="whitespace-pre-wrap break-words text-sm text-foreground">
                      {m.text}
                    </div>
                    {m.created_at && (
                      <div className="mt-1 text-right text-xs text-muted-foreground">
                        {m.created_at.slice(0, 16).replace("T", " ")}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </>
          ) : (
            <CardContent className="flex flex-1 items-center justify-center p-10">
              <EmptyState
                icon={<Radio className="size-10" />}
                title={t("groups.selectGroup")}
                sub={t("groups.selectGroupSub")}
              />
            </CardContent>
          )}
        </Card>
      </div>
    </AdminLayout>
  )
}

function EmptyState({
  icon,
  title,
  sub,
}: {
  icon: React.ReactNode
  title: string
  sub: string
}) {
  return (
    <div className="flex flex-col items-center justify-center gap-2 text-center text-muted-foreground">
      <span className="opacity-40">{icon}</span>
      <div className="text-sm">{title}</div>
      <div className="text-xs">{sub}</div>
    </div>
  )
}
