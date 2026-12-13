/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** "true" in the public demo's build (fly.demo.toml): the app says it's a demo. */
  readonly VITE_DEMO?: string;
}
