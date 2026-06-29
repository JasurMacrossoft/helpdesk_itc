import { type RouteConfig, index, route } from "@react-router/dev/routes"

export default [
  index("routes/home.tsx"),
  route("login", "routes/login.tsx"),
  route("dashboard", "routes/dashboard.tsx"),
  route("tickets", "routes/tickets._index.tsx"),
  route("tickets/:id", "routes/tickets.$id.tsx"),
  route("staff", "routes/staff.tsx"),
  route("systems", "routes/systems.tsx"),
  route("groups", "routes/groups.tsx"),
] satisfies RouteConfig
