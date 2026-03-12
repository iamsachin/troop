import MarkdownIt from "markdown-it"
import highlightPlugin from "markdown-it-highlightjs"
import { katex as katexPlugin } from "@mdit/plugin-katex"

// Singleton markdown-it instance
let md: MarkdownIt | null = null

function createMarkdownIt(): MarkdownIt {
  const instance = new MarkdownIt({
    html: false,
    linkify: true,
    typographer: true,
  })

  // Syntax highlighting via highlight.js
  instance.use(highlightPlugin, { auto: true })

  // KaTeX for math rendering
  instance.use(katexPlugin)

  // Custom fence renderer for mermaid blocks
  const defaultFence = instance.renderer.rules.fence?.bind(instance.renderer.rules)
  instance.renderer.rules.fence = (tokens, idx, options, env, self) => {
    const token = tokens[idx]
    const info = token.info.trim().toLowerCase()

    if (info === "mermaid") {
      const code = token.content.trim()
      return `<div class="mermaid">${escapeHtml(code)}</div>\n`
    }

    // Default fence rendering (includes highlight.js)
    if (defaultFence) {
      return defaultFence(tokens, idx, options, env, self)
    }
    return self.renderToken(tokens, idx, options)
  }

  // Post-process code blocks to add copy button and language label
  const defaultRender = instance.renderer.rules.fence
  instance.renderer.rules.fence = (tokens, idx, options, env, self) => {
    const token = tokens[idx]
    const info = token.info.trim()
    const lang = info.split(/\s+/)[0]

    // Skip mermaid (already handled above by checking lowercase)
    if (lang.toLowerCase() === "mermaid") {
      const code = token.content.trim()
      return `<div class="mermaid">${escapeHtml(code)}</div>\n`
    }

    // Get base HTML from highlight.js plugin
    let html: string
    if (defaultFence) {
      html = defaultFence(tokens, idx, options, env, self)
    } else {
      html = self.renderToken(tokens, idx, options)
    }

    // Wrap in a container with language label and copy button
    const langLabel = lang ? `<span class="code-lang-label">${escapeHtml(lang)}</span>` : ""
    const copyButton = `<button class="code-copy-btn" data-code="${escapeAttr(token.content)}" title="Copy code">Copy</button>`

    return `<div class="code-block-wrapper">${langLabel}${copyButton}${html}</div>\n`
  }

  return instance
}

function escapeHtml(str: string): string {
  return str
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
}

function escapeAttr(str: string): string {
  return str
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;")
}

/**
 * Heal partial markdown for streaming: close unclosed code fences and formatting.
 * This prevents rendering artifacts when markdown is received token-by-token.
 */
function healPartialMarkdown(source: string): string {
  let result = source

  // Count backtick fences (``` or ~~~)
  const fenceMatches = result.match(/^(`{3,}|~{3,})/gm)
  if (fenceMatches && fenceMatches.length % 2 !== 0) {
    // Odd number of fences -- close the last one
    result += "\n```\n"
  }

  // Count unclosed bold markers (**)
  const boldMatches = result.match(/\*\*/g)
  if (boldMatches && boldMatches.length % 2 !== 0) {
    result += "**"
  }

  // Count unclosed italic markers (single *)
  // Only count * not part of ** -- simple heuristic
  const singleStarMatches = result.match(/(?<!\*)\*(?!\*)/g)
  if (singleStarMatches && singleStarMatches.length % 2 !== 0) {
    result += "*"
  }

  return result
}

export function useMarkdown() {
  if (!md) {
    md = createMarkdownIt()
  }

  function render(source: string, streaming = false): string {
    if (!md) return ""
    const input = streaming ? healPartialMarkdown(source) : source
    return md.render(input)
  }

  return { render }
}
