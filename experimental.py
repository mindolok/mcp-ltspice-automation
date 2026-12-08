"""Experimental, generalized MCP tools. Original implementation: main.py.

For trusted local schematics only. LTspice itself is not sandboxed.
"""
import csv
import os
from pathlib import Path
import re
from uuid import uuid4

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import PyLTSpice as spice
from fastmcp import FastMCP

mcp = FastMCP("CircuitSimulatorExperimental")


def _workspace():
    root = Path(os.getenv("MCP_OUTPUT_DIR", "outputs")).expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    folder = root / uuid4().hex
    folder.mkdir()
    return folder


def _write_asc(folder, content, filename="circuit.asc"):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", filename):
        raise ValueError("Use a simple filename, not a path.")
    if not filename.lower().endswith(".asc"):
        filename += ".asc"
    path = folder / filename
    path.write_text(content, encoding="utf-8")
    return path


def _run(editor, folder):
    executable = os.getenv("LTSPICE_PATH")
    if executable and not Path(executable).is_file():
        raise FileNotFoundError("LTSPICE_PATH does not point to a file.")
    kwargs = {"output_folder": str(folder), "verbose": False, "timeout": 120}
    if executable:
        kwargs["simulator"] = executable
    runner = spice.SimRunner(**kwargs)
    raw, log = runner.run_now(editor)
    if not raw or not Path(raw).is_file():
        raise RuntimeError(f"No RAW output. Check simulation log: {log}")
    return spice.RawRead(raw)


def _traces(data, names, axis):
    if not names or len(set(names)) != len(names) or axis.lower() in {n.lower() for n in names}:
        raise ValueError("Provide unique signal trace names, excluding the axis.")
    if len(data.get_steps()) != 1:
        raise ValueError("Only single-step RAW files are supported; remove .step directives.")
    available = {n.lower(): n for n in data.get_trace_names()}
    missing = [n for n in [axis, *names] if n.lower() not in available]
    if missing:
        raise ValueError(f"Missing traces: {missing}. Available: {list(available.values())}")
    arrays = [np.asarray(data.get_trace(available[n.lower()]).get_wave()) for n in [axis, *names]]
    if any(a.ndim != 1 or len(a) != len(arrays[0]) or not len(a) for a in arrays):
        raise ValueError("Trace lengths are inconsistent or empty.")
    return np.real(arrays[0]), dict(zip(names, arrays[1:]))


def _csv(path, headers, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(headers)
        writer.writerows(rows)


def _stats(y):
    if np.iscomplexobj(y) or not np.all(np.isfinite(y)):
        raise ValueError("Transient traces must contain finite real values.")
    return {"min": float(np.min(y)), "max": float(np.max(y)), "peak_to_peak": float(np.ptp(y))}


def _bode(vout, vin):
    if not np.all(np.isfinite(vin)) or not np.all(np.isfinite(vout)) or np.any(np.abs(vin) == 0):
        raise ValueError("Input must be nonzero and both traces must be finite.")
    h = vout / vin
    with np.errstate(divide="ignore"):
        magnitude = 20 * np.log10(np.abs(h))
    return magnitude, np.angle(h, deg=True)


def _plot(path, x, signals, xlabel, ylabel):
    fig, ax = plt.subplots(figsize=(9, 5), constrained_layout=True)
    try:
        for name, y in signals.items():
            ax.plot(x, y, label=name)
        ax.set(xlabel=xlabel, ylabel=ylabel)
        ax.grid(True)
        ax.legend()
        fig.savefig(path, dpi=150)
    finally:
        plt.close(fig)


def _editor(folder, content):
    return spice.AscEditor(str(_write_asc(folder, content)))


@mcp.tool
def save_circuit(content: str, filename: str) -> str:
    """Save trusted ASC text in a new output directory."""
    return str(_write_asc(_workspace(), content, filename))


@mcp.tool
def run_transient_analysis(circuit_content: str, traces: list[str]) -> dict:
    """Run a trusted schematic with a .tran directive and extract named real traces."""
    folder = _workspace()
    data = _run(_editor(folder, circuit_content), folder)
    time, signals = _traces(data, traces, "time")
    summary = {name: _stats(y) for name, y in signals.items()}
    _csv(folder / "transient.csv", ["time_s", *traces], zip(time, *signals.values()))
    _plot(folder / "transient.png", time, signals, "Time (s)", "Trace value (SI units)")
    return {"output_dir": str(folder), "statistics": summary}


@mcp.tool
def run_parameter_sweep(circuit_content: str, component: str, values: list[str], output_trace: str) -> dict:
    """Run a transient sweep for one component. Each run retains its own time grid."""
    if not 1 <= len(values) <= 20:
        raise ValueError("Provide between 1 and 20 sweep values.")
    folder = _workspace()
    summary = []
    fig, ax = plt.subplots(figsize=(9, 5), constrained_layout=True)
    try:
        for i, value in enumerate(values):
            case = folder / f"case_{i:02d}"
            case.mkdir()
            editor = _editor(case, circuit_content)
            editor.set_component_value(component, value)
            try:
                data = _run(editor, case)
                time, signals = _traces(data, [output_trace], "time")
                y = signals[output_trace]
                stats = _stats(y)
                _csv(case / "waveform.csv", ["time_s", output_trace], zip(time, y))
                ax.plot(time, y, label=f"{component}={value}")
                summary.append({"value": value, "status": "ok", **stats})
            except Exception as exc:
                summary.append({"value": value, "status": "failed", "error": str(exc)})
        if any(row["status"] == "ok" for row in summary):
            ax.set(xlabel="Time (s)", ylabel=output_trace)
            ax.grid(True)
            ax.legend()
            fig.savefig(folder / "sweep.png", dpi=150)
    finally:
        plt.close(fig)
    return {"output_dir": str(folder), "cases": summary}


@mcp.tool
def run_ac_analysis(circuit_content: str, input_trace: str, output_trace: str) -> dict:
    """Run a trusted schematic already configured with .ac and AC excitation.

    Does not modify bias or source values. Gain is Vout/Vin, not Vout alone.
    Supply an AC-only schematic with one analysis directive.
    """
    folder = _workspace()
    data = _run(_editor(folder, circuit_content), folder)
    freq, signals = _traces(data, [input_trace, output_trace], "frequency")
    if not np.all(np.isfinite(freq)) or np.any(freq <= 0):
        raise ValueError("AC frequency must be finite and positive.")
    gain, phase = _bode(signals[output_trace], signals[input_trace])
    _csv(folder / "ac.csv", ["frequency_hz", "gain_db", "phase_deg"], zip(freq, gain, phase))
    fig, axes = plt.subplots(2, 1, figsize=(9, 7), sharex=True, constrained_layout=True)
    try:
        for ax, y, label in zip(axes, [gain, phase], ["Gain (dB)", "Phase (deg)"]):
            ax.semilogx(freq, y)
            ax.set_ylabel(label)
            ax.grid(True, which="both")
        axes[-1].set_xlabel("Frequency (Hz)")
        fig.savefig(folder / "ac.png", dpi=150)
    finally:
        plt.close(fig)
    peak = float(np.max(gain))
    return {"output_dir": str(folder), "peak_gain_db": peak if np.isfinite(peak) else None}


def main():
    mcp.run()


if __name__ == "__main__":
    main()
