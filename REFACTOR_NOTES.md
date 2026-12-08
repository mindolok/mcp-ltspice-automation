# Development status

This repository preserves the original student implementation while separating an experimental refactor.

- `mcpserver/main.py`: original MCP server, unchanged. The `circuit-mcp` entry point still targets it. It contains a machine-specific LTspice path and example-specific trace names.
- `scripts/legacy/`: original standalone analysis scripts, unchanged. They retain their original local configuration and example-specific assumptions. Historical sweep CSV exports assume a common time grid; do not treat them as independent validation of aligned waveforms.
- `mcpserver/experimental.py`: AI-assisted refactoring candidate, not yet validated with LTspice. It uses named traces, configurable sweep values, per-run output directories, separate time grids, and AC transfer-function calculations. AC requires a schematic already configured for AC analysis; it deliberately does not overwrite source bias or analysis directives.

## Local test (Windows PowerShell)

From the repository root, using the Python version required by `pyproject.toml`:

```powershell
python -m pip install -e .
$env:LTSPICE_PATH = "$env:LOCALAPPDATA\Programs\ADI\LTspice\LTspice.exe"
Test-Path $env:LTSPICE_PATH
python -m mcpserver.experimental
```

The experimental server uses stdio MCP transport. Connect an MCP client to `python -m mcpserver.experimental` using the same Python environment and the repository as working directory. The original server is still available with `circuit-mcp`.

Only run trusted local schematics. LTspice is not sandboxed, and ASC directives can refer to external files. The output folder organization is not a security boundary. Do not expose this server to untrusted users. The experimental version retains simulator logs and raw output under `outputs/` for debugging; do not commit these files.

Before promotion: test the original example, then a simple RC circuit with known analytic response; compare transient and AC results against LTspice GUI, and verify sweep outputs with distinct time grids. Keep the original entry point until these checks pass.
