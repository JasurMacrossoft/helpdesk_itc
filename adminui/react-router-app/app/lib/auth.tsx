import * as React from "react"
import type { Session } from "./types"

const SESSION_KEY = "helpdesk_admin_session"

export function getSession(): Session | null {
  if (typeof window === "undefined") return null
  try {
    const raw = localStorage.getItem(SESSION_KEY)
    return raw ? (JSON.parse(raw) as Session) : null
  } catch {
    return null
  }
}

export function setSession(s: Session) {
  if (typeof window === "undefined") return
  localStorage.setItem(SESSION_KEY, JSON.stringify(s))
  window.dispatchEvent(new CustomEvent("helpdesk:session-change"))
}

export function clearSession() {
  if (typeof window === "undefined") return
  localStorage.removeItem(SESSION_KEY)
  window.dispatchEvent(new CustomEvent("helpdesk:session-change"))
}

export function getToken(): string | null {
  return getSession()?.token ?? null
}

export function useSession(): Session | null {
  const [session, setState] = React.useState<Session | null>(() => getSession())
  React.useEffect(() => {
    const handler = () => setState(getSession())
    window.addEventListener("helpdesk:session-change", handler)
    window.addEventListener("storage", handler)
    return () => {
      window.removeEventListener("helpdesk:session-change", handler)
      window.removeEventListener("storage", handler)
    }
  }, [])
  return session
}
