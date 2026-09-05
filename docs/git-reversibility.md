# Git Reversibility & Code Modification Safety

To protect user code repositories during autonomous editing tasks, ResearchPilot incorporates a Git-based reversibility pipeline.

## Execution Flow
1. **Repository Audit**: Verifies Git status (`git rev-parse --is-inside-work-tree`).
2. **Checkpointing**: Creates a Git stash / commit hash checkpoint (`git stash create` / `git rev-parse HEAD`).
3. **Modification**: Applies proposed file modifications.
4. **Automated Verification**: Runs syntax checks or pytest test suites.
5. **Decision**:
   - **PASS**: Keeps changes and commits checkpoint.
   - **FAIL**: Performs immediate automatic rollback (`git checkout HEAD -- <file>`).
