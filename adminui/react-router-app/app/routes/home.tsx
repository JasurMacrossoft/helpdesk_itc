import { Navigate } from "react-router"
import { useSession } from "~/lib/auth"

export default function Home() {
  const session = useSession()
  return <Navigate to={session ? "/dashboard" : "/login"} replace />
}
