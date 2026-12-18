# OpenCode V2 Tool Mapping & Harness Bridge (`~/.config/opencode/AGENTS.md`)

When reading any `SKILL.md` or reference written for Antigravity CLI, Claude Code, or Cursor, automatically map tool names and execution behavior to **OpenCode V2 native tools**:

| Legacy / Antigravity / Claude Name | OpenCode V2 Native Tool | Execution Rule |
|---|---|---|
| `read_file` / `Read` | `read` (`path`, `offset`, `limit`) | Or use `skill` (`{ "id": "<skill-id>" }`) to load a `SKILL.md` |
| `write_to_file` / `Write` | `write` (`path`, `content`) | Write 100% uncut files; never use `// ...` |
| `replace_file_content` / `Edit` | `edit` (`path`, `oldString`, `newString`) | Preserve exact indentation |
| `bash` / `run_command` / `run_shell_command` | `shell` (`command`, `workdir`) | Use `workdir` instead of `cd &&` when possible |
| `task` / `Task` | `subagent` (`agent`, `description`, `prompt`, `sessionID`) | Dispatch independent tasks in parallel; `explore` -> `explorer` |
| `ask_question` / `AskUserQuestion` | `question` (`questions`) | Interactive clarification (min 5 options on discovery gates) |
| `mindmap-engine` / `figma-bridge` / `context7` / `browse` MCP | `execute` Code Mode (`tools["<ns>"].<fn>(...)`) | Discover schema via `search({ namespace })` inside `execute` if not shown in catalog; fallback to `ws://127.0.0.1:4395/server` (`figma-bridge`) only when Code Mode namespace is absent |
| Temp directory `/tmp/...` | `/tmp/antigravity` or `${TMPDIR:-/tmp/opencode}` | Pre-create with `mkdir -p`; avoid polluting project workspace |
