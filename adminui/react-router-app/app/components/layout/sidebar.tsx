import { NavLink, Link } from "react-router"
import {
  LayoutDashboard,
  Inbox,
  Cog,
  Users,
  MessageSquare,
  LogOut,
  Headphones,
} from "lucide-react"
import { cn } from "~/lib/utils"
import { useSession, clearSession } from "~/lib/auth"
import { Button } from "~/components/ui/button"
import { useT, type TranslateFn } from "~/lib/i18n"

interface NavEntry {
  to: string
  labelKey: Parameters<TranslateFn>[0]
  icon: React.ComponentType<{ className?: string }>
  matchPrefix?: string
}

const mainNav: NavEntry[] = [
  { to: "/dashboard", labelKey: "nav.dashboard", icon: LayoutDashboard },
  { to: "/tickets", labelKey: "nav.tickets", icon: Inbox, matchPrefix: "/tickets" },
]

const adminNav: NavEntry[] = [
  { to: "/systems", labelKey: "nav.systems", icon: Cog },
  { to: "/staff", labelKey: "nav.staff", icon: Users },
  { to: "/groups", labelKey: "nav.groups", icon: MessageSquare },
]

export function Sidebar() {
  const session = useSession()
  const t = useT()
  const isAdmin = session?.role === "admin"
  const initial = (session?.full_name || "?").charAt(0).toUpperCase()

  const handleLogout = () => {
    clearSession()
    window.location.href = "/login"
  }

  const roleLabel = session?.role === "admin"
    ? t("staff.roleAdmin")
    : session?.role === "agent"
      ? t("staff.roleAgent")
      : t("common.dash")

  return (
    <aside className="fixed inset-y-0 left-0 z-40 flex w-60 flex-col border-r bg-sidebar text-sidebar-foreground">
      <div className="flex h-14 items-center gap-2 border-b px-4">
        <Link to="/dashboard" className="flex items-center gap-2">
          <div className="flex size-7 items-center justify-center rounded-md bg-primary text-primary-foreground">
            <Headphones className="size-4" />
          </div>
          <div className="text-sm font-semibold">{t("app.name")}</div>
        </Link>
      </div>

      <nav className="flex-1 overflow-y-auto p-2">
        <NavSection label={t("nav.main")} items={mainNav} />
        {isAdmin && <NavSection label={t("nav.admin")} items={adminNav} />}
      </nav>

      <div className="border-t p-3 space-y-2">
        <div className="flex items-center gap-2 rounded-md px-2 py-1.5">
          <div className="flex size-8 items-center justify-center rounded-full bg-muted text-sm font-medium">
            {initial}
          </div>
          <div className="min-w-0 flex-1">
            <div className="text-sm font-medium truncate">
              {session?.full_name || t("common.dash")}
            </div>
            <div className="text-xs text-muted-foreground">{roleLabel}</div>
          </div>
        </div>
        <Button
          variant="outline"
          size="sm"
          onClick={handleLogout}
          className="w-full justify-start"
        >
          <LogOut /> {t("nav.signOut")}
        </Button>
      </div>
    </aside>
  )
}

function NavSection({ label, items }: { label: string; items: NavEntry[] }) {
  const t = useT()
  return (
    <div className="mb-2">
      <div className="px-2 pt-2 pb-1 text-xs font-medium text-muted-foreground">
        {label}
      </div>
      <div className="flex flex-col gap-0.5">
        {items.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            className={({ isActive }) => {
              const active =
                isActive ||
                (item.matchPrefix &&
                  typeof window !== "undefined" &&
                  window.location.pathname.startsWith(item.matchPrefix))
              return cn(
                "flex items-center gap-2.5 rounded-md px-2 py-1.5 text-sm transition-colors",
                active
                  ? "bg-sidebar-accent text-sidebar-accent-foreground font-medium"
                  : "text-muted-foreground hover:bg-sidebar-accent/60 hover:text-sidebar-accent-foreground"
              )
            }}
            end={item.to === "/dashboard"}
          >
            <item.icon className="size-4" />
            <span>{t(item.labelKey)}</span>
          </NavLink>
        ))}
      </div>
    </div>
  )
}
