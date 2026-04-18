# Visualization & Debugging Guide

Theta abstracts complex geometric and temporal physics into analytical scalars. Relying strictly on high-level simulators like Genesis or MuJoCo forces you to write custom CUDA kernels for logic that fundamentally doesn't rely on physics. 

To visualize interactions and pinpoint deterministic bugs (e.g., $SV^{carry}_{global}$ constraint breaks, intersection of 4D braking buffers $\Psi$), you must attach a specialized spatial data logger.

## Exporting Traces

To keep simulations running cleanly without rendering overhead, avoid tight visualization coupling.

1.  **Enable Debug Output:** Use the `export-trace` capability on run executions or in solver flags. The solver records deterministic step outputs.
2.  **Capture Targets:** Your trace output (`run.json` or `mcap`) should log:
    *   `Boxes3D` / Base Actuation Geometries
    *   $\Psi_j(t)$ Braking Buffers
    *   Cost Function Spikes ($\mu$ Friction, $w$ Index, Error States).

## Recommended Tools

### 1. Rerun (`rerun-sdk`) - Best for 4D/Spatiotemporal Scrubbing

Rerun allows scrubbable timeline visualizations designed specifically for Spatiotemporal inspection.

**Installation:**
```bash
pip install rerun-sdk
```

**Logging Usage Strategy:**
```python
import rerun as rr

# Enable Rerun logging when debug flag is active
rr.init("theta_simulation")

# Log nominal centerline spline path intents
rr.log("actuator/path", rr.LineStrips3D(spine_points))

# Log dynamic buffers explicitly as translucent boundaries
rr.log(
    "actuator/braking_manifold",
    rr.Boxes3D(half_sizes=buffer_dims, centers=current_pos), 
    ext={"color": [255, 0, 0, 100]}
)
```
Rerun naturally maps to 4D variables natively allowing developers to watch the precise tick where a bounding buffer mathematically connects.

### 2. PyVista / Trimesh - Best for Static Math Verification

Use Trimesh for instantaneous feedback when testing localized Swept Volume boundary generations without continuous time progression.

**Installation:**
```bash
pip install trimesh pyvista
```

**Workflow:**
Extract a single static timestamped occupancy instance and call `.show()` on native `geometry.py` components to see whether ribs have compressed physically as planned.

### 3. Foxglove Studio - Best for Syncing Constraints

For evaluating the numerical constraints blocking movement alongside geometry, use Foxglove Studio to combine a 2D trace plot next to a 3D visualization screen.

If an actuator path fails, graph `F_tangential` versus `traction_mu`. A spike immediately details precisely why the system triggered a Dynamic Yield instead of slipping.