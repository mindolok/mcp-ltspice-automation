# Example schematics

These LTspice schematics are preserved from the original student project.

- `Differentiator_Integrator.asc`: two OP727-based circuits with +/-5 V supplies, PWL and pulse inputs, and a 3 ms transient analysis. This is the main historical example.
- `diagnostics/broken_ring_osc.asc` and `diagnostics/fixed_ring_osc.asc`: original circuit-revision examples. Their names reflect the original filenames, not a fresh verification of oscillation or correctness. No matching result files are included.

The original MCP tools and standalone scripts use example-specific internal trace names. Inspect the trace list in LTspice before reuse. The experimental server requires explicit trace names; for AC analysis, prepare a separate schematic with an appropriate AC excitation and a single AC analysis directive. The supplied main example is configured for transient analysis.

LTspice and the required built-in device models must be installed separately. Only run trusted local schematics.
