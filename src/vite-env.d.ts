/// <reference types="vite/client" />

declare module "*.vue" {
  import type { DefineComponent } from "vue";
  const component: DefineComponent<object, object, unknown>;
  export default component;
}

declare module "markdown-it-highlightjs" {
  import type MarkdownIt from "markdown-it"
  interface HighlightOptions {
    auto?: boolean
    code?: boolean
    register?: Record<string, unknown>
    inline?: boolean
  }
  const plugin: MarkdownIt.PluginWithOptions<HighlightOptions>
  export default plugin
}
