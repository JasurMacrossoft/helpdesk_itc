import { API_BASE } from "./constants"
import { getToken, clearSession } from "./auth"

export class ApiError extends Error {
  status: number
  constructor(message: string, status: number) {
    super(message)
    this.status = status
  }
}

function buildUrl(path: string, params?: Record<string, unknown>) {
  const url = new URL(
    path.startsWith("http") ? path : `${API_BASE}${path}`,
    typeof window !== "undefined" ? window.location.origin : "http://localhost"
  )
  if (params) {
    for (const [k, v] of Object.entries(params)) {
      if (v === undefined || v === null || v === "") continue
      if (Array.isArray(v)) {
        for (const item of v) url.searchParams.append(k, String(item))
      } else {
        url.searchParams.set(k, String(v))
      }
    }
  }
  return url.toString()
}

async function request<T>(
  method: string,
  path: string,
  opts: { params?: Record<string, unknown>; body?: unknown; form?: URLSearchParams } = {}
): Promise<T> {
  const token = getToken()
  const headers: Record<string, string> = {}
  if (token) headers["Authorization"] = `Bearer ${token}`

  let body: BodyInit | undefined
  if (opts.form) {
    headers["Content-Type"] = "application/x-www-form-urlencoded"
    body = opts.form
  } else if (opts.body !== undefined) {
    headers["Content-Type"] = "application/json"
    body = JSON.stringify(opts.body)
  }

  const res = await fetch(buildUrl(path, opts.params), {
    method,
    headers,
    body,
  })

  if (res.status === 401) {
    clearSession()
    if (typeof window !== "undefined" && !window.location.pathname.startsWith("/login")) {
      window.location.href = "/login"
    }
    throw new ApiError("Unauthorized", 401)
  }

  if (!res.ok) {
    let msg = res.statusText
    try {
      const data = await res.json()
      if (typeof data === "object" && data && "detail" in data) {
        msg = typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail)
      }
    } catch {}
    throw new ApiError(msg || `Error ${res.status}`, res.status)
  }

  if (res.status === 204) return undefined as T
  const contentType = res.headers.get("content-type") || ""
  if (contentType.includes("application/json")) return (await res.json()) as T
  return (await res.text()) as unknown as T
}

export const api = {
  get: <T>(path: string, params?: Record<string, unknown>) =>
    request<T>("GET", path, { params }),
  post: <T>(path: string, body?: unknown) => request<T>("POST", path, { body }),
  patch: <T>(path: string, body?: unknown) =>
    request<T>("PATCH", path, { body }),
  delete: <T>(path: string) => request<T>("DELETE", path),
  postForm: <T>(path: string, form: URLSearchParams) =>
    request<T>("POST", path, { form }),
}
