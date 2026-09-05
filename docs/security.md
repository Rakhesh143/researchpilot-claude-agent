# Security & Permission Model (RBAC)

Security is implemented as a first-class feature in ResearchPilot.

## Role Tiers
1. **READER**:
   - **Allowed**: Read project files, analyze CSV datasets, view generated reports.
   - **Prohibited**: Modify source code files, execute terminal commands.
2. **BUILDER**:
   - **Allowed**: Read files, run approved non-destructive shell commands, modify project files under Git checkpoint supervision.
   - **Prohibited**: Access environment secrets (`.env`), run disk format or destructive system commands.
3. **ADMIN**:
   - Full management and operational capabilities.

## Command Sanitization & Filtering
Terminal executions are filtered against regex rules blocking destructive operations:
- `rm -rf`
- `format` / `mkfs` / `dd`
- Reading secret files (`cat .env`, `Get-Content .env`)
- Attempting credential extraction
