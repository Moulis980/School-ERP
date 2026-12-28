<script setup lang="ts">
import { computed, ref } from 'vue'
import { ArrowUpRight, BookMarked, ChevronRight, RotateCw, Undo2, X } from 'lucide-vue-next'
import { useApi } from '@/composables/useApi'
import { BOOK, COPY, LOAN, dateText, deskPath, statusOf, type Kind, type Row, type Workspace } from './desk'

const props = defineProps<{ data: Workspace; kind: Kind }>()
const emit = defineEmits<{ updated: [message: string] }>()
const api = useApi()
const headers = {
  [LOAN]: ['Book', 'Student', 'Issued', 'Due date', 'Status'],
  [BOOK]: ['Book', 'Author', 'Category', 'ISBN', 'Publisher'],
  [COPY]: ['Book', 'Accession', 'Shelf', 'Status'],
}
const tones: Record<string, string> = {
  Available: 'teal', Returned: 'teal', 'On loan': 'blue', 'Due today': 'amber', Overdue: 'red', Lost: 'red',
}
const selected = ref<Row>()
const confirmation = ref<'renew' | 'return'>()
const modal = ref<HTMLDialogElement>()
const saving = ref(false)
const failure = ref('')
const active = computed(() => selected.value && canManage(selected.value))
const canRenew = computed(() => active.value && (selected.value?.due_date || '') >= props.data.today)
const fine = computed(() => {
  const amount = Number(selected.value?.fine_amount || 0)
  const currency = props.data.currency
  if (!currency || !/^[A-Z]{3}$/.test(currency)) return amount.toFixed(2)
  return amount.toLocaleString('en-IN', { style: 'currency', currency })
})

function canManage(row: Row) {
  return props.data.can_manage && row.docstatus === 1 && row.status === 'Issued'
}
function cover(row: Row) {
  const id = row.book || row.name
  return ['indigo', 'jade', 'orange', 'berry', 'violet'][Array.from(id).reduce((sum, c) => sum + c.charCodeAt(0), 0) % 5]
}
function show(row: Row) {
  confirmation.value = undefined
  failure.value = ''
  selected.value = row
  modal.value?.showModal()
}
async function apply() {
  if (saving.value || !selected.value || !confirmation.value) return
  const row = selected.value
  saving.value = true
  failure.value = ''
  try {
    const response = await api.call<{ status: string; due_date: string }>('school.api.library.circulate',
      { loan: row.name, action: confirmation.value, modified: row.modified })
    modal.value?.close()
    emit('updated', response.status === 'Returned'
      ? 'Returned ' + row.library_copy + '. The copy is available again.'
      : 'Renewed ' + row.library_copy + ' until ' + dateText(response.due_date) + '.')
  } catch {
    failure.value = 'Could not confirm the update. Refresh the list and check the loan in Desk before retrying.'
    confirmation.value = undefined
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <table class="lib-table" :class="{'lib-copies': kind === COPY}">
    <thead><tr>
      <th v-for="heading in headers[kind]" :key="heading">{{ heading }}</th>
      <th><span class="sr-only">Action</span></th>
    </tr></thead>
    <tbody>
      <tr v-for="row in data.rows" :key="row.name">
        <td class="lib-title-cell">
          <div class="flex min-w-0 items-center gap-4">
            <div aria-hidden="true" :class="['lib-spine', cover(row)]"><BookMarked :size="14"/></div>
            <div class="min-w-0">
              <a :href="deskPath(kind, row)" class="lib-title">{{ row.book_title || row.book || row.library_copy || row.name }}</a>
              <p class="lib-muted mt-1 break-words text-[13px]">{{ kind === LOAN ? row.library_copy : kind === BOOK ? row.name : row.author }}</p>
            </div>
          </div>
        </td>
        <template v-if="kind === LOAN">
          <td data-label="Student">{{ row.student_name || row.student || '—' }}</td>
          <td data-label="Issued">{{ dateText(row.issue_date) }}</td>
          <td data-label="Due date" :class="{'lib-late': statusOf(row, data.today) === 'Overdue'}">{{ dateText(row.due_date) }}</td>
        </template>
        <template v-else-if="kind === BOOK">
          <td data-label="Author">{{ row.author }}</td>
          <td data-label="Category">{{ row.category || '—' }}</td>
          <td data-label="ISBN">{{ row.isbn || '—' }}</td>
          <td data-label="Publisher">{{ row.publisher || '—' }}</td>
        </template>
        <template v-else>
          <td data-label="Accession">{{ row.accession_number || row.name }}</td>
          <td data-label="Shelf">{{ row.shelf || '—' }}</td>
        </template>
        <td v-if="kind !== BOOK" data-label="Status">
          <span :class="['lib-pill', tones[statusOf(row, data.today)]]">{{ statusOf(row, data.today) }}</span>
        </td>
        <td class="lib-action">
          <button v-if="kind === LOAN" @click="show(row)" class="lib-btn" aria-haspopup="dialog"
            :aria-label="(canManage(row) ? 'Manage' : 'View') + ' loan ' + row.name">
            {{ canManage(row) ? 'Manage' : 'View' }}<ChevronRight/>
          </button>
          <a v-else :href="deskPath(kind, row)" class="lib-btn">Open<ArrowUpRight/></a>
        </td>
      </tr>
    </tbody>
  </table>
  <dialog ref="modal" class="lib-dialog" aria-labelledby="loan-heading" @cancel="saving && $event.preventDefault()" @click.self="!saving && modal?.close()">
    <div v-if="selected" class="space-y-5 p-6 sm:p-8">
      <header class="flex items-center justify-between">
        <h2 id="loan-heading" class="text-[21px] font-semibold tracking-tight">{{ confirmation === 'return' ? 'Confirm return' : confirmation === 'renew' ? 'Confirm renewal' : 'Loan details' }}</h2>
        <button class="lib-icon" aria-label="Close loan" :disabled="saving" @click="modal?.close()"><X/></button>
      </header>
      <div class="flex items-center gap-4 border-y py-5">
        <div aria-hidden="true" :class="['lib-spine', cover(selected)]"><BookMarked :size="14"/></div>
        <div class="min-w-0 break-words">
          <div class="text-[17px] font-semibold">{{ selected.book_title || selected.library_copy }}</div>
          <p class="lib-muted">{{ selected.library_copy }} · {{ selected.student_name || selected.student }}</p>
        </div>
      </div>
      <dl class="lib-details">
        <dt>Status</dt><dd><span :class="['lib-pill', tones[statusOf(selected, data.today)]]">{{ statusOf(selected, data.today) }}</span></dd>
        <dt>Issue date</dt><dd>{{ dateText(selected.issue_date) }}</dd>
        <dt>Due date</dt><dd>{{ dateText(selected.due_date) }}</dd>
        <dt>Renewals</dt><dd>{{ selected.renewals || 0 }}</dd>
        <dt>Fine</dt><dd>{{ fine }}</dd>
      </dl>
      <a :href="deskPath(LOAN, selected)" class="lib-link inline-flex items-center gap-1">Open {{ selected.name }} in Desk <ArrowUpRight :size="16"/></a>
      <p v-if="failure" class="lib-late" role="alert">{{ failure }}</p>
      <template v-else-if="active">
        <template v-if="confirmation">
          <p>{{ confirmation === 'return' ? 'This closes the loan and makes the copy available for borrowing.' : 'This extends the due date by one school loan period.' }}</p>
          <div class="flex flex-wrap justify-end gap-3">
            <button class="lib-btn" :disabled="saving" @click="confirmation = undefined">Cancel</button>
            <button class="lib-btn lib-primary" :disabled="saving" @click="apply">{{ saving ? 'Saving…' : confirmation === 'return' ? 'Confirm return' : 'Confirm renewal' }}</button>
          </div>
        </template>
        <template v-else>
          <p v-if="!canRenew" class="lib-muted">Overdue books cannot be renewed.</p>
          <div class="flex flex-wrap justify-end gap-3">
            <button v-if="canRenew" class="lib-btn" @click="confirmation = 'renew'"><RotateCw/>Renew loan</button>
            <button class="lib-btn lib-primary" @click="confirmation = 'return'"><Undo2/>Return copy</button>
          </div>
        </template>
      </template>
    </div>
  </dialog>
</template>
