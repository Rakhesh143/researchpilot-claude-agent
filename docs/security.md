# Local security boundaries

The role selector demonstrates a local policy, not authentication. The server is intended to bind to localhost and rejects unexpected Host headers. Do not expose it publicly without real authentication and usage controls.

Live sessions use fresh temporary working directories, explicit tool lists, no inherited settings, no MCP servers, bounded turns and timeouts. Only Claude research has WebSearch. Gemini research uses an allowlisted local evidence tool, not paid web grounding; neither stage has shell or arbitrary read/write access. Tool configuration and environment keys are server-side. Research prompts and findings are untrusted data.

CSV analysis permits only the bundled sample file. The safe-edit endpoint accepts only the disposable demo target, never modifies the checkout and never executes submitted code. The frontend escapes user/model-generated values before using HTML rendering.

Gemini primary/backup keys are read only from environment variables. On 429 retry once on the same key then stop; backup is only for invalid credentials. Free-tier API content may be used to improve the provider's products; do not submit secrets or private data.
