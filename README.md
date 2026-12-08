# MCP-Based LTspice Circuit Simulation Automation

An MCP server that connects an LLM-based client to LTspice circuit simulation workflows through Python. The project exposes schematic saving, transient analysis, AC analysis, and component-value sweeps as callable tools, with numerical summaries and waveform visualization.

## Motivation

Circuit simulation often involves repetitive tasks: preparing schematics, modifying component values, running analyses, extracting waveforms, and comparing results. This project explores how the Model Context Protocol (MCP) can expose these operations to an LLM-based client while leaving numerical simulation to LTspice.

The initial implementation was developed as a student project. It is preserved alongside an experimental, AI-assisted refactor intended to improve portability and reuse across circuits.

## Architecture


```mermaid
flowchart TD
    A["LLM / MCP Client"] <-->|MCP Protocol| B["FastMCP Server"]

    B --> T1["Save Circuit"]
    B --> T2["Transient Analysis"]
    B --> T3["AC Analysis"]
    B --> T4["Parameter Sweep"]

    T1 --> S["ASC File"]

    T2 --> C
    T3 --> C
    T4 --> C

    C["PyLTSpice<br/>Schematic Editing & Simulation Control"]
    C --> D["LTspice Simulation Engine"]
    D --> E["RAW Waveform Data"]
    E --> F["PyLTSpice RawRead"]
    F --> G["NumPy Analysis"]

    G --> H1["CSV Data"]
    G --> H2["Matplotlib Plots"]
    G --> H3["Numerical Summaries"]
```


The LLM selects and invokes tools; LTspice performs the circuit simulation. Python extracts and processes the resulting numerical data.

## Implemented Tools

| MCP tool | Purpose |
| --- | --- |
| `save_circuit` | Save LTspice schematic text as an `.asc` file. |
| `run_transient_analysis` | Run time-domain simulation, extract waveforms, and report signal statistics. |
| `run_ac_analysis` | Analyze frequency response and export magnitude and phase data. |
| `run_parameter_sweep` | Change component values, run repeated transient simulations, and compare waveforms. |

The original implementation targets a specific differentiator/integrator schematic. The experimental implementation accepts explicit trace names and sweep parameters.

## Example: Differentiator and Integrator

The original example consists of two OP727-based circuits with +/-5 V supplies, piecewise-linear and pulse inputs, and a 3 ms transient analysis.

| Analysis | Historical output |
| --- | --- |
| Transient | 3,112 data rows covering 0–3 ms; input and output voltage traces. |
| AC | 601 data rows covering 1 Hz–1 MHz; magnitude and phase. |
| Parameter sweep | Waveform comparisons for C1 (1, 10, 100 nF), R2 (1, 2.5, 10 kΩ), and C2 (0.1, 1, 10 nF). |

![Original parameter sweep results](results/original/Differentiator_Integrator_sweep_plot.png)

*Historical LTspice simulation output from the original project. The plot retains its original Korean labels.*

- [Example schematics](examples/)
- [Historical results and interpretation](results/README.md)

The historical AC workflow uses unit-amplitude AC excitation and reports output magnitude and phase. The historical sweep CSVs are excluded because their exporter assumes a shared time grid. The original sweep plot uses each run's own time vector.

These results have not been independently reproduced during the refactoring or compared against measured hardware data.

## Repository Structure

```text
mcpserver/
  main.py           # Original MCP server
  experimental.py   # Experimental generalized server
scripts/legacy/     # Original standalone analysis scripts
examples/           # Original ASC schematics
results/original/   # Historical simulation outputs
pyproject.toml      # Package metadata and dependencies
REFACTOR_NOTES.md   # Refactoring details and validation status
```

## Local Setup

### Prerequisites

- Windows with LTspice installed (the original project was configured for Windows)
- Python 3.13 or later, as specified by `pyproject.toml`
- An MCP-compatible client for tool invocation

From the repository root in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
```

Dependencies declared in `pyproject.toml`: FastMCP, PyLTSpice, NumPy, and Matplotlib. The LTspice application and required device models are installed separately. Exact dependency versions used in the original runs were not captured in a lock file.

### Original implementation

Before starting the original server, set the `LTSICE_PATH` constant in `mcpserver/main.py` to your local LTspice executable path. Keep this machine-specific edit local. The legacy scripts contain their own original path settings.

```powershell
.\.venv\Scripts\python.exe -m mcpserver.main
```

The installed `circuit-mcp` entry point also targets the original server. Configure an MCP client to launch the same Python interpreter and module from the repository directory using stdio. Do not treat the server process itself as an interactive command-line prompt.

### Experimental implementation

```powershell
$env:LTSPICE_PATH = "$env:LOCALAPPDATA\Programs\ADI\LTspice\LTspice.exe"
Test-Path $env:LTSPICE_PATH
.\.venv\Scripts\python.exe -m mcpserver.experimental
```

Adjust the executable path if necessary and ensure the MCP client process inherits the environment variable. The experimental server is a refactoring candidate; these launch instructions have not been end-to-end validated. The original example is configured for transient analysis. For experimental AC analysis, provide a separate AC-configured schematic with an appropriate excitation and one analysis directive.

Only run trusted local schematics. LTspice is not sandboxed, and circuit directives can reference external files. Do not expose the server to untrusted users.


## Validation

The experimental MCP server was tested on Windows on
December 8, 2026, using Python 3.13 and FastMCP 4.2.7.

| Test | Status |
| --- | --- |
| Dependency check | PASS |
| MCP server initialization | PASS |
| Client-server communication via stdio | PASS |
| Discovery of all four MCP tools | PASS |
| Schematic-saving tool invocation | PASS |
| Saved schematic content integrity | PASS |

End-to-end transient, AC, and parameter sweep simulations
remain pending because LTspice was unavailable in the test
environment. Historical simulation results are preserved
separately from the experimental implementation.


## Development Status

| Original implementation | Experimental refactor |
| --- | --- |
| Fixed trace names and example-specific sweep values | User-specified traces and component-value sweep conditions |
| Machine-specific executable path | Configurable executable path |
| Fixed temporary filenames | Separate output directories for each run |
| Unit-excitation output magnitude | Explicit output/input transfer function |
| Historical example results available | MCP communication and schematic-saving tests passed; LTspice simulation tests pending |

The original server remains the default entry point. The experimental refactor is kept separate so the historical implementation is not replaced before validation.

Next validation steps: reproduce the original transient example, compare a simple RC circuit against an analytical response and the LTspice GUI, verify AC transfer-function extraction, and check sweep results on distinct time grids.

See [REFACTOR_NOTES.md](REFACTOR_NOTES.md) for details.
