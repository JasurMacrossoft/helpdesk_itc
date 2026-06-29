export type TicketStatus = "open" | "in_progress" | "resolved" | "closed"

export interface Ticket {
  id: string
  ticket_number: string
  employee_name: string
  organisation_name?: string | null
  phone?: string
  language?: string
  region?: string | null
  is_name: string
  system_name?: string | null
  description: string
  status: TicketStatus
  assigned_to?: string | null
  created_at: string
  resolved_by_user?: boolean | null
}

export interface TicketMessage {
  id: string
  ticket_id: string
  body: string
  sender: "user" | "agent" | "bot"
  created_at: string
}

export interface TicketList {
  items: Ticket[]
  total: number
  page: number
  page_size: number
}

export interface TicketStats {
  open?: number
  in_progress?: number
  resolved?: number
  closed?: number
  total?: number
}

export type StaffRole = "admin" | "agent" | "supervisor"

export interface StaffMember {
  id: string
  username: string
  full_name: string
  role: StaffRole
  is_active: boolean
  tg_user_id?: number | null
  tg_username?: string | null
  system_ids?: string[]
  regions?: string[]
}

export interface StaffList {
  items: StaffMember[]
  total: number
  page: number
  page_size: number
}

export interface System {
  id: string
  name: string
  group_id?: number | null
}

export interface Solution {
  id?: string
  ticket_id?: string
  is_name: string
  problem_summary: string
  solution_text: string
  score?: number
}

export interface TelegramGroup {
  group_id: number
  title?: string | null
  type?: string | null
  is_active?: boolean
  system_name?: string | null
  message_count: number
  last_message?: string | null
  last_seen_at?: string | null
}

export interface TelegramGroupMessage {
  id: string
  group_id: number
  user_id: number
  username?: string | null
  text: string
  created_at?: string
}

export interface Session {
  token: string
  full_name: string
  role: StaffRole
  staff_id: string
}
