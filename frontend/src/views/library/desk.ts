import { computed, onUnmounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useApi } from '@/composables/useApi'

export const LOAN = 'Library Loan', BOOK = 'Library Book', COPY = 'Library Copy'
export const kinds = [LOAN, BOOK, COPY] as const
export type Kind = typeof kinds[number]
export const titles = { [LOAN]: 'Loans', [BOOK]: 'Book catalogue', [COPY]: 'Book copies' }
export const newLabels = { [LOAN]: 'Issue book', [BOOK]: 'Add book', [COPY]: 'Add copy' }
export const filters: Record<Kind, Record<string, string>> = {
  [LOAN]: { all: 'All statuses', active: 'On loan', today: 'Due today', overdue: 'Overdue',
    returned: 'Returned', lost: 'Lost', draft: 'Draft', cancelled: 'Cancelled' },
  [COPY]: { all: 'All statuses', available: 'Available', issued: 'On loan', lost: 'Lost' },
  [BOOK]: { all: 'All titles' },
}
export const hints = {
  [LOAN]: 'Search by book, student or ID',
  [BOOK]: 'Search title, author or ISBN',
  [COPY]: 'Search book, accession or shelf',
}

export interface Row {
  name: string
  book?: string
  book_title?: string
  author?: string
  isbn?: string
  category?: string
  publisher?: string
  shelf?: string
  accession_number?: string
  status?: string
  docstatus?: number
  student?: string
  student_name?: string
  library_copy?: string
  issue_date?: string
  due_date?: string
  renewals?: number
  modified?: string
  fine_amount?: number
}
export interface Workspace {
  rows: Row[]
  total: number
  page: number
  size: number
  today: string
  counts: Record<string, number>
  readable: Kind[]
  creatable: Kind[]
  can_manage: boolean
  settings: boolean
  overdue_report: boolean
  currency: string | null
}

export function deskPath(dt: Kind, row?: Row, create = false) {
  const slug = dt.toLowerCase().replaceAll(' ', '-')
  return '/desk/' + slug + (row ? '/' + encodeURIComponent(row.name) : create ? '/new-' + slug : '')
}

export function dateText(day?: string, weekday = false) {
  if (!day) return '—'
  return new Date(day + 'T12:00:00').toLocaleDateString('en-GB', {
    day: 'numeric', month: weekday ? 'long' : 'short', year: 'numeric',
    weekday: weekday ? 'long' : undefined,
  })
}

export function statusOf(row: Row, today: string) {
  if (row.docstatus === 0) return 'Draft'
  if (row.docstatus === 2) return 'Cancelled'
  if (row.status === 'Issued') {
    if (row.due_date && row.due_date < today) return 'Overdue'
    if (row.due_date === today) return 'Due today'
    return 'On loan'
  }
  return row.status || ''
}

export function useLibrary() {
  const route = useRoute()
  const router = useRouter()
  const api = useApi()
  const kind = computed(() => kinds.find(t => t === route.query.record) ?? LOAN)
  const status = computed(() => {
    const key = String(route.query.status || 'all')
    return Object.hasOwn(filters[kind.value], key) ? key : 'all'
  })
  const data = ref<Workspace>()
  const term = ref('')
  const error = ref('')
  const busy = ref(false)
  let serial = 0
  let timer: ReturnType<typeof setTimeout>
  async function load(page = 1) {
    clearTimeout(timer)
    const request = ++serial
    busy.value = true
    error.value = ''
    try {
      const result = await api.get<Workspace>('/method/school.api.library.workspace', {
        record: kind.value, term: term.value.trim(), status: status.value, page: String(page),
      })
      if (request === serial) data.value = result
    } catch {
      if (request === serial) {
        data.value = undefined
        error.value = 'Could not load the library. Check your connection and access, then try again.'
      }
    } finally {
      if (request === serial) busy.value = false
    }
  }
  function search(value: string) {
    term.value = value
    clearTimeout(timer)
    ++serial
    busy.value = true
    timer = setTimeout(() => load(), 300)
  }
  function select(record: Kind, filter = 'all', keepText = false) {
    if (!keepText) term.value = ''
    if (kind.value === record && status.value === filter && route.query.record !== 'School Settings') {
      return load()
    }
    return router.push({ name: 'library', query: {
      record: record === LOAN ? undefined : record, status: filter === 'all' ? undefined : filter,
    } })
  }
  watch(() => route.fullPath, (_, previous) => {
    if (previous && data.value) window.scrollTo(0, 0)
    load()
  }, { immediate: true })
  onUnmounted(() => { clearTimeout(timer); ++serial })
  return { kind, status, term, busy, data, error, load, search, select }
}
