# Genotype Authoring Guide

Theta generates robotic architectures directly from a declarative **Machine Genotype** defined in YAML. This document explains the valid schema, keys, and physical units for designing a new machine architecture for the benchmark.

Genotypes are located at `theta/benchmark/genotypes/`.

## Top-Level Metadata

Every genotype starts with metadata:
```yaml
genotype_id: string          # Unique identifier (e.g., cartesian_baseline_nominal)
display_name: string         # Human-readable name
family_hint: string          # e.g., cartesian_multi_arm, rod_link_array
source: string               # E.g., baseline_nominal
```

## `machine`

The core definition containing the `workspace`, `actuators`, and `coordination` modes.

### 1. `workspace`
Defines the physical boundaries and points of interest for the environment.

* **`type`**: `linear_lane`
* **`dims`**: Exact bounds of the space in meters `[x_m, y_m, z_m]`.
* **`sources`**: List of 3D coordinates representing pick-up locations.
* **`destinations`**: List of 3D coordinates representing drop-off locations.
* **`obstacles`**: List of static obstacles (if supported by the current bridge mode).

### 2. `actuators`
A list of one or more actuator components (arms, runners, movers) attached to the workspace.

#### `anchor`
Defines how the actuator connects to the workspace.
* **`type`**: E.g., `linear_rail`
* **`params`**: 
  * `anchor_x_m`, `anchor_y_m`: The base coordinate of the anchor.
  * `rail_travel_x_m`: Total distance the anchor can slide.
* **`traction_mu`**: Coefficient of friction for horizontal limits. E.g., `0.78`. Controls maximum deceleration before slip occurs.

#### `morphology`
Defines the structure and performance bounds of the arm itself.
* **`family`**: E.g., `telescoping` or `rod`
* **`params`**: 
  * `travel_x_m`, `travel_y_m`, `travel_z_m`: The total reach of the arm.
  * `frame_overhang_m`: Additional footprint penalty.
* **`dynamic_limits`**:
  * `velocity_m_per_s`: Maximum speed capability.
  * `acceleration_m_per_s2`: Maximum structural acceleration (influences the Spatiotemporal Braking Buffer).

#### `end_effector`
The tool carrying the payload.
* **`type`**: E.g., `vacuum_gripper`
* **`pickup_envelope`**: Details like `slots: <int>`.
* **`payload_max`**: Maximum payload mass in kg.

### 3. `coordination`
Defines how multiple actuators interact mathematically.

* **`mode`**: E.g., `shared_zone`.
* **`overlap_graph`**: An explicit adjacency list of which actuator indices intersect physically. E.g., `[[0, 1], [1, 2]]` means actuator 0's workspace intersects with 1, and 1 intersects with 2. The simulation will run Reciprocal Velocity Obstacle logic for these pairs.
