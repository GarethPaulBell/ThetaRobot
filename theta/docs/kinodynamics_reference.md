# Kinodynamics Math Reference

Theta replaces heuristic scalar travel estimates with a physics-driven numerical coordination engine and constraint solver.

## 1. Actuator Morphology: The Swept Volume Constraint
The fundamental representation of an actuator is not a static point or pre-calculated corridor, but an explicit **time-indexed functional geometry** ($V_j(t)$). 

For an actuator $j$, the internal state $q_j(t) \in Q_j$ and anchor state $a_j(t) \in A_j$ at a specific point in time create a Spatiotemporal volume:

$$V_j(t) = \text{Sweep}(c_j(s; q_j), B_j(s; q_j), R_j(s; q_j), a_j(t))$$
*   **$c_j$**: Spine centerline curve.
*   **$B_j$**: The "Rib" (cross-sectional boundary layer).
*   **$R_j$**: Twist orientation of the boundary traversing the spine.

## 2. The Spatiotemporal Braking Buffer ($\Psi$)
Standard bounding-boxes result in collisions if a latency spike occurs or rapid deceleration is required. A dynamic buffer ensures paths factor in real physics.

$$\Psi_j(t) = V_j(t) \oplus \mathcal{E}(\vec{v}_j, \mathbf{a}_{max}) \oplus (\vec{v}_j \cdot \Delta \tau)$$
*   **$\oplus$**: Minkowski sum, dynamically inflating the buffer.
*   **$\mathcal{E}$**: An ellipsoid stretched along the primary velocity vector based on maximum stop limit (`\mathbf{a}_{max}`).
*   **$\Delta \tau$**: Control loop latency (dead-reckoning).

## 3. Traction Manifold (Coulomb Friction Cone)
A high-speed trajectory is only feasible if the friction coefficient allows the anchor to maintain grip against the rail surface.

For any time step $k$:
$$\|\vec{F}_{tangential}[k]\| \leq \mu \|\vec{F}_{normal}[k]\|$$

*   **$\mu$**: Traction coefficient defined in the actuator configuration (`traction_mu`).
*   **$\vec{F}_{tangential}$**: Force vector applied during an acceleration/deceleration maneuver or centripetal force along a curved spine.
*   **Reaction Force**: Changing the shape of the rib boundaries ($\ddot{q}_j$) internally generates torque, mapping to the anchor. These are bounded and rejected if it exceeds the limit.

## 4. Manipulability and Singularity Penalty
A state is considered stiff if the physical component is stretched near its physical limit, restricting sudden maneuvers. This uses a Manipulability Index ($w$):

$$w = \sqrt{\det(J_B J_B^T)}$$
The solver's inner-loop cost function applies the penalty term $\int \frac{1}{w(q_j)} dt$ limiting solutions close to kinematic singularity.

## 5. Stiffness-Weighted Reciprocal Velocity Obstacles (RVO)
When two actuators' Spatiotemporal Buffers ($\Psi_1$ and $\Psi_2$) intersect during a 4D occupancy search, Theta dynamically routes them.

The system uses a stiffness factor derived from the Manipulability Index and Traction threshold:
$$\kappa_i = \alpha \left( \frac{1}{w(q_i)} \right) + \beta \left( \frac{\|\vec{F}_{tangential}\|}{\mu\|\vec{F}_{normal}\|} \right)$$

If an actuator is deemed highly stiff (high $\kappa$), the pathing engine delegates avoidance responsibility to the more "flexible" actuator, preserving safety and speed organically through localized negotiation.
