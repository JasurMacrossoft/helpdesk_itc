import {
  Links,
  Meta,
  Outlet,
  Scripts,
  ScrollRestoration,
  isRouteErrorResponse,
} from "react-router"

import type { Route } from "./+types/root"
import "./app.css"
import { ThemeProvider, themeInitScript } from "~/lib/theme"
import { LocaleProvider, localeInitScript, useT } from "~/lib/i18n"
import { Toaster } from "~/components/ui/sonner"

export function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="uz" suppressHydrationWarning>
      <head>
        <meta charSet="utf-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        <title>HelpDesk Admin</title>
        <script dangerouslySetInnerHTML={{ __html: themeInitScript }} />
        <script dangerouslySetInnerHTML={{ __html: localeInitScript }} />
        <Meta />
        <Links />
      </head>
      <body className="bg-background text-foreground min-h-svh antialiased">
        {children}
        <ScrollRestoration />
        <Scripts />
      </body>
    </html>
  )
}

export default function App() {
  return (
    <LocaleProvider>
      <ThemeProvider>
        <Outlet />
        <Toaster position="top-right" richColors closeButton />
      </ThemeProvider>
    </LocaleProvider>
  )
}

export function ErrorBoundary(props: Route.ErrorBoundaryProps) {
  return (
    <LocaleProvider>
      <ErrorBoundaryContent {...props} />
    </LocaleProvider>
  )
}

function ErrorBoundaryContent({ error }: Route.ErrorBoundaryProps) {
  const t = useT()
  let message = t("errors.oops")
  let details = t("errors.unexpected")
  let stack: string | undefined

  if (isRouteErrorResponse(error)) {
    message = error.status === 404 ? t("errors.notFoundTitle") : t("errors.errorTitle")
    details =
      error.status === 404
        ? t("errors.notFoundBody")
        : error.statusText || details
  } else if (import.meta.env.DEV && error && error instanceof Error) {
    details = error.message
    stack = error.stack
  }

  return (
    <main className="container mx-auto p-4 pt-16">
      <h1 className="text-2xl font-semibold mb-2">{message}</h1>
      <p className="text-muted-foreground">{details}</p>
      {stack && (
        <pre className="w-full overflow-x-auto p-4 mt-4 bg-muted rounded-md">
          <code>{stack}</code>
        </pre>
      )}
    </main>
  )
}
