# Historical simulation results

The files in `original/` are unmodified outputs from the original student project, not results generated or independently reproduced by the experimental MCP server.

| File | Description |
| --- | --- |
| `Differentiator_Integrator_result.csv` | 3,112 transient data rows; 0 to 3 ms; input and output voltages for both circuits |
| `ac_analysis_result.csv` | 601 frequency data rows; 1 Hz to 1 MHz; original gain and phase exports |
| `Differentiator_Integrator_sweep_plot.png` | Original parameter sweep plot for C1, R2, and C2 |

![Original component-value sweep](original/Differentiator_Integrator_sweep_plot.png)

## Interpretation and limitations

- The transient data and AC data were checked for consistent column counts, finite numeric values and nondecreasing axes. This is a file-level check, not an independent circuit validation.
- The original AC script sets the excitation to `AC 1` and reports output magnitude in dB and phase. The frequency column contains complex-number strings with zero imaginary part. The experimental version instead calculates the output/input transfer function.
- Original sweep settings: C1 = 1 nF, 10 nF, 100 nF; R2 = 1 kOhm, 2.5 kOhm, 10 kOhm; C2 = 0.1 nF, 1 nF, 10 nF. The historical plot uses each run's own time vector. The old sweep CSV exporter assumes a shared time grid and can truncate or misalign samples; those CSVs are intentionally excluded from this package.
- The original plot retains its Korean labels. It shows simulated waveform behavior, not measured silicon results.
- No new LTspice run or end-to-end MCP test was performed for this documentation update.
