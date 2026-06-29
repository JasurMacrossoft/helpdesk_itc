import * as React from "react"

export interface FetchState<T> {
  data: T | null
  error: string | null
  loading: boolean
  reload: () => void
}

export function useFetch<T>(
  fn: () => Promise<T>,
  deps: React.DependencyList = []
): FetchState<T> {
  const [data, setData] = React.useState<T | null>(null)
  const [error, setError] = React.useState<string | null>(null)
  const [loading, setLoading] = React.useState(true)
  const [nonce, setNonce] = React.useState(0)

  React.useEffect(() => {
    let cancelled = false
    setLoading(true)
    setError(null)
    fn()
      .then((v) => {
        if (!cancelled) {
          setData(v)
          setLoading(false)
        }
      })
      .catch((e) => {
        if (!cancelled) {
          setError(e instanceof Error ? e.message : String(e))
          setLoading(false)
        }
      })
    return () => {
      cancelled = true
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [nonce, ...deps])

  const reload = React.useCallback(() => setNonce((n) => n + 1), [])
  return { data, error, loading, reload }
}
