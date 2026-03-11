import { describe, it, expect, vi, beforeEach } from "vitest"

// Mock tauri-plugin-keyring-api
vi.mock("tauri-plugin-keyring-api", () => ({
  getPassword: vi.fn(),
  setPassword: vi.fn(),
  deletePassword: vi.fn(),
}))

// Mock @tauri-apps/api/core
vi.mock("@tauri-apps/api/core", () => ({
  invoke: vi.fn(),
}))

import { getPassword, setPassword, deletePassword } from "tauri-plugin-keyring-api"
import { invoke } from "@tauri-apps/api/core"
import {
  maskKey,
  saveKey,
  getKey,
  deleteKey,
  validateKey,
  hasAnyKey,
} from "@/composables/useApiKeys"

describe("maskKey", () => {
  it("masks keys longer than 10 characters", () => {
    const result = maskKey("sk-proj-abcdef1234567890")
    expect(result.startsWith("sk-proj-ab")).toBe(true)
    expect(result).toContain("...")
    expect(result).toContain("\u2022") // bullet char
  })

  it("shows full key if 10 chars or less", () => {
    expect(maskKey("short")).toBe("short")
    expect(maskKey("exactly10!")).toBe("exactly10!")
  })

  it("shows first 10 chars for long keys", () => {
    const key = "sk-proj-ABCDEFGHIJKLMNOP"
    const result = maskKey(key)
    expect(result.startsWith("sk-proj-AB")).toBe(true)
  })
})

describe("saveKey", () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it("calls setPassword with correct service and account for openai", async () => {
    await saveKey("openai", "sk-test-key")
    expect(setPassword).toHaveBeenCalledWith(
      "com.troop.app",
      "api-key-openai",
      "sk-test-key"
    )
  })

  it("calls setPassword with correct service and account for anthropic", async () => {
    await saveKey("anthropic", "sk-ant-test")
    expect(setPassword).toHaveBeenCalledWith(
      "com.troop.app",
      "api-key-anthropic",
      "sk-ant-test"
    )
  })
})

describe("getKey", () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it("returns key from keychain", async () => {
    vi.mocked(getPassword).mockResolvedValue("sk-stored-key")
    const result = await getKey("openai")
    expect(result).toBe("sk-stored-key")
    expect(getPassword).toHaveBeenCalledWith("com.troop.app", "api-key-openai")
  })

  it("returns null on error", async () => {
    vi.mocked(getPassword).mockRejectedValue(new Error("not found"))
    const result = await getKey("openai")
    expect(result).toBeNull()
  })
})

describe("deleteKey", () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it("calls deletePassword with correct params", async () => {
    await deleteKey("anthropic")
    expect(deletePassword).toHaveBeenCalledWith(
      "com.troop.app",
      "api-key-anthropic"
    )
  })

  it("does not throw if key does not exist", async () => {
    vi.mocked(deletePassword).mockRejectedValue(new Error("not found"))
    await expect(deleteKey("openai")).resolves.not.toThrow()
  })
})

describe("validateKey", () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it("calls proxy_request and parses response", async () => {
    vi.mocked(invoke).mockResolvedValue(
      JSON.stringify({ valid: true, error: null })
    )
    const result = await validateKey("openai", "sk-test")
    expect(invoke).toHaveBeenCalledWith("proxy_request", {
      path: "api/keys/validate",
      body: JSON.stringify({ provider: "openai", key: "sk-test" }),
    })
    expect(result.valid).toBe(true)
  })
})

describe("hasAnyKey", () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it("returns true if openai key exists", async () => {
    vi.mocked(getPassword)
      .mockResolvedValueOnce("sk-openai")
      .mockResolvedValueOnce(null)
    expect(await hasAnyKey()).toBe(true)
  })

  it("returns true if anthropic key exists", async () => {
    vi.mocked(getPassword)
      .mockResolvedValueOnce(null)
      .mockResolvedValueOnce("sk-ant-key")
    expect(await hasAnyKey()).toBe(true)
  })

  it("returns false if no keys exist", async () => {
    vi.mocked(getPassword)
      .mockResolvedValueOnce(null)
      .mockResolvedValueOnce(null)
    expect(await hasAnyKey()).toBe(false)
  })
})
