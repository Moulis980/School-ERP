import { describe, it, expect, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import DataTable from '@/components/ui/DataTable.vue'

describe('DataTable', () => {
  const columns = [
    { key: 'name', label: 'Name', sortable: true },
    { key: 'email', label: 'Email' },
    { key: 'actions', label: 'Actions', render: (row: any) => null }
  ]
  
  const data = [
    { name: 'John', email: 'john@example.com', id: 1 },
    { name: 'Jane', email: 'jane@example.com', id: 2 }
  ]
  
  const pagination = {
    page: 1,
    pageSize: 10,
    total: 2
  }
  
  it('renders columns and data', () => {
    const wrapper = mount(DataTable, {
      props: { columns, data, pagination }
    })
    
    expect(wrapper.find('th').text()).toContain('Name')
    expect(wrapper.find('th').text()).toContain('Email')
    expect(wrapper.findAll('tbody tr')).toHaveLength(2)
  })
  
  it('emits row-click on row click', async () => {
    const wrapper = mount(DataTable, {
      props: { columns, data, pagination }
    })
    
    await wrapper.find('tbody tr').trigger('click')
    expect(wrapper.emitted('row-click')).toBeTruthy()
    expect(wrapper.emitted('row-click')?.[0]).toEqual([data[0]])
  })
  
  it('emits page-change on pagination click', async () => {
    const wrapper = mount(DataTable, {
      props: { columns, data, pagination: { ...pagination, total: 25 } }
    })
    
    await wrapper.find('button:contains("Next")').trigger('click')
    expect(wrapper.emitted('page-change')).toBeTruthy()
    expect(wrapper.emitted('page-change')?.[0]).toEqual([2])
  })
  
  it('shows loading state', () => {
    const wrapper = mount(DataTable, {
      props: { columns, data: [], loading: true }
    })
    
    expect(wrapper.find('.animate-spin').exists()).toBe(true)
  })
  
  it('shows empty state', () => {
    const wrapper = mount(DataTable, {
      props: { columns, data: [], emptyMessage: 'No data' }
    })
    
    expect(wrapper.text()).toContain('No data')
  })
})