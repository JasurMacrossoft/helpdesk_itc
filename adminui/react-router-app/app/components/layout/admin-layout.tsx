import * as React from "react"
import { Navigate } from "react-router"
import { useSession } from "~/lib/auth"
import { Sidebar } from "./sidebar"
import { Topbar } from "./topbar"

export function AdminLayout({
  title,
  actions,
  children,
  requireAdmin,
}: {
  title: React.ReactNode
  actions?: React.ReactNode
  children: React.ReactNode
  requireAdmin?: boolean
}) {
  const session = useSession()

  if (!session) {
    return <Navigate to="/login" replace />
  }
  if (requireAdmin && session.role !== "admin") {
    return <Navigate to="/dashboard" replace />
  }

  return (
    <div className="min-h-svh flex bg-background text-foreground">
      <Sidebar />
      <div className="flex-1 ml-60 flex flex-col min-w-0">
        <Topbar title={title} actions={actions} />
        <main className="flex-1 p-6">{children}</main>
      </div>
    </div>
  )
}
