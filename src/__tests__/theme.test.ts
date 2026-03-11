import { describe, it, expect, beforeEach, vi } from "vitest"
import { useTheme } from "@/composables/useTheme"

// Provide a mock localStorage for jsdom
const localStorageMock = (() => {
  let store: Record<string, string> = {}
  return {
    getItem: vi.fn((key: string) => store[key] ?? null),
    setItem: vi.fn((key: string, value: string) => { store[key] = value }),
    removeItem: vi.fn((key: string) => { delete store[key] }),
    clear: vi.fn(() => { store = {} }),
    get length() { return Object.keys(store).length },
    key: vi.fn((index: number) => Object.keys(store)[index] ?? null),
  }
})()

Object.defineProperty(globalThis, "localStorage", {
  value: localStorageMock,
  writable: true,
})

beforeEach(() => {
  localStorageMock.clear()
  document.documentElement.classList.remove("dark", "light")
})

describe("useTheme", () => {
  it("defaults to dark mode", () => {
    const { mode } = useTheme()
    expect(mode.value).toBe("dark")
  })

  it("can switch to light mode", () => {
    const { mode } = useTheme()
    mode.value = "light"
    expect(mode.value).toBe("light")
  })

  it("can switch to system mode", () => {
    const { mode } = useTheme()
    mode.value = "system"
    expect(mode.value).toBe("system")
  })

  it("can cycle through all modes", () => {
    const { mode } = useTheme()
    expect(mode.value).toBe("dark")

    mode.value = "light"
    expect(mode.value).toBe("light")

    mode.value = "system"
    expect(mode.value).toBe("system")

    mode.value = "dark"
    expect(mode.value).toBe("dark")
  })
})
