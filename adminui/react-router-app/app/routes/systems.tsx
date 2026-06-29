import * as React from "react"
import { Trash2, Plus, Pencil, MoreVertical } from "lucide-react"
import { toast } from "sonner"
import { api } from "~/lib/api"
import type { StaffList, StaffMember, System } from "~/lib/types"
import { useFetch } from "~/lib/use-fetch"
import { useT, type TranslateFn } from "~/lib/i18n"
import { AdminLayout } from "~/components/layout/admin-layout"
import { Button } from "~/components/ui/button"
import { Input } from "~/components/ui/input"
import { Label } from "~/components/ui/label"
import {
  Card,
  CardAction,
  CardContent,
  CardHeader,
  CardTitle,
} from "~/components/ui/card"
import {
  Avatar,
  AvatarFallback,
  AvatarGroup,
  AvatarGroupCount,
} from "~/components/ui/avatar"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "~/components/ui/dropdown-menu"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "~/components/ui/dialog"

const AVATAR_COLORS = [
  "bg-blue-500/15 text-blue-700 dark:text-blue-300",
  "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300",
  "bg-amber-500/15 text-amber-700 dark:text-amber-300",
  "bg-rose-500/15 text-rose-700 dark:text-rose-300",
  "bg-violet-500/15 text-violet-700 dark:text-violet-300",
  "bg-cyan-500/15 text-cyan-700 dark:text-cyan-300",
  "bg-orange-500/15 text-orange-700 dark:text-orange-300",
  "bg-fuchsia-500/15 text-fuchsia-700 dark:text-fuchsia-300",
]

const BLOB_COLORS = [
  "bg-rose-400",
  "bg-orange-400",
  "bg-emerald-400",
  "bg-cyan-400",
  "bg-blue-500",
  "bg-violet-500",
  "bg-fuchsia-500",
  "bg-lime-400",
]

function hashSeed(seed: string): number {
  let h = 0
  for (let i = 0; i < seed.length; i++) h = (h * 31 + seed.charCodeAt(i)) >>> 0
  return h
}

function initialsOf(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean)
  if (parts.length === 0) return "?"
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase()
  return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase()
}

function colorFor(seed: string): string {
  return AVATAR_COLORS[hashSeed(seed) % AVATAR_COLORS.length]
}

function blobFor(seed: string): string {
  return BLOB_COLORS[hashSeed(seed) % BLOB_COLORS.length]
}

export default function SystemsPage() {
  const t = useT()
  const systemsQ = useFetch<System[]>(() => api.get("/api/systems/"))
  const staffQ = useFetch<StaffList>(() =>
    api.get("/api/staff/", { page_size: 200 })
  )
  const systems = systemsQ.data ?? []
  const staff = staffQ.data?.items ?? []
  const [createOpen, setCreateOpen] = React.useState(false)
  const [editing, setEditing] = React.useState<System | null>(null)

  React.useEffect(() => {
    document.title = t("systems.metaTitle")
  }, [t])

  const responsibles = React.useMemo(() => {
    const map = new Map<string, StaffMember[]>()
    for (const s of staff) {
      for (const sid of s.system_ids ?? []) {
        const list = map.get(sid) ?? []
        list.push(s)
        map.set(sid, list)
      }
    }
    return map
  }, [staff])

  const onDelete = async (system: System) => {
    if (!window.confirm(t("systems.confirmDelete"))) return
    try {
      await api.delete(`/api/systems/${system.id}`)
      toast.success(t("systems.deleted"))
      systemsQ.reload()
    } catch (e) {
      toast.error(e instanceof Error ? e.message : t("systems.failDelete"))
    }
  }

  return (
    <AdminLayout title={t("systems.title")} requireAdmin>
      <div className="space-y-4">
        <div className="flex items-end justify-between gap-3">
          <div>
            <h2 className="text-base font-semibold leading-none">
              {t("systems.existingTitle")}
            </h2>
            <p className="mt-1.5 text-sm text-muted-foreground">
              {t("systems.existingDesc")}
            </p>
          </div>
          <Dialog open={createOpen} onOpenChange={setCreateOpen}>
            <DialogTrigger asChild>
              <Button size="sm">
                <Plus /> {t("systems.createTitle")}
              </Button>
            </DialogTrigger>
            <CreateSystemDialog
              onCreated={() => {
                toast.success(t("systems.created"))
                setCreateOpen(false)
                systemsQ.reload()
              }}
              t={t}
            />
          </Dialog>
        </div>

        {systemsQ.loading && (
          <div className="rounded-lg border py-10 text-center text-sm text-muted-foreground">
            {t("common.loading")}
          </div>
        )}
        {!systemsQ.loading && systems.length === 0 && (
          <div className="rounded-lg border py-10 text-center text-sm text-muted-foreground">
            {t("systems.noneConfigured")}
          </div>
        )}
        {systems.length > 0 && (
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
            {systems.map((s) => (
              <SystemCard
                key={s.id}
                system={s}
                staff={responsibles.get(s.id) ?? []}
                onEdit={() => setEditing(s)}
                onDelete={() => onDelete(s)}
                t={t}
              />
            ))}
          </div>
        )}
      </div>

      {editing && (
        <EditSystemDialog
          key={editing.id}
          system={editing}
          onClose={() => setEditing(null)}
          onSaved={() => {
            setEditing(null)
            toast.success(t("systems.updated"))
            systemsQ.reload()
          }}
          t={t}
        />
      )}
    </AdminLayout>
  )
}

function SystemCard({
  system,
  staff,
  onEdit,
  onDelete,
  t,
}: {
  system: System
  staff: StaffMember[]
  onEdit: () => void
  onDelete: () => void
  t: TranslateFn
}) {
  const MAX_AVATARS = 4
  const visible = staff.slice(0, MAX_AVATARS)
  const overflow = staff.length - visible.length
  const blob = blobFor(system.id)

  return (
    <Card className="relative">
      <div
        aria-hidden
        className="pointer-events-none absolute inset-0 select-none"
      >
        <div
          className={`absolute -top-12 -right-10 size-44 rounded-full ${blob} opacity-10 blur-3xl dark:opacity-[0.08]`}
        />
      </div>
      <CardHeader className="relative">
        <CardTitle className="truncate text-base">{system.name}</CardTitle>
        <CardAction>
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button
                variant="ghost"
                size="icon"
                className="size-7 text-muted-foreground data-[state=open]:bg-muted"
                aria-label={t("table.actions")}
              >
                <MoreVertical className="size-4" />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" className="w-36">
              <DropdownMenuItem onSelect={onEdit}>
                <Pencil /> {t("common.edit")}
              </DropdownMenuItem>
              <DropdownMenuSeparator />
              <DropdownMenuItem variant="destructive" onSelect={onDelete}>
                <Trash2 /> {t("common.delete")}
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </CardAction>
      </CardHeader>
      <CardContent className="relative space-y-4">
        <div className="space-y-1">
          <div className="text-xs font-medium text-muted-foreground">
            {t("systems.telegramGroupId")}
          </div>
          <div className="text-sm text-foreground">
            {system.group_id ?? t("systems.noneShort")}
          </div>
        </div>
        <div className="space-y-1.5">
          <div className="text-xs font-medium text-muted-foreground">
            {t("systems.responsibleStaff")}
          </div>
          {staff.length === 0 ? (
            <div className="text-sm text-muted-foreground">
              {t("systems.noResponsible")}
            </div>
          ) : (
            <AvatarGroup>
              {visible.map((s) => (
                <Avatar key={s.id} title={s.full_name}>
                  <AvatarFallback
                    className={colorFor(s.id) + " font-medium"}
                  >
                    {initialsOf(s.full_name)}
                  </AvatarFallback>
                </Avatar>
              ))}
              {overflow > 0 && <AvatarGroupCount>+{overflow}</AvatarGroupCount>}
            </AvatarGroup>
          )}
        </div>
      </CardContent>
    </Card>
  )
}

function CreateSystemDialog({
  onCreated,
  t,
}: {
  onCreated: () => void
  t: TranslateFn
}) {
  const [name, setName] = React.useState("")
  const [groupId, setGroupId] = React.useState("")
  const [submitting, setSubmitting] = React.useState(false)

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setSubmitting(true)
    try {
      const payload: Record<string, unknown> = { name }
      if (groupId.trim()) {
        const n = Number(groupId.trim())
        if (Number.isNaN(n)) {
          toast.error(t("systems.groupIdNumber"))
          setSubmitting(false)
          return
        }
        payload.group_id = n
      }
      await api.post("/api/systems/", payload)
      setName("")
      setGroupId("")
      onCreated()
    } catch (e) {
      toast.error(e instanceof Error ? e.message : t("systems.failCreate"))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <DialogContent>
      <DialogHeader>
        <DialogTitle>{t("systems.createTitle")}</DialogTitle>
        <DialogDescription>{t("systems.createDesc")}</DialogDescription>
      </DialogHeader>
      <form onSubmit={onSubmit} className="space-y-4">
        <div className="space-y-2">
          <Label>{t("table.name")}</Label>
          <Input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder={t("systems.namePh")}
            required
          />
        </div>
        <div className="space-y-2">
          <Label>{t("systems.telegramGroupId")}</Label>
          <Input
            value={groupId}
            onChange={(e) => setGroupId(e.target.value)}
            placeholder={t("systems.groupIdPh")}
          />
        </div>
        <DialogFooter>
          <Button type="submit" disabled={submitting}>
            <Plus /> {t("common.create")}
          </Button>
        </DialogFooter>
      </form>
    </DialogContent>
  )
}

function EditSystemDialog({
  system,
  onClose,
  onSaved,
  t,
}: {
  system: System
  onClose: () => void
  onSaved: () => void
  t: TranslateFn
}) {
  const [name, setName] = React.useState(system.name)
  const [groupId, setGroupId] = React.useState(
    system.group_id ? String(system.group_id) : ""
  )
  const [submitting, setSubmitting] = React.useState(false)

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setSubmitting(true)
    try {
      const payload: Record<string, unknown> = { name }
      if (groupId.trim()) {
        const n = Number(groupId.trim())
        if (Number.isNaN(n)) {
          toast.error(t("systems.groupIdNumber"))
          setSubmitting(false)
          return
        }
        payload.group_id = n
      } else {
        payload.group_id = null
      }
      await api.patch(`/api/systems/${system.id}`, payload)
      onSaved()
    } catch (e) {
      toast.error(e instanceof Error ? e.message : t("systems.failUpdate"))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <Dialog open onOpenChange={(o) => !o && onClose()}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{t("systems.editTitle")}</DialogTitle>
          <DialogDescription>{t("systems.editDesc")}</DialogDescription>
        </DialogHeader>
        <form onSubmit={onSubmit} className="space-y-4">
          <div className="space-y-2">
            <Label>{t("table.name")}</Label>
            <Input
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
            />
          </div>
          <div className="space-y-2">
            <Label>{t("systems.telegramGroupId")}</Label>
            <Input
              value={groupId}
              onChange={(e) => setGroupId(e.target.value)}
              placeholder={t("systems.groupIdPh")}
            />
          </div>
          <DialogFooter>
            <Button type="button" variant="outline" onClick={onClose}>
              {t("common.cancel")}
            </Button>
            <Button type="submit" disabled={submitting}>
              {t("staff.saveChanges")}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
