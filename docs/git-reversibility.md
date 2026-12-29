# Isolated Git rollback demo

The safe-edit route creates a temporary Git repository, copies the bundled demo source, commits a baseline, writes the requested update and syntax-compiles it without executing it. Invalid Python triggers Git restore. The temporary directory is discarded; original project files remain unchanged. Passing syntax is not the same as testing semantic correctness or security.
