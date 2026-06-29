import { Label } from "~/components/ui/label"
import {
  Pagination,
  PaginationContent,
  PaginationEllipsis,
  PaginationItem,
  PaginationLink,
} from "~/components/ui/pagination"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "~/components/ui/select"
import { useT } from "~/lib/i18n"

export const PAGE_SIZE_OPTIONS = [10, 20, 50, 100] as const

function pageNumbers(current: number, total: number): (number | "gap")[] {
  if (total <= 7) return Array.from({ length: total }, (_, i) => i + 1)
  const items: (number | "gap")[] = [1]
  const start = Math.max(2, current - 1)
  const end = Math.min(total - 1, current + 1)
  if (start > 2) items.push("gap")
  for (let i = start; i <= end; i++) items.push(i)
  if (end < total - 1) items.push("gap")
  items.push(total)
  return items
}

export function TablePagination({
  page,
  pageSize,
  total,
  onPageChange,
  onPageSizeChange,
  pageSizeOptions = PAGE_SIZE_OPTIONS as readonly number[],
  id,
}: {
  page: number
  pageSize: number
  total: number
  onPageChange: (page: number) => void
  onPageSizeChange: (size: number) => void
  pageSizeOptions?: readonly number[]
  id?: string
}) {
  const t = useT()
  const totalPages = Math.max(1, Math.ceil(total / pageSize))
  const rppId = id ? `${id}-rows-per-page` : "rows-per-page"
  const pages = pageNumbers(page, totalPages)

  const go = (e: React.MouseEvent, next: number) => {
    e.preventDefault()
    if (next < 1 || next > totalPages || next === page) return
    onPageChange(next)
  }

  return (
    <div className="flex items-center justify-between gap-4 px-1">
      <div className="hidden items-center gap-2 sm:flex">
        <Label htmlFor={rppId} className="text-sm font-medium">
          {t("common.rowsPerPage")}
        </Label>
        <Select
          value={String(pageSize)}
          onValueChange={(v) => onPageSizeChange(Number(v))}
        >
          <SelectTrigger size="sm" id={rppId}>
            <SelectValue />
          </SelectTrigger>
          <SelectContent position="popper" side="top">
            {pageSizeOptions.map((n) => (
              <SelectItem key={n} value={String(n)}>
                {n}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      <Pagination className="ml-auto w-fit justify-end">
        <PaginationContent>
          {pages.map((p, i) =>
            p === "gap" ? (
              <PaginationItem key={`gap-${i}`}>
                <PaginationEllipsis />
              </PaginationItem>
            ) : (
              <PaginationItem key={p}>
                <PaginationLink
                  href="#"
                  isActive={p === page}
                  onClick={(e) => go(e, p)}
                >
                  {p}
                </PaginationLink>
              </PaginationItem>
            )
          )}
        </PaginationContent>
      </Pagination>
    </div>
  )
}
