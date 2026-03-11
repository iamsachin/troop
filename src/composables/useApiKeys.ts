import { getPassword, setPassword, deletePassword } from "tauri-plugin-keyring-api"
import { invoke } from "@tauri-apps/api/core"

const SERVICE = "com.troop.app"

export type Provider = "openai" | "anthropic"

export interface ValidationResult {
  valid: boolean
  error: string | null
}

/**
 * Mask an API key for display: show first 10 chars, then dots.
 * If the key is shorter than 10 chars, show the full key.
 */
export function maskKey(key: string): string {
  if (key.length <= 10) return key
  const visible = key.slice(0, 10)
  const maskedLength = Math.min(key.length - 10, 20)
  return visible + "..." + "\u2022".repeat(maskedLength)
}

/**
 * Save an API key to the OS keychain.
 */
export async function saveKey(provider: Provider, key: string): Promise<void> {
  await setPassword(SERVICE, `api-key-${provider}`, key)
}

/**
 * Retrieve an API key from the OS keychain.
 * Returns null if not found.
 */
export async function getKey(provider: Provider): Promise<string | null> {
  try {
    return await getPassword(SERVICE, `api-key-${provider}`)
  } catch {
    return null
  }
}

/**
 * Delete an API key from the OS keychain.
 */
export async function deleteKey(provider: Provider): Promise<void> {
  try {
    await deletePassword(SERVICE, `api-key-${provider}`)
  } catch {
    // Ignore errors if key doesn't exist
  }
}

/**
 * Validate an API key by calling the Python backend via Tauri proxy.
 */
export async function validateKey(provider: Provider, key: string): Promise<ValidationResult> {
  const response = await invoke<string>("proxy_request", {
    path: "api/keys/validate",
    body: JSON.stringify({ provider, key }),
  })
  return JSON.parse(response) as ValidationResult
}

/**
 * Check if at least one API key exists in the keychain.
 */
export async function hasAnyKey(): Promise<boolean> {
  const [openai, anthropic] = await Promise.all([
    getKey("openai"),
    getKey("anthropic"),
  ])
  return !!(openai || anthropic)
}
