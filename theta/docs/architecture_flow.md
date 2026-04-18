# Architecture & Data Flow

This outlines the high-level system architecture and standard runtime evaluation flow, mapping explicit object models from Genotype instantiation straight to Scoring. Instead of relying on specific machine type functions, data transitions use Canonical representations as the exclusive contract boundaries across the engine.

## Native State Contracts

These object definitions (`theta/theta_core/runtime_types.py`) establish the absolute, family-agnostic language required by all evaluation scopes. Only these objects can be passed.

*   `WorkspaceState`: Scene boundaries, coordinates, free-space masks, and obstacles.
*   `TaskInstance`: Derived pickup/drop-off pair conditions from sampling (`theta/theta_core/task_sampler.py`).
*   `ActuatorState`: Internal joint status ($\mathbf{q}$) and anchor constraints.
*   `ActuatorGeometry`: Raw geometric structure ($V_j(t)$).
*   `BufferedOccupancy`: Computed collision domain inclusive of latency scaling ($\Psi_j(t)$).
*   `TrajectorySegment`: Generated space-time steps for optimal paths.
*   `ReservationWindow`: Allocation span and overlapping spatial intersection.
*   `MachineRuntime`: Unified benchmark agent comprising multiple actuator definitions. 

## Benchmark Path Sequence

The following step-by-step pipeline executes on every benchmark candidate (`theta/evals/benchmark_runner.py`).

1.   **Instantiate `MachineRuntime`**
2.   **Sample Benchmark Task Set**
3.   **Task-Level Feasibility Screen**
4.   **Path Topology Generation & Trajectory Planning**
5.   **Multi-Agent Coordination & 4D Occupancy Scaling**
6.   **Aggregate Scoring Metrics**

### Spatiotemporal 4D Occupancy Indexing

```mermaid
flowchart TD
  START[Detect Buffers Intersecting in 4D] --> PathShift[Velocity Obstacle Calculation]
  PathShift --> Validation{Traction & Kinematic Limits Safe?}
  Validation -- Yes --> Settle[Commit Modified Trajectories]
  Validation -- No --> VelShift[Stiffness-Weighted Velocity Reduction]
  VelShift --> VelValidation{Traction Safe & Deadlines Met?}
  VelValidation -- Yes --> Settle
  VelValidation -- No --> MorpShift[Morphological Shape Warp]
  MorpShift --> FinalValidation{Feasible Limits?}
  FinalValidation -- Yes --> Settle
  FinalValidation -- No --> Drop[Brake/Yield & Defer Task]
```

To coordinate execution on the global state, the engine relies on $SV^{carry}_{global}$. When two tasks overlap in time, constraints push them out sequentially. However, if path shifting triggers structural overstretching, speed drops based on maximum braking ability, or the robot physically compresses its "Rib" boundaries. If no dynamic deformation protects from a physical hit, an emergency stop handles the final fallback safely delaying operation.