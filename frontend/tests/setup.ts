import { beforeAll, afterAll, vi } from 'vitest'
import { config } from '@vue/test-utils'

// Mock Frappe API
global.fetch = vi.fn()

// Mock localStorage
const localStorageMock = {
  getItem: vi.fn(),
  setItem: vi.fn(),
  removeItem: vi.fn(),
  clear: vi.fn(),
}
global.localStorage = localStorageMock

// Mock window.location
delete (window as any).location
window.location = { 
  href: '/school/',
  origin: 'http://localhost',
  pathname: '/school/',
  search: '',
  hash: ''
} as any

// Suppress console.error in tests
const originalError = console.error
beforeAll(() => {
  console.error = vi.fn()
})

afterAll(() => {
  console.error = originalError
})

// Global test config
config.global.mocks = {
  $route: { params: {}, query: {} },
  $router: { push: vi.fn(), replace: vi.fn() }
}