import * as React from "react"
import { useSearchParams } from "react-router"
import { Pencil, UserPlus } from "lucide-react"
import { toast } from "sonner"
import { api } from "~/lib/api"
import type { StaffList, StaffMember, StaffRole, System } from "~/lib/types"
import { useFetch } from "~/lib/use-fetch"
import { UZ_REGIONS } from "~/lib/constants"
import { useT, type TranslateFn } from "~/lib/i18n"
import { AdminLayout } from "~/components/layout/admin-layout"
import {
  PAGE_SIZE_OPTIONS,
  TablePagination,
} from "~/components/table-pagination"
import { Badge } from "~/components/ui/badge"
import { Button } from "~/components/ui/button"
import { Input } from "~/components/ui/input"
import { Label } from "~/components/ui/label"
import { Checkbox } from "~/components/ui/checkbox"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "~/components/ui/table"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "~/components/ui/select"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "~/components/ui/dialog"

const DEFAULT_PAGE_SIZE = 20

export default function StaffPage() {
  const t = useT()
  const [searchParams, setSearchParams] = useSearchParams()
  const page = Math.max(1, Number(searchParams.get("page") || 1))
  const pageSize = (() => {
    const raw = Number(searchParams.get("page_size") || DEFAULT_PAGE_SIZE)
    return PAGE_SIZE_OPTIONS.includes(raw as (typeof PAGE_SIZE_OPTIONS)[number])
      ? raw
      : DEFAULT_PAGE_SIZE
  })()

  const staffQ = useFetch<StaffList>(
    () => api.get("/api/staff/", { page, page_size: pageSize }),
    [page, pageSize]
  )
  const systemsQ = useFetch<System[]>(() => api.get("/api/systems/"))
  const [editing, setEditing] = React.useState<StaffMember | null>(null)
  const [createOpen, setCreateOpen] = React.useState(false)

  const staff = staffQ.data?.items ?? []
  const total = staffQ.data?.total ?? 0
  const systems = systemsQ.data ?? []

  const patch = (updates: Record<string, string | undefined>) => {
    const next = new URLSearchParams(searchParams)
    for (const [k, v] of Object.entries(updates)) {
      if (v === undefined || v === "") next.delete(k)
      else next.set(k, v)
    }
    setSearchParams(next)
  }

  React.useEffect(() => {
    document.title = t("staff.metaTitle")
  }, [t])

  const roleLabel = (r: string) =>
    r === "admin"
      ? t("staff.roleAdmin")
      : r === "agent"
        ? t("staff.roleAgent")
        : r === "supervisor"
          ? t("staff.roleSupervisor")
          : r

  const roleBadgeVariant = (r: string) =>
    r === "admin" ? "default" : r === "supervisor" ? "outline" : "secondary"

  return (
    <AdminLayout title={t("staff.title")} requireAdmin>
      <div className="space-y-3">
        <div className="flex items-end justify-between gap-3">
          <div>
            <h2 className="text-base font-semibold leading-none">
              {t("staff.teamMembers")}
            </h2>
            <p className="mt-1.5 text-sm text-muted-foreground">
              {t("staff.teamMembersDesc")}
            </p>
          </div>
          <Dialog open={createOpen} onOpenChange={setCreateOpen}>
            <DialogTrigger asChild>
              <Button size="sm">
                <UserPlus /> {t("staff.addMember")}
              </Button>
            </DialogTrigger>
            <CreateStaffDialog
              systems={systems}
              onCreated={() => {
                toast.success(t("staff.created"))
                setCreateOpen(false)
                staffQ.reload()
              }}
              t={t}
            />
          </Dialog>
        </div>
        <div className="overflow-hidden rounded-lg border">
          <Table>
            <TableHeader className="bg-muted">
              <TableRow>
                <TableHead>{t("table.name")}</TableHead>
                <TableHead>{t("table.username")}</TableHead>
                <TableHead>{t("table.role")}</TableHead>
                <TableHead>{t("table.telegram")}</TableHead>
                <TableHead>{t("table.systems")}</TableHead>
                <TableHead>{t("table.regions")}</TableHead>
                <TableHead>{t("table.status")}</TableHead>
                <TableHead />
              </TableRow>
            </TableHeader>
            <TableBody>
              {staffQ.loading && (
                <TableRow>
                  <TableCell
                    colSpan={8}
                    className="text-muted-foreground py-10 text-center"
                  >
                    {t("common.loading")}
                  </TableCell>
                </TableRow>
              )}
              {!staffQ.loading && staff.length === 0 && (
                <TableRow>
                  <TableCell
                    colSpan={8}
                    className="text-muted-foreground py-10 text-center"
                  >
                    {t("staff.noStaff")}
                  </TableCell>
                </TableRow>
              )}
              {staff.map((s) => (
                <TableRow key={s.id}>
                  <TableCell className="font-medium">{s.full_name}</TableCell>
                  <TableCell className="text-xs text-muted-foreground">
                    {s.username}
                  </TableCell>
                  <TableCell>
                    <Badge variant={roleBadgeVariant(s.role)}>
                      {roleLabel(s.role)}
                    </Badge>
                  </TableCell>
                  <TableCell className="text-xs text-muted-foreground">
                    {s.tg_username && <>@{s.tg_username}</>}
                    {s.tg_user_id && (
                      <span>
                        {s.tg_username ? " · " : ""}
                        {s.tg_user_id}
                      </span>
                    )}
                    {!s.tg_username && !s.tg_user_id && <>{t("common.dash")}</>}
                  </TableCell>
                  <TableCell className="max-w-[200px]">
                    <div className="flex flex-wrap gap-1">
                      {(s.system_ids ?? [])
                        .map((sid) => systems.find((sys) => sys.id === sid))
                        .filter(Boolean)
                        .map((sys) => (
                          <Badge
                            key={sys!.id}
                            variant="secondary"
                            className="font-normal"
                          >
                            {sys!.name}
                          </Badge>
                        ))}
                      {(s.system_ids ?? []).length === 0 && (
                        <span className="text-xs text-muted-foreground">
                          {t("common.dash")}
                        </span>
                      )}
                    </div>
                  </TableCell>
                  <TableCell className="max-w-[180px]">
                    <div className="flex flex-wrap gap-1">
                      {(s.regions ?? []).slice(0, 3).map((r) => (
                        <Badge
                          key={r}
                          variant="outline"
                          className="font-normal"
                        >
                          {r}
                        </Badge>
                      ))}
                      {(s.regions ?? []).length > 3 && (
                        <span className="text-xs text-muted-foreground">
                          +{(s.regions ?? []).length - 3}
                        </span>
                      )}
                      {(s.regions ?? []).length === 0 && (
                        <span className="text-xs text-muted-foreground">
                          {t("common.dash")}
                        </span>
                      )}
                    </div>
                  </TableCell>
                  <TableCell>
                    {s.is_active ? (
                      <Badge variant="outline">{t("staff.active")}</Badge>
                    ) : (
                      <Badge
                        variant="outline"
                        className="text-muted-foreground"
                      >
                        {t("staff.inactive")}
                      </Badge>
                    )}
                  </TableCell>
                  <TableCell className="text-right">
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => setEditing(s)}
                    >
                      <Pencil /> {t("common.edit")}
                    </Button>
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
          onPageChange={(p) => patch({ page: p === 1 ? undefined : String(p) })}
          onPageSizeChange={(s) =>
            patch({
              page_size:
                s === DEFAULT_PAGE_SIZE ? undefined : String(s),
              page: undefined,
            })
          }
          id="staff"
        />
      </div>

      {editing && (
        <EditStaffDialog
          key={editing.id}
          member={editing}
          systems={systems}
          onClose={() => setEditing(null)}
          onSaved={() => {
            setEditing(null)
            toast.success(t("staff.updated"))
            staffQ.reload()
          }}
          t={t}
        />
      )}
    </AdminLayout>
  )
}

function CreateStaffDialog({
  systems,
  onCreated,
  t,
}: {
  systems: System[]
  onCreated: () => void
  t: TranslateFn
}) {
  const [fullName, setFullName] = React.useState("")
  const [username, setUsername] = React.useState("")
  const [password, setPassword] = React.useState("")
  const [role, setRole] = React.useState<StaffRole>("agent")
  const [tgUserId, setTgUserId] = React.useState("")
  const [tgUsername, setTgUsername] = React.useState("")
  const [systemIds, setSystemIds] = React.useState<string[]>([])
  const [regions, setRegions] = React.useState<string[]>([])
  const [submitting, setSubmitting] = React.useState(false)

  const toggle = <T,>(v: T, arr: T[], setArr: (next: T[]) => void) =>
    setArr(arr.includes(v) ? arr.filter((x) => x !== v) : [...arr, v])

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setSubmitting(true)
    try {
      const payload: Record<string, unknown> = {
        username,
        password,
        full_name: fullName,
        role,
        system_ids: systemIds,
        regions,
      }
      if (tgUserId.trim()) {
        const n = Number(tgUserId.trim())
        if (Number.isNaN(n)) {
          toast.error(t("staff.tgUserIdNumber"))
          setSubmitting(false)
          return
        }
        payload.tg_user_id = n
      }
      if (tgUsername.trim())
        payload.tg_username = tgUsername.trim().replace(/^@/, "")
      await api.post("/api/staff/", payload)
      onCreated()
    } catch (e) {
      toast.error(e instanceof Error ? e.message : t("staff.failCreate"))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <DialogContent className="sm:max-w-2xl">
      <DialogHeader>
        <DialogTitle>{t("staff.addMember")}</DialogTitle>
        <DialogDescription>{t("staff.addMemberDesc")}</DialogDescription>
      </DialogHeader>
      <form onSubmit={onSubmit} className="space-y-4">
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <div className="space-y-2">
            <Label>{t("staff.fullName")}</Label>
            <Input
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder={t("staff.fullNamePh")}
              required
            />
          </div>
          <div className="space-y-2">
            <Label>{t("table.username")}</Label>
            <Input
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder={t("staff.usernamePh")}
              required
            />
          </div>
          <div className="space-y-2">
            <Label>{t("login.password")}</Label>
            <Input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder={t("staff.passwordPh")}
              minLength={8}
              required
            />
          </div>
          <div className="space-y-2">
            <Label>{t("table.role")}</Label>
            <Select
              value={role}
              onValueChange={(v) => setRole(v as StaffRole)}
            >
              <SelectTrigger>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="agent">{t("staff.roleAgent")}</SelectItem>
                <SelectItem value="supervisor">
                  {t("staff.roleSupervisor")}
                </SelectItem>
                <SelectItem value="admin">{t("staff.roleAdmin")}</SelectItem>
              </SelectContent>
            </Select>
          </div>
          <div className="space-y-2">
            <Label>{t("staff.tgUserId")}</Label>
            <Input
              type="number"
              value={tgUserId}
              onChange={(e) => setTgUserId(e.target.value)}
              placeholder={t("staff.tgUserIdPh")}
            />
          </div>
          <div className="space-y-2">
            <Label>{t("staff.tgUsername")}</Label>
            <Input
              value={tgUsername}
              onChange={(e) => setTgUsername(e.target.value)}
              placeholder={t("staff.tgUsernamePh")}
            />
          </div>
        </div>
        <div className="space-y-2">
          <Label>{t("staff.systemsRespFor")}</Label>
          <CheckList
            emptyText={t("staff.noSystemsConfigured")}
            items={systems.map((s) => ({ value: s.id, label: s.name }))}
            selected={systemIds}
            onToggle={(v) => toggle(v, systemIds, setSystemIds)}
          />
        </div>
        <div className="space-y-2">
          <Label>{t("staff.regionsRespFor")}</Label>
          <CheckList
            items={UZ_REGIONS.map((r) => ({ value: r, label: r }))}
            selected={regions}
            onToggle={(v) => toggle(v, regions, setRegions)}
          />
        </div>
        <DialogFooter>
          <Button type="submit" disabled={submitting}>
            <UserPlus /> {t("staff.addBtn")}
          </Button>
        </DialogFooter>
      </form>
    </DialogContent>
  )
}

function EditStaffDialog({
  member,
  systems,
  onClose,
  onSaved,
  t,
}: {
  member: StaffMember
  systems: System[]
  onClose: () => void
  onSaved: () => void
  t: TranslateFn
}) {
  const [fullName, setFullName] = React.useState(member.full_name)
  const [role, setRole] = React.useState<StaffRole>(member.role)
  const [password, setPassword] = React.useState("")
  const [tgUserId, setTgUserId] = React.useState(
    member.tg_user_id ? String(member.tg_user_id) : ""
  )
  const [tgUsername, setTgUsername] = React.useState(member.tg_username || "")
  const [isActive, setIsActive] = React.useState(member.is_active)
  const [systemIds, setSystemIds] = React.useState<string[]>(
    member.system_ids ?? []
  )
  const [regions, setRegions] = React.useState<string[]>(member.regions ?? [])
  const [submitting, setSubmitting] = React.useState(false)

  const toggle = <T,>(v: T, arr: T[], setArr: (next: T[]) => void) =>
    setArr(arr.includes(v) ? arr.filter((x) => x !== v) : [...arr, v])

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setSubmitting(true)
    try {
      const payload: Record<string, unknown> = {
        full_name: fullName,
        role,
        is_active: isActive,
        system_ids: systemIds,
        regions,
      }
      if (password.trim()) payload.password = password.trim()
      if (tgUserId.trim()) {
        const n = Number(tgUserId.trim())
        if (Number.isNaN(n)) {
          toast.error(t("staff.tgUserIdNumber"))
          setSubmitting(false)
          return
        }
        payload.tg_user_id = n
      }
      if (tgUsername.trim())
        payload.tg_username = tgUsername.trim().replace(/^@/, "")
      await api.patch(`/api/staff/${member.id}`, payload)
      onSaved()
    } catch (e) {
      toast.error(e instanceof Error ? e.message : t("staff.failUpdate"))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <Dialog open onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="sm:max-w-2xl">
        <DialogHeader>
          <DialogTitle>{t("staff.editTitle")}</DialogTitle>
          <DialogDescription>{t("staff.editDesc")}</DialogDescription>
        </DialogHeader>
        <form onSubmit={onSubmit} className="space-y-4">
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <div className="space-y-2">
              <Label>{t("staff.fullName")}</Label>
              <Input
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                required
              />
            </div>
            <div className="space-y-2">
              <Label>{t("table.role")}</Label>
              <Select
                value={role}
                onValueChange={(v) => setRole(v as StaffRole)}
              >
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="agent">{t("staff.roleAgent")}</SelectItem>
                  <SelectItem value="supervisor">
                    {t("staff.roleSupervisor")}
                  </SelectItem>
                  <SelectItem value="admin">{t("staff.roleAdmin")}</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>
          <div className="space-y-2">
            <Label>
              {t("staff.newPassword")}{" "}
              <span className="font-normal text-muted-foreground">
                {t("staff.leaveBlankNote")}
              </span>
            </Label>
            <Input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              minLength={8}
              placeholder={t("staff.leaveBlankPh")}
            />
          </div>
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <div className="space-y-2">
              <Label>{t("staff.tgUserId")}</Label>
              <Input
                type="number"
                value={tgUserId}
                onChange={(e) => setTgUserId(e.target.value)}
              />
            </div>
            <div className="space-y-2">
              <Label>{t("staff.tgUsername")}</Label>
              <Input
                value={tgUsername}
                onChange={(e) => setTgUsername(e.target.value)}
              />
            </div>
          </div>
          <div className="space-y-2">
            <Label>{t("table.status")}</Label>
            <Select
              value={isActive ? "true" : "false"}
              onValueChange={(v) => setIsActive(v === "true")}
            >
              <SelectTrigger>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="true">{t("staff.active")}</SelectItem>
                <SelectItem value="false">{t("staff.inactive")}</SelectItem>
              </SelectContent>
            </Select>
          </div>
          <div className="space-y-2">
            <Label>{t("staff.systemsRespFor")}</Label>
            <CheckList
              emptyText={t("staff.noSystemsConfigured")}
              items={systems.map((s) => ({ value: s.id, label: s.name }))}
              selected={systemIds}
              onToggle={(v) => toggle(v, systemIds, setSystemIds)}
            />
          </div>
          <div className="space-y-2">
            <Label>{t("staff.regionsRespFor")}</Label>
            <CheckList
              items={UZ_REGIONS.map((r) => ({ value: r, label: r }))}
              selected={regions}
              onToggle={(v) => toggle(v, regions, setRegions)}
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

function CheckList({
  items,
  selected,
  onToggle,
  emptyText,
}: {
  items: { value: string; label: string }[]
  selected: string[]
  onToggle: (value: string) => void
  emptyText?: string
}) {
  if (items.length === 0 && emptyText) {
    return (
      <div className="rounded-md border p-3 text-xs text-muted-foreground">
        {emptyText}
      </div>
    )
  }
  return (
    <div className="max-h-[140px] space-y-2 overflow-y-auto rounded-md border p-3">
      {items.map((it) => (
        <label
          key={it.value}
          className="flex cursor-pointer items-center gap-2 text-sm"
        >
          <Checkbox
            checked={selected.includes(it.value)}
            onCheckedChange={() => onToggle(it.value)}
          />
          <span className="leading-none">{it.label}</span>
        </label>
      ))}
    </div>
  )
}
