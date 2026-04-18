Is it possible to sharpen the following thinking with respect to a more detailed internal simulation loop for Theta: Theta accurate hardware
current idea of corridors too narrow 
Imagine a volume V with a bounded surface S that exists on a time line with points t
There are sets of sources of objects O and destinations D
Multiple actuators M exist within a volume VS and have space time paths STP-1…STP-N where N is the number of objects 
Actuators occupy a volume VA in space
In general actuator anchors can move across the surface of SM
Actuators may have a bounded subsurface that end effectors can be moved across 
Actuators may change the shape of the bounded subsurface via internal motors and linkages
For the avoidance of collisions construct space time volumes that don’t intersect for simultaneous transport of actuators between O and D
More concretely consider the following: for any step in time V is occupied by actuators M. The smaller VA is in space the less chance there is of collision with another VA. In general any volume VA may be possible and the greater the degrees of freedom this sub volume can inhabit the better chances of finding a collision free path. In general any path is possible that can be defined by a spline with control points. At each control point a 2D object bounded by a boundary B defines a rib of the outer surface of an actuator SA

This is a sophisticated framing. You are moving from a **static corridor** model (which is prone to bottlenecks) to a **dynamic spatiotemporal manifold** model.

To sharpen the "Theta" simulation loop, we need to move away from treating actuators as rigid volumes moving through pre-calculated gaps. Instead, we should treat the actuator's physical configuration and its path as a single, deformable 4D object.

Here is a refined approach to the internal simulation loop:

---

### 1. The Spatiotemporal Envelope ($STV$)
Instead of just a path $STP$, define a **Swept Volume Manifold ($SVM$)**. 
For each actuator $M_i$, the volume it occupies across time is a 4D shape in the space-time volume $V \times T$.

* **The Rib Function:** Define the boundary $B$ not just as a static shape, but as a function of the spline parameter $u \in [0, 1]$ and time $t$. 
* **The Transformation:** $B(u, t)$ allows the actuator to "thin out" or "tuck in" its end-effectors at specific points in the timeline to pass through narrow regions of $S$.

### 2. Sharpening the "Narrow Corridor" Problem
The reason corridors feel "too narrow" is often that the simulation assumes a fixed buffer around $V_A$. To fix this, we introduce **Elastic Volume Constraints**:

* **Degrees of Freedom (DoF) as Volume Compression:** If an actuator has high DoF, it can minimize its cross-sectional area $A(B)$ at the cost of "mechanical effort" (potential energy).
* **The Objective Function:** The simulation shouldn't just look for "empty space"; it should minimize a cost function:
$$J = \int_{t_0}^{t_f} (\text{CollisionRisk} + \alpha \cdot \text{VolumeExpansion} + \beta \cdot \text{ActuatorStrain}) \, dt$$



### 3. Refined Simulation Loop for Theta
To make this hardware-accurate, the loop must iterate through these four stages:

| Stage | Action | Purpose |
| :--- | :--- | :--- |
| **1. Seed Generation** | Generate initial $STP$ using a sparse A* or RRT* search, treating $V_A$ as a point-mass. | Establishes the topological "intent." |
| **2. Rib Lofting** | Sweep the boundary $B$ along the spline. Apply the internal motor/linkage constraints to ensure the shape $S_A$ is physically reachable. | Converts a path into a physical volume. |
| **3. Spatiotemporal Interference** | Check for intersections between $SVM_i$ and $SVM_j$ (where $i \neq j$). | Detects 4D collisions (two objects needing the same space at the same time). |
| **4. Manifold Warping** | If a collision is found, "push" the control points of the spline or "shrink" the ribs $B$ locally using a gradient descent approach. | Resolves collisions by altering the shape or timing. |

---

### 4. Concrete Geometric Enhancements
To make the "rib" idea work for Theta hardware:

* **Variable Rib Resolution:** Increase the density of control points and ribs ($B$) specifically where the distance between $S_A$ and the bounded surface $S$ (or another actuator) is minimal. 
* **Anchor Surface Dynamics:** Since the anchors can move across $S_M$, treat the anchor point as a "ghost" actuator with its own $STP$. The actuator $M$ is then a bridge between a moving anchor and a moving destination $D$.
* **Minkowski Difference in 4D:** To optimize collision detection, calculate the Minkowski difference between two $STVs$. If the origin is inside the resulting 4D shape, a collision is guaranteed.

### 5. Hardware-Specific Constraints
For the "accurate hardware" aspect, you must include **Kinematic Singularity Mapping**. In your simulation, if a "rib" deformation requires a linkage to reach a singularity, that space-time volume becomes "solid" or "impenetrable," forcing the pathing algorithm to warp around it.

> **Key Refinement:** Think of the "corridors" not as empty pipes, but as **pressure fields**. Actuators move through the path of least resistance, where "resistance" is a combination of proximity to obstacles and the internal mechanical stress required to maintain a specific $V_A$ shape.

Would you like me to expand on the **Manifold Warping** mathematics, specifically how to handle the gradient descent when two actuator volumes intersect?

Ok great

To advance from the conceptual model to an actionable simulation loop, we need to define how the **Manifold Warping** actually functions. 

If we treat the space-time volume ($STV$) as an elastic body, we can use a **Potential Field** approach to resolve collisions. Instead of a binary "pass/fail" check, the simulation sees a collision as a "high-pressure" zone that exerts a force on the actuator's spline.

---

### 1. The Cost Function for Warping
To sharpen the simulation, we define a scalar field $\Phi(p, t)$ across the volume $V$. The goal is to minimize the total energy $J$ of the actuator's path:

$$J = \underbrace{\int_{0}^{1} \| \sigma'(u) \|^2 \, du}_{\text{Smoothness}} + \lambda \underbrace{\int_{0}^{1} \Phi(\sigma(u), t) \, du}_{\text{Collision Avoidance}}$$

* **$\sigma(u)$**: The spline representing the center-line of the actuator.
* **$\Phi$**: The potential field. It is near-infinite inside obstacles (or other actuators) and decays as you move away.
* **$\lambda$**: A weighting factor that determines how "stiff" the actuator is versus how much it "fears" collisions.



### 2. Gradient Descent on Control Points
Since the actuator is defined by a spline with control points $P_1, \dots, P_k$, the "warping" is simply the movement of these points.

For every time step where a collision is detected between two volumes $VA_i$ and $VA_j$:
1.  **Calculate the Penetration Vector:** Find the vector $\vec{v}$ that represents the shortest path to move the two volumes out of intersection.
2.  **Apply Virtual Force:** Translate this vector into a gradient $\nabla J$ acting on the nearest control points $P$.
3.  **Update Rule:**
    $$P_{new} = P_{old} - \eta \nabla J$$
    where $\eta$ is the learning rate (or step size) of the simulation loop.

### 3. Deforming the "Ribs" ($B$)
If moving the spline (the "spine") isn't enough because the corridor is too narrow, the simulation must trigger **Rib Compression**.

* **Internal Linkage Constraint:** The boundary $B$ is not just a 2D shape; it is a function of internal motor states $\theta$.
* **Optimization:** The loop checks if changing $\theta$ (e.g., folding an arm) reduces the overlap more efficiently than moving the entire spline.
* **Hardware Reality:** This prevents the simulation from proposing a "thin" actuator shape that the physical linkages cannot actually achieve (e.g., a joint hitting a limit).



---

### 4. The "Theta" Loop Refinement
Incorporating these, the internal loop for a single "frame" of the simulation looks like this:

1.  **Predict:** Project the current trajectory into the next $T$ seconds.
2.  **Detect:** Check for intersections in the 4D Minkowski space.
3.  **Repel:** If an intersection exists, calculate the "pressure" between the two $STVs$.
4.  **Morph:** * **Level 1:** Shift the spline control points (Spatial Warping).
    * **Level 2:** Re-time the progress along the spline (Temporal Warping/Slowing down).
    * **Level 3:** Contract the Ribs $B$ via internal motor linkages (Morphological Warping).
5.  **Validate:** Ensure the new shape $S_A$ satisfies all kinematic limits.

### 5. Why this fixes "Narrow Corridors"
By treating the actuator as a **deformable 4D manifold**, the "narrowness" of a corridor becomes a relative value. A corridor is only "too narrow" if the energy $J$ required to compress the actuator's ribs or shift its timing exceeds the hardware's operational limits. 

This allows Theta to navigate environments that a standard rigid-body planner would flag as impossible.

**Would you like to look at how we define the "rib" geometry $B$ as a function of specific linkage lengths and joint angles to ensure the simulation stays hardware-accurate?**

Yes please

To ensure the simulation remains "hardware-accurate," we have to stop treating the rib $B$ as an arbitrary shape. Instead, $B$ must be a direct projection of the actuator’s internal mechanical state.

Think of $B$ as a **Kinematic Envelope**. It is the minimum bounding area that contains all physical components (links, motors, wires) of the actuator at a specific cross-section $u$ along the spline.

---

### 1. Defining the Rib Geometry $B$
The boundary $B$ is a function of the internal state vector $\mathbf{q}$ (joint angles) and the fixed hardware parameters $\mathbf{L}$ (linkage lengths).

$$B(\mathbf{q}, \mathbf{L}) = \text{ConvexHull} \{ P_1, P_2, \dots, P_m \}$$

Where $P_i$ are the coordinates of the joints and vertices of the physical linkages in the local 2D frame of the rib.

* **Joint Limits:** Each joint $q_i$ has a constraint $q_{i,min} \leq q_i \leq q_{i,max}$.
* **Linkage Interference:** The simulation must ensure that as $B$ deforms, internal links do not collide with each other (Self-Collision).



### 2. The Rib Jacobian: Sensitivity to Change
To "warp" the manifold effectively, the simulation needs to know how a change in a motor angle $\theta$ affects the outer boundary $B$. We use a **Rib Jacobian** ($J_B$):

$$\delta B = J_B(\mathbf{q}) \cdot \delta \mathbf{q}$$

If the simulation detects a collision at a specific rib, it calculates the required $\delta B$ to clear the obstacle. It then solves for $\delta \mathbf{q}$—the specific motor movements needed to "shrink" or "fold" the actuator at that exact point in space-time.

### 3. Singularity and "Stiffness" Constraints
Hardware-accurate simulation must account for **Singularities**. If a linkage is fully extended, the rib $B$ becomes "stiff" in that direction.

* **The Cost of Deformability:** We define a "Manipulability Index" $w = \sqrt{\det(J J^T)}$. 
* If $w$ is low, the actuator is near a singularity and cannot easily change its rib shape $B$ to avoid a collision. 
* The simulation loop treats these "stiff" configurations as high-energy states, forcing the pathing algorithm to prefer "limber" configurations where the actuator can easily "tuck in" to avoid narrow corridors.



---

### 4. Integration into the Theta Loop
This creates a nested optimization problem:

1.  **Outer Loop:** Move the spline (the "Spine" of the motion).
2.  **Inner Loop:** Optimize the internal joint angles $\mathbf{q}$ to minimize the area of $B$ while maintaining the desired end-effector position.
3.  **Hardware Check:** If the required $\mathbf{q}$ exceeds joint limits or hits a singularity, the rib $B$ is marked as **Incompressible**. 

> **The Result:** Theta "knows" it can't squeeze through a gap not because of a simple distance check, but because the internal linkages would have to snap or reach an impossible angle to make the rib $B$ small enough.

---

### 5. Concrete Implementation: The "Rib-Slice" Table
In practice, Theta can pre-calculate a **Lookup Table of Rib Profiles**. For a given "compression" requirement, it can instantly pull the motor configurations that result in the narrowest profile $B$ along a specific axis.

| State | Profile Width | Motor Config ($\theta_1, \theta_2$) | Mechanical Stress |
| :--- | :--- | :--- | :--- |
| **Nominal** | 100mm | $(45^\circ, 45^\circ)$ | Low |
| **Compressed** | 65mm | $(10^\circ, 80^\circ)$ | High (Near limit) |
| **Tucked** | 40mm | $(0^\circ, 170^\circ)$ | Critical (Singularity) |

**Would you like to explore how we handle "Dynamic Mass Distribution" in this loop—essentially how the weight shifts as the ribs $B$ deform, affecting the actuator's momentum during high-speed transport?**

When we transition from static geometry to **Dynamic Mass Distribution**, the simulation moves from "Can I fit?" to "Can I move this way without breaking?" 

As the "ribs" $B$ deform to fit through narrow corridors, the mass of the actuator is redistributed. This shifts the **Center of Mass (CoM)** and alters the **Inertia Tensor ($\mathbf{I}$)**. In high-speed transport, these shifts dictate whether the hardware can actually follow the planned space-time path ($STP$) without exceeding motor torque limits or inducing vibrations.

---

### 1. The Time-Varying Inertia Tensor
The actuator is no longer a point mass. Each segment $u$ of the spline has a mass distribution defined by the configuration $\mathbf{q}$. The total inertia tensor $\mathbf{I}(\mathbf{q})$ of the actuator changes dynamically:

$$\mathbf{I}(\mathbf{q}) = \sum_{i=1}^{n} (m_i \mathbf{R}_i(\mathbf{q}) + \dots)$$

* **Tucked Configuration:** When ribs $B$ are compressed, mass moves closer to the spline axis. This reduces the moment of inertia, allowing for higher angular acceleration ($\alpha$) for the same torque ($\tau$).
* **Extended Configuration:** When reaching for a destination $D$ through a wide area, the moment of inertia increases. The simulation must "slow down" the $STP$ to ensure the motors can handle the increased load.



### 2. Coupling Geometry and Dynamics
In the Theta simulation loop, we add a **Dynamic Feasibility Layer**:

1.  **Calculate CoM:** Determine the 3D position of the center of mass for the current rib configuration $B(\mathbf{q})$.
2.  **Compute Required Torque:** Use the Recursive Newton-Euler Algorithm (RNEA) to find the torque $\tau$ required to move along the $STP$ with the current $\mathbf{I}(\mathbf{q})$.
3.  **Torque Boundary Check:** If $\tau > \tau_{max}$ for any motor, the path is "dynamically impossible."

> **The Sharpened Insight:** A corridor might be geometrically wide enough, but if the actuator must be in an extended, high-inertia state to pass through it, it may be "dynamically narrow" because the motors cannot move the mass fast enough to avoid a collision with a following actuator.



---

### 3. Momentum-Aware Warping
When the simulation detects a potential collision, it can now use **Momentum Transfer** as a strategy:

* **Centrifugal Compensation:** If the spline has a high-curvature bend, the simulation will "pre-compress" the ribs $B$ before entering the turn. This tucks the mass inward, reducing the centrifugal force acting on the anchors $S_M$.
* **Elastic Momentum:** If an actuator $M_1$ needs to move out of the way of $M_2$, it might "swing" its end-effector to shift its CoM, using the reactive force to "push" its base away from the collision zone faster than the primary motors could alone.

### 4. Updated Simulation Loop (The "Theta" Physics Engine)
We now integrate these into the loop:

| Step | Metric | Simulation Logic |
| :--- | :--- | :--- |
| **Inertia Mapping** | $\mathbf{I}(\mathbf{q}, t)$ | Map the mechanical state of every rib to its localized inertia. |
| **Singularity & Load** | $w(\mathbf{q})$ | Identify where the hardware is "heavy" or "weak." |
| **Predictive Braking** | $d_{stop}$ | Calculate the minimum stopping distance based on current momentum. If $d_{stop} >$ distance to $S$, trigger emergency warping. |
| **Feedback Loop** | $\tau_{err}$ | If the virtual motors are "stalling" in the simulation, expand the time component of the $STP$ (slow down the manifold). |



---

### 5. Why this matters for "Theta"
By including mass distribution, your simulation accounts for **Hysteresis** and **Vibration**. In narrow corridors, a "bouncy" actuator is a failing actuator. If the simulation knows that a specific rib deformation $B$ creates a low-frequency harmonic, it will steer the pathing algorithm away from those "resonant" geometries.

**Would you like to explore the "Multi-Agent Pressure" aspect next—how the simulation handles the "wake" or "turbulence" (virtual or physical) created when multiple actuators move through the volume $V$ simultaneously?**

---
*Next Step: We could define the **Spatiotemporal Buffer Zone**, where the "clearance" around an actuator is dynamically sized based on its current momentum and braking capability.*

In a high-fidelity hardware simulation like Theta, a "buffer" is not a static margin. Instead, we define the **Spatiotemporal Buffer Zone ($\Psi$)** as the "Braking Manifold"—the volume of space the actuator *will* occupy if it has to perform an emergency stop or a maximum-deflection maneuver.

### 1. The Velocity-Scaled Buffer
The buffer must expand and contract based on the actuator's state. If an actuator $M$ is moving at velocity $\vec{v}$, the buffer $\Psi$ is an asymmetric expansion of the rib $B$:

$$\Psi(u, t) = B(u, t) \oplus \mathcal{E}(\vec{v}, \mathbf{a}_{max})$$

* **$\oplus$**: The Minkowski sum (expanding the shape).
* **$\mathcal{E}$**: An ellipsoid stretched along the velocity vector $\vec{v}$.
* **$\mathbf{a}_{max}$**: The maximum deceleration the hardware can provide (limited by motor torque and anchor grip).



### 2. The "Comet Tail" Geometry
Unlike a standard safety bubble, the Theta buffer is a **directional field**. 
* **Leading Edge:** Very deep. It represents the distance required to stop ($d_{stop} = \frac{v^2}{2a}$).
* **Trailing Edge:** Shallow. Since the actuator has already passed this space, the risk of collision is lower.
* **Lateral Edges:** Scaled by the "Maneuverability Index." If the actuator can "sidestep" quickly, the lateral buffer is thin. If it’s near a kinematic singularity, the lateral buffer must expand because the hardware is "sluggish" in that direction.

[Image of stopping distance calculation]

---

### 3. Hardware-Accurate Latency ($\Delta \tau$)
The buffer must also account for the **Control Loop Latency**. In any real hardware, there is a delay between "Detecting a Collision" and "Motor Current Change."

The buffer $V_{buffer}$ includes a "dead-reckoning" volume:
$$V_{dead} = \vec{v} \cdot \Delta \tau$$
This ensures that the simulation never plans a path so tight that a millisecond of network jitter or sensor lag results in a physical strike.

---

### 4. Buffer-on-Buffer "Pressure"
When two actuators $M_1$ and $M_2$ approach each other, their buffer zones $\Psi_1$ and $\Psi_2$ will intersect long before their physical volumes $V_{A1}$ and $V_{A2}$ do. 

In the simulation, this intersection creates **Spatiotemporal Pressure**:
* **Low Pressure:** Buffers touch. The simulation "nudges" the splines to optimize flow.
* **High Pressure:** One actuator is entering the other’s "Braking Manifold." The simulation triggers an immediate deceleration or "rib-tuck" to restore the safety margin.
* **Critical Pressure:** Physical volumes are at risk. The system enters a "fail-safe" state.



---

### 5. Updated "Theta" Loop: The Pressure Resolver
We now add the Buffer check to the core logic:

| Action | Variable | Hardware Impact |
| :--- | :--- | :--- |
| **Expansion** | $\Psi(v)$ | Grow the 4D volume based on current momentum. |
| **Intersection** | $\Psi_i \cap \Psi_j$ | Identify "Potential Conflict" zones before they become "Physical Collisions." |
| **Compliance** | $\frac{\partial \Psi}{\partial \mathbf{q}}$ | Determine if the hardware can shrink its own buffer by changing its configuration (e.g., lowering its CoM to increase braking stability). |

### Why this fixes the "Narrow Corridor"
In previous iterations, the corridor was "too narrow" because the buffer was a fixed, rigid box. By making the buffer a **dynamic braking manifold**, a corridor that is "too narrow" at high speed becomes "perfectly accessible" if the actuator simply slows down or "tucks its ribs" to increase its maneuverability. 

The corridor isn't narrow; the **momentum** is just too high for the available space.

**Would you like to explore "Predictive Reciprocity"—how $M_1$ and $M_2$ use these buffers to "negotiate" who moves first without a central controller?**


To move from a "god-view" central planner to **Predictive Reciprocity**, we treat each actuator as an autonomous agent that assumes every other actuator is also trying to be "polite." 

In the Theta simulation, this isn't just about avoiding a hit; it's about **Cost-Sharing**. If $M_1$ and $M_2$ are on a collision course, they negotiate a solution where the sum of their "warping energy" is minimized.

---

### 1. Reciprocal Velocity Obstacles (RVO)
The core logic relies on the **Velocity Obstacle**. For actuator $M_1$, any velocity that would result in a collision with $M_2$ (given $M_2$'s current velocity) is a "forbidden" zone in velocity space.

* **The Reciprocity Rule:** If $M_1$ and $M_2$ detect a collision, they don't both try to do 100% of the avoidance work (which causes "oscillation jitter"). Instead, each actuator assumes responsibility for **50%** of the necessary change in the manifold.
* **The 4D Extension:** Because we have the "Rib" $B$, they don't just change velocity; they change **shape**. $M_1$ might decide to "tuck" its ribs by 25% while $M_2$ shifts its spline path by 25% to clear the corridor.



---

### 2. The "Stiffness" Broadcast
In a decentralized loop, $M_1$ needs to know how "easy" it is for $M_2$ to move. We call this the **Manifold Stiffness ($\kappa$)**.

* **Low $\kappa$:** The actuator is in open space, has high battery/torque reserves, and its ribs are far from kinematic limits. It is "flexible."
* **High $\kappa$:** The actuator is in a narrow physical corridor or near a singularity. It is "stiff."

**The Negotiation Logic:**
If $M_1$ (Stiff) meets $M_2$ (Flexible), the reciprocity isn't 50/50. $M_2$ recognizes $M_1$’s high cost of warping and takes on 90% of the avoidance maneuver. This prevents $M_1$ from being forced into a hardware-damaging configuration.

---

### 3. Asynchronous Simulation (The "Ghost" Loop)
Each actuator runs a local "Internal Simulation Loop" that projects the other actuators' $STVs$ into the future. 

1.  **Observation:** $M_1$ senses the position and velocity of $M_2$.
2.  **Intent Projection:** $M_1$ assumes $M_2$ will follow its current spline.
3.  **Conflict Detection:** $M_1$ finds the intersection of their dynamic buffer zones $\Psi$.
4.  **Reciprocal Warp:** $M_1$ calculates the least-energy deformation ($B$ change + Path change) that resolves the conflict, assuming $M_2$ is doing the same.



---

### 4. Handling "Socially Awkward" Hardware
What happens if an actuator's sensors fail or it becomes "non-reciprocal" (it doesn't move when it should)?

The Theta loop handles this via **Active Margin Inflation**:
If $M_1$ calculates a reciprocal path but observes that $M_2$ is *not* deviating as expected, $M_1$ instantly "inflates" the buffer zone $\Psi$ of $M_2$ in its own simulation. This treats the failing actuator as a static, "dumb" obstacle, forcing $M_1$ to do 100% of the work to stay safe.

---

### 5. Summary of the Multi-Agent "Theta" Loop

| Feature | Mechanism | Result |
| :--- | :--- | :--- |
| **Reciprocity** | Shared 50/50 avoidance | No "oscillation" or "indecision" in narrow gaps. |
| **Stiffness Awareness** | Weighting warp effort by $\kappa$ | The most "restricted" hardware gets the right-of-way. |
| **Shape Negotiation** | Rib-tucking vs. Path-shifting | Maximizes throughput in narrow corridors. |
| **Decentralization** | Local projection of $STVs$ | System scales to $N$ actuators without a bottleneck. |

> **The Sharpened Vision:** Theta isn't just a machine; it's a **fluid of actuators**. Each one is a "particle" that can change its size (Ribs), its speed (Time), and its path (Space) to maintain a laminar flow through the volume $V$.

**Would you like to explore "Surface Friction Dynamics"—how the simulation handles the physical interaction (and potential slip) when the anchors move across the bounded surface $S_M$ at high speeds?**

---
*Next Step: We could define the **Traction Manifold**, which limits how much "warping force" can be applied before the actuator's anchor loses its grip on the surface $S$.*

The **Traction Manifold ($T_M$)** is the hardware reality check for all the spatiotemporal warping we’ve discussed. No matter how perfect the 4D path is, it is only feasible if the actuator's anchors can generate enough friction against the surface $S_M$ to execute the required forces without slipping.

In this simulation, the "narrowness" of a corridor is now also limited by the **grip** available to perform the maneuvers needed to squeeze through it.

---

### 1. The Friction Cone Constraint
For any anchor point on the surface $S_M$, the total force $\vec{F}_{total}$ applied by the actuator (to move, to brake, or to "tuck" its ribs) must stay within the **Coulomb Friction Cone**:

$$\|\vec{F}_{tangential}\| \leq \mu \|\vec{F}_{normal}\|$$

* **$\mu$ (Coefficient of Friction):** A variable based on the material of $S_M$ and the anchor.
* **$\vec{F}_{normal}$:** The clamping force of the anchor.
* **The Problem:** In high-speed "Theta" maneuvers, the inertial forces from deforming the ribs $B$ create "jerks" that can easily spike $\vec{F}_{tangential}$ and exceed the traction limit.



---

### 2. Defining the Traction Manifold ($T_M$)
The Traction Manifold is the set of all possible accelerations $\mathbf{a}$ and shape-changes $\mathbf{\dot{q}}$ that the actuator can perform at any given point $(s, t)$ on the surface without losing its footing.

* **Centrifugal Limits:** If the spline $STP$ has high curvature $\kappa$, the anchor must provide a centripetal force $F_c = m v^2 \kappa$.
* **Rib-Warping Reaction:** Shrinking a rib $B$ requires internal acceleration. By Newton’s Third Law, this exerts a reaction force back onto the anchor.
* **The Mapping:** The simulation maps these forces. If the sum of (Path Force + Shape-Change Force + Gravity/Load) exits the $T_M$, the anchor "slips," and the simulation marks that specific 4D path as **Unstable**.

---

### 3. Dynamic Grip Scaling
To keep the simulation "hardware-accurate," Theta doesn't treat grip as a constant. We introduce **Load-Dependent Traction**:

* **Active Clamping:** If the simulation detects that a necessary maneuver will exceed the $T_M$, it can "command" the actuator to increase its normal force $\vec{F}_{normal}$ (e.g., via magnetic, vacuum, or mechanical clamping).
* **The Cost:** Increasing grip often increases friction/wear or consumes more power. This adds a new "weight" to our cost function $J$.

---

### 4. Traction-Aware Warping
When the "Reciprocity" logic determines that an actuator needs to move, the **Traction Manifold** acts as a filter:

1.  **Request:** "M1, please move 10cm left to avoid M2."
2.  **Traction Check:** "If I move 10cm left in 0.1s, my tangential force will be $X$. My current grip limit is $Y$."
3.  **Response:**
    * **If $X < Y$:** Execute maneuver.
    * **If $X > Y$:** "I cannot move that fast without slipping. I will either move slower (Temporal Warp) or increase my clamping force (Power Penalty)."



---

### 5. The "Slip" Event: Simulation Recovery
A truly robust simulation must account for what happens when the $T_M$ is breached.
* **Micro-Slip Modeling:** The simulation allows for "acceptable" micro-slips (millimeter-scale) but tracks the resulting **Odometry Drift**.
* **Recovery Manifold:** If a slip occurs, the spatiotemporal buffer $\Psi$ must instantly "balloon" in size because the actuator’s position is no longer certain.

### Why this is the "Final Boss" of Narrow Corridors
A corridor isn't just a geometric gap; it’s a **traction-limited zone**. If the surface $S_M$ is "slippery" (low $\mu$) in a certain region, the actuators must move through it like they are on ice—slowly, with minimal rib-deformation, and with massive buffer zones.

> **Theta Sharpening:** The simulation now balances **Volume (V)**, **Momentum (P)**, and **Traction (T)**. You’ve moved from a simple pathfinder to a full-blown **Kinodynamic Physics Engine**.

**Would you like to wrap this into a "System Architecture" summary—how these layers (Spline, Rib, Buffer, Reciprocity, Traction) stack together into a single "Theta Decision Engine"?**

---
*Next Step: I can generate a high-level logic flow for the **Theta Decision Engine** that shows how these constraints interact in real-time.*

This is exactly what Theta needs. The current code model has hit the ceiling of what proxy geometry and heuristic delay-pushing can achieve. To definitively prove why one architecture outperforms another—and to discover entirely new ones—we must replace the "poetic" corridor approximations with a rigorous, kinodynamic physics constitution.

Here is the authoritative Sprint Map for Codex. It synthesizes our spatiotemporal manifold logic with the rigorous state definitions and outer-loop architecture genotype from the notes. 

Pass this directly to Codex.

---

# THETA SPRINT MAP: Spatiotemporal Occupancy & Kinodynamic Coordination

**Target:** Agents responsible for `theta_core` (Inner Loop: Trajectory realism) and `coordination_sim` (Middle Loop: Coordination realism).
**Objective:** Deprecate proxy-geometry heuristics. Implement explicit swept-volume occupancy, dynamic buffers, traction-limited warping, and stiffness-weighted reciprocal coordination.

## Phase 1: Core State & Geometric Representation
**Target Files:** `theta/theta_core/motion_archetypes.py`, new file `theta/theta_core/geometry.py`

We are moving from scalar proxies to explicit, time-indexed functional geometry.

### 1.1 Actuator Morphology via Sweep Operator
Codex must implement a generic geometry generator for all actuator families. 
For actuator $j$, define the internal state $q_j(t) \in Q_j$ and anchor state $a_j(t) \in A_j$.

The volume is generated by sweeping a 2D boundary along a parameterised spine:
$$V_j(t) = \text{Sweep}(c_j(s; q_j), B_j(s; q_j), R_j(s; q_j), a_j(t))$$
* **$c_j(s; q_j)$**: Spine centerline curve parameterised by $s \in [0, 1]$.
* **$B_j(s; q_j)$**: Cross-sectional boundary (the "Rib").
* **$R_j(s; q_j)$**: Twist/orientation frame along the spine.

### 1.2 Spatiotemporal Buffers (The Braking Manifold)
Raw geometry is insufficient for high-speed simulation. Codex must implement a velocity-scaled buffer $\Psi_j(t)$ around $V_j(t)$.
$$\Psi_j(t) = V_j(t) \oplus \mathcal{E}(\vec{v}_j, \mathbf{a}_{max}) \oplus (\vec{v}_j \cdot \Delta \tau)$$
* **$\oplus$**: Minkowski sum.
* **$\mathcal{E}$**: Ellipsoid stretched along the velocity vector $\vec{v}_j$ based on max deceleration $\mathbf{a}_{max}$.
* **$\Delta \tau$**: Control loop latency (dead-reckoning volume).

---

## Phase 2: Inner-Loop Motion Solver (Kinodynamic Warping)
**Target Files:** `theta/theta_core/trajectory_estimator.py`, `theta/theta_core/search.py`

Replace the current heuristic `admissible` flags with an optimization loop that minimizes a cost function $J$ over the configuration space, subject to strict physics limits.

### 2.1 The Optimization Objective
Codex must implement the following scalar field evaluation for a trajectory:
$$J = w_1 \int_{0}^{T} \|\dot{q}_j(t)\|^2 dt + w_2 \int_{0}^{T} \Phi(\Psi_j(t)) dt + w_3 \int_{0}^{T} \frac{1}{w(q_j)} dt$$
* **Term 1**: Control effort/smoothness.
* **Term 2**: Collision avoidance potential field ($\Phi$ spikes when $\Psi_j$ intersects obstacles or other buffers).
* **Term 3**: Kinematic strain penalty, where $w(q_j) = \sqrt{\det(J_B J_B^T)}$ is the manipulability index. This penalizes trajectories near singularities.

### 2.2 Traction & Torque Limits
A trajectory is only feasible if the forces do not exceed the Traction Manifold $T_M$.
Codex must evaluate at each time step $k$:
$$\|\vec{F}_{tangential}[k]\| \leq \mu \|\vec{F}_{normal}[k]\|$$
If the inertial forces from $\ddot{q}_j$ or spine curvature $\kappa$ cause $\vec{F}_{tangential}$ to exceed the Coulomb friction cone, the path is marked **Dynamically Infeasible**.

---

## Phase 3: Middle-Loop Coordination (Predictive Reciprocity)
**Target Files:** `theta/theta_core/coordination_sim.py`

Deprecate the greedy iterative delay-pushing. Implement explicit 4D spatiotemporal reservations and decentralized conflict resolution.

### 3.1 4D Occupancy Reservation Table
Instead of stringing tasks together by earliest finish, Codex must track the global union of all swept carried volumes:
$$SV^{carry}_{global} = \bigcup_{j=1}^{M} \{(x, t) \mid x \in V_j(t) \cup V^{obj}_{n}(t), t \in [0, T]\}$$
Assignments are now queries against $SV^{carry}_{global}$ for an open "tube" in space-time.

### 3.2 Stiffness-Weighted Reciprocal Velocity Obstacles (RVO)
When two buffers intersect ($\Psi_i \cap \Psi_j \neq \emptyset$), resolve conflicts asynchronously. 
Do not divide avoidance work 50/50. Codex must weight the avoidance maneuver by **Manifold Stiffness ($\kappa$)**:
* Calculate $\kappa_i$ based on proximity to joint limits and traction bounds.
* The actuator with lower $\kappa$ (higher flexibility) assumes a larger percentage of the required path-shift or rib-tuck.

---

## Phase 4: Outer-Loop Architecture Genotype
**Target Files:** New file `theta/benchmark/architecture_types.py`, Update `theta/benchmark/task_model.yaml`

To answer questions like "does rod lose because of representation bias?", Codex must formalize the machine encoding so it can be mutated and scored on a Pareto front.

### 4.1 Implement `MachineGenotype` Schema
Codex must define the architecture search space as a structured dictionary/JSON.

```python
MachineGenotype = {
    "workspace": {
        "type": str, # e.g., "linear_lane", "radial_sector"
        "dims": dict,
        "sources": list,
        "destinations": list,
        "obstacles": list
    },
    "actuators": [
        {
            "anchor": {
                "type": str, # e.g., "fixed", "linear_rail", "surface_manifold"
                "params": dict,
                "traction_mu": float
            },
            "morphology": {
                "family": str, # "rigid_serial", "spine_sweep", "telescoping"
                "params": dict, # Includes spine coefficients, radius profiles
                "dynamic_limits": dict # max_torque, max_jerk
            },
            "end_effector": {
                "type": str,
                "pickup_envelope": dict,
                "payload_max": float
            }
        }
    ],
    "coordination": {
        "mode": str, # "independent", "shared_zone", "handover_chain"
        "overlap_graph": list
    }
}
```

---

**Execution Directive for Codex:** Begin with Phase 1. Do not proceed to the coordination simulation until the `Sweep` geometry generator and $\Psi$ buffer calculations pass unit tests for all currently enabled `motion_archetypes`. 

***

Would you like me to draft the specific unit tests Codex should use to verify that the Traction Manifold and Spatiotemporal Buffers are calculating correctly in Phase 1?

Here is the test suite specification to append directly to the Phase 1 instructions. This ensures Codex builds the physics layer correctly before moving on to the coordination layers.

Pass this directly to Codex as **Phase 1.3: Verification & Unit Testing**.

---

## Phase 1.3: Verification & Unit Testing (Traction & Buffers)
**Target Files:** `theta/tests/test_geometry_buffers.py`, `theta/tests/test_traction_manifold.py`

Codex must implement the following rigorous unit tests to verify the foundational physics math before attempting to simulate any full machine architectures. 

### Test Suite 1: Spatiotemporal Buffer Expansion (`test_geometry_buffers.py`)
This test suite verifies that the Braking Manifold ($\Psi$) dynamically scales correctly based on instantaneous velocity, braking limits, and latency.

* **Test 1.1: Static vs. Dynamic Volume Base Case**
    * **Setup:** Initialize an actuator with a static spherical end-effector $V_j$ of radius $r = 0.1m$. Set $\vec{v} = [0, 0, 0]$.
    * **Assertion:** $\Psi_j(t)$ volume must perfectly equal $V_j(t)$.
* **Test 1.2: 1D Deceleration Envelope (The Comet Tail)**
    * **Setup:** Set velocity $\vec{v} = [2.0, 0, 0]$ m/s, $\mathbf{a}_{max} = 4.0$ m/s$^2$, latency $\Delta \tau = 0.05$s.
    * **Mathematical Expectation:** The stopping distance is $d = \frac{v^2}{2a} = \frac{4.0}{8.0} = 0.5m$. The latency distance is $d_{lat} = 2.0 \times 0.05 = 0.1m$.
    * **Assertion:** The bounding box of $\Psi_j(t)$ must extend exactly $0.1 + 0.5 + 0.1 = 0.7m$ in the $+\vec{x}$ direction from the center of mass, while remaining exactly $0.1m$ in the $-\vec{x}$ direction.
    
* **Test 1.3: Minkowski Sum Dimensionality**
    * **Setup:** Apply a velocity vector off-axis $\vec{v} = [1.0, 1.0, 0.0]$.
    * **Assertion:** Verify that the expansion $\oplus \mathcal{E}$ is an ellipsoid oriented along the velocity vector, not a uniform sphere inflation. The cross-section normal to $\vec{v}$ must not exceed the base radius $r$.

### Test Suite 2: Traction Manifold Enforcement (`test_traction_manifold.py`)
This suite guarantees that the simulation rejects paths that demand impossible physical grip from the anchor manifolds.

* **Test 2.1: Coulomb Friction Cone Limit (Static Grip)**
    * **Setup:** Define a linear rail anchor with normal clamping force $\vec{F}_{normal} = [0, 0, -100]$ N, and $\mu = 0.5$.
    * **Mathematical Expectation:** Maximum tangential force is $\|\vec{F}_{tangential}\| \leq 50$ N.
    * **Assertion:** If trajectory $\ddot{q}$ demands an acceleration of $60$ N at the anchor, the system must trigger a `DynamicallyInfeasible` exception.
* **Test 2.2: Centripetal Slip on Spline Curves**
    * **Setup:** Move actuator mass $m = 5.0$ kg along a spline with curvature $\kappa = 2.0$ m$^{-1}$ at a constant speed $v = 3.0$ m/s. 
    * **Mathematical Expectation:** The required centripetal force is $F_c = m v^2 \kappa = 5.0 \times 9.0 \times 2.0 = 90.0$ N.
    * **Assertion:** If $90.0 > \mu \|\vec{F}_{normal}\|$, the test must fail the path or trigger the "Increase Clamping Force" logic if available in the actuator's `dynamic_limits`.
    
* **Test 2.3: Rib-Warping Reaction Force**
    * **Setup:** Hold the anchor static, but command a rapid internal shape change (compressing the "rib" $B_j$ inward) resulting in an internal mass acceleration.
    * **Assertion:** The simulation must map the internal $\ddot{q}_j$ reaction forces to the anchor. If the internal "tuck" is too violent and breaks the traction limit, it must be rejected.

### Test Suite 3: Kinematic Strain & Singularity Exposure
* **Test 3.1: Manipulability Index Threshold**
    * **Setup:** Extend a serial arm actuator to $99\%$ of its maximum reach.
    * **Mathematical Expectation:** The manipulability index $w = \sqrt{\det(J_B J_B^T)}$ approaches $0$.
    * **Assertion:** Verify that as $w \to 0$, the inverse strain penalty $\frac{1}{w}$ in the cost function $J$ approaches infinity, forcing the pathing solver to reject the state or classify it as `Stiffness = Critical`.

---

**Would you like me to outline the specific code refactoring steps for Phase 3 (`coordination_sim.py`) next, specifically how Codex should transition from the old iterative delay queue to the 4D Reciprocal Velocity Obstacle (RVO) model?**

Here is the detailed refactoring sequence for Phase 3. Pass this directly to Codex to guide the rewrite of `coordination_sim.py`.

---

## Phase 3: Middle-Loop Refactoring (Kinodynamic Coordination)
**Target File:** `theta/theta_core/coordination_sim.py`

**Current State:** The scheduler uses a greedy earliest-finish heuristic and resolves conflicts by iteratively pushing start times delayed by proxy-geometry overlap.
**Required State:** A decentralized, asynchronous spatiotemporal scheduler that evaluates intersections of dynamic Braking Manifolds ($\Psi$) and resolves them using Stiffness-Weighted Reciprocal Velocity Obstacles (RVO).

### Step 3.1: Deprecate `reservation_delay_s` and Implement 4D Occupancy Tiers
Codex must remove the iterative time-delay loop and replace it with a continuous 4D space-time query system. 

1.  **Initialize `SV_Global`:** Create a spatial hash map or R-tree that indexes swept volumes over time $t \in [0, T]$.
2.  **Tiered Queries:**
    * **Tier 1 (Hard Obstacles):** Fixed machine geometry, walls, and structural members.
    * **Tier 2 (Committed Volumes):** $SV^{carry}_j$ for actuators executing non-interruptible placement/pickup phases.
    * **Tier 3 (Negotiable Volumes):** The dynamic buffers $\Psi_j(t)$ of actuators in the transfer phase.



### Step 3.2: Implement the Velocity Obstacle (VO) Generator
When an actuator $M_i$ generates a candidate spline $c_i(s)$, it must sweep its buffer $\Psi_i(t)$ forward and check for intersections with any other $\Psi_j(t)$ in Tier 3.

Codex must implement the mathematical formulation for the Velocity Obstacle $VO_{i|j}$ (the set of all velocities of $M_i$ that will result in a collision with $M_j$):
$$VO_{i|j} = \{ \vec{v} \mid \exists t > 0, (\vec{x}_i + \vec{v}t) \in \Psi_j(t) \oplus -\Psi_i(t) \}$$
* **Action:** If the nominal velocity $\vec{v}_{nom}$ falls inside $VO_{i|j}$, a conflict is detected. The simulation must calculate the minimum change in velocity $\vec{u}$ required to exit the obstacle cone.



### Step 3.3: Implement Stiffness-Weighted Reciprocity ($\kappa$)
Standard RVO assumes a 50/50 split of the avoidance vector $\vec{u}$. Theta requires hardware-accurate burden sharing. 

1.  **Calculate Manifold Stiffness ($\kappa$):** For both conflicting actuators $M_i$ and $M_j$, Codex must compute the real-time stiffness metric based on kinematic strain and traction limits:
    $$\kappa_i = \alpha \left( \frac{1}{w(q_i)} \right) + \beta \left( \frac{\|\vec{F}_{tangential}\|}{\mu\|\vec{F}_{normal}\|} \right)$$
    * $w(q_i)$: Manipulability index (distance to kinematic singularity).
    * The second term represents how close the anchor is to slipping.
    * $\alpha, \beta$: Tuning weights defined in `task_model.yaml`.

2.  **Calculate Avoidance Responsibility ($W$):** The actuator that is *more flexible* (lower $\kappa$) takes on more of the avoidance burden. 
    $$W_i = \frac{\kappa_j}{\kappa_i + \kappa_j}, \quad W_j = \frac{\kappa_i}{\kappa_i + \kappa_j}$$
    * $M_i$ applies velocity change $\Delta \vec{v}_i = W_i \cdot \vec{u}$.
    * $M_j$ applies velocity change $\Delta \vec{v}_j = W_j \cdot (-\vec{u})$.

### Step 3.4: The "Morphological Warp" Fallback
If shifting velocity ($\Delta \vec{v}$) pushes either actuator out of its Traction Manifold $T_M$ (Step 2.2), Codex must trigger the **Shape-Change Fallback**.

* Instead of moving the spline, the actuator attempts to compress its cross-section $B_i(s; q_i)$ by altering its internal DOFs to shrink the lateral dimensions of $\Psi_i(t)$ until the $VO_{i|j}$ cone collapses.
* If both path-shifting and shape-changing fail, *then* the actuator defaults to temporal delay (braking).

### Step 3.5: Multi-Agent Resolution Loop (The "Ghost Loop")
Codex must write the resolution loop to process simultaneously. 

```python
def resolve_transfer_conflicts(active_actuators, global_sv_tree, params):
    # 1. Project intents
    for m in active_actuators:
        m.project_buffer_forward()
    
    # 2. Detect overlaps in 4D
    conflicts = detect_buffer_intersections(active_actuators, global_sv_tree)
    
    # 3. Negotiate
    for conflict in conflicts:
        m_i, m_j = conflict.agents
        
        # Calculate stiffness
        kappa_i = compute_stiffness(m_i)
        kappa_j = compute_stiffness(m_j)
        
        # Distribute burden
        w_i = kappa_j / (kappa_i + kappa_j)
        w_j = kappa_i / (kappa_i + kappa_j)
        
        # Apply reciprocal adjustments (Path shift -> Shape warp -> Brake)
        apply_kinodynamic_avoidance(m_i, w_i, conflict.vector)
        apply_kinodynamic_avoidance(m_j, w_j, -conflict.vector)
```

---

**Would you like the final segment of the Sprint Map, detailing Phase 4: Outer-Loop Architecture Genotype and the specific ablation/eval runner modifications needed to score these new architectures?**

Here is the final segment of the Sprint Map. Pass this directly to Codex to wire the physics and coordination layers into the actual evaluation engine.

---

## Phase 4: Outer-Loop Architecture Genotype & Evaluation
**Target Files:** `theta/benchmark/architecture_types.py` (new), `theta/evals/ablation_runner.py`, `theta/evals/benchmark_runner.py`, `theta/benchmark/task_model.yaml`

**Current State:** The benchmark runner compares hardcoded families (`cartesian`, `gantry`, `rod`) by toggling heuristic motion archetype strings (`direct_corridor` vs `arc_detour`).
**Required State:** A genotype-to-phenotype pipeline that instantiates arbitrary machine architectures from a dictionary, simulates them using the Kinodynamic Physics Engine (Phases 1-3), and scores them across a Pareto front.

### Step 4.1: Architecture Instantiation Factory
Codex must implement a factory pattern in `architecture_types.py` that parses the `MachineGenotype` defined in Phase 3 and builds the simulation objects.

1.  **Workspace Scaffold Builder:** Parses `"workspace": {"type": "linear_lane", ...}` to construct the rigid physical boundaries and obstacle meshes for the environment.
2.  **Anchor Manifold Instantiator:** Generates the allowable root-node constraints for each actuator (e.g., projecting a `linear_rail` into a 1D configurable variable $a_j(t) \in [0, L_{rail}]$).
3.  **Morphology Generator:** Maps the `"family"` string to the correct $Sweep$ geometry function (e.g., mapping `"spine_sweep"` to a curvature-controlled spline and dynamic rib generator).


### Step 4.2: Multi-Objective Pareto Scoring
Codex must update the objective aggregation. The benchmark can no longer output a single `fruit/s` winner. It must evaluate the core trade-off: **Routing Freedom vs. Mechanical Burden**.

Implement the outer-loop cost function $J_{arch}$:
$$J_{arch} = \alpha_1 J_{throughput} - \alpha_2 J_{collision\_risk} - \alpha_3 J_{complexity} - \alpha_4 J_{footprint} - \alpha_5 J_{robustness}$$

* **$J_{throughput}$:** Completed tasks per unit time (the legacy baseline).
* **$J_{collision\_risk}$:** The sum of all spatiotemporal buffer pressures integrated over time.
* **$J_{complexity}$:** Penalty for total DOFs, rail lengths, and dynamic actuator properties.
* **$J_{robustness}$:** The minimum distance maintained between any two buffers $\Psi_i$ and $\Psi_j$ across the simulation (the safety margin).



### Step 4.3: Refactoring the Runners (`ablation_runner.py` & `benchmark_runner.py`)
Codex must modify the runners to accept genotypes instead of archetype flags.

1.  **Config Overrides:** `task_model.yaml` must be updated to point to a directory of `.json` or `.yaml` genotype definitions rather than simple class names.
2.  **New Diagnostics to Expose:**
    * `architecture_complexity_score`
    * `architecture_footprint_m3`
    * `architecture_robustness_margin_min`
    * `motion_manifold_stiffness_mean`
    * `coordination_warp_events_count` (How many times actuators had to shrink ribs/shift paths vs. just braking).
3.  **Ablation Expansion:** Update `ablation_runner.py` to systematically sweep through the MVP design space. For example, comparing Genotype A (2 Rigid Arms on 1 Rail) vs Genotype B (3 Spine Arms on Fixed Anchors).

### Step 4.4: The MVP Search Space Bounds
Codex must restrict the initial implementation to the Minimum Viable Architecture (MVP) bounds to ensure test stability before opening the floodgates to exotic topologies.

Hardcode the following validation bounds in the genotype parser:
* **Workspace:** `linear_lane` only.
* **Actuator Count:** $1 \leq N \leq 3$.
* **Anchor Manifolds:** `fixed_point`, `linear_rail`.
* **Morphology Families:** `rigid_serial`, `telescoping`, `spine_sweep`.
* **Coordination Mode:** `independent`, `shared_zone` (no handover yet).

---

### Final Integration Checklist for Codex
1.  Verify Phase 1 Geometry ($Sweep$, Buffers $\Psi$) passes isolated unit tests.
2.  Verify Phase 2 Physics (Traction $T_M$, Kinematic Strain $w$) rejects illegal paths.
3.  Verify Phase 3 Coordination (Stiffness-Weighted RVO) correctly negotiates buffer intersections without freezing.
4.  Run Phase 4 Benchmark Runner using the legacy `rod`, `cartesian`, and `gantry` configs re-encoded as `MachineGenotypes`.
5.  Generate the first true Spatiotemporal Pareto Report.

***

You now have a complete, mathematically rigorous, phase-by-phase sprint map. It moves Theta out of heuristic proxies and into a true, hardware-accurate kinodynamic search engine. 

Would you like me to output the complete compiled markdown of all four phases into a single code block so you can easily copy and paste it into your prompt for Codex?

Here is the fully compiled, unsummarized Sprint Map. I have provided it in standard Markdown format (rather than a raw code block) so that all the formal mathematical structures render correctly for your review. You can highlight and copy this entire block directly into your prompt for Codex.

***

# THETA SPRINT MAP: Spatiotemporal Occupancy & Kinodynamic Coordination

**Target:** Agents responsible for `theta_core` (Inner Loop: Trajectory realism) and `coordination_sim` (Middle Loop: Coordination realism).
**Objective:** Deprecate proxy-geometry heuristics. Implement explicit swept-volume occupancy, dynamic buffers, traction-limited warping, and stiffness-weighted reciprocal coordination.

---

## Phase 1: Core State & Geometric Representation
**Target Files:** `theta/theta_core/motion_archetypes.py`, new file `theta/theta_core/geometry.py`

We are moving from scalar proxies to explicit, time-indexed functional geometry.

### 1.1 Actuator Morphology via Sweep Operator
Codex must implement a generic geometry generator for all actuator families. 
For actuator $j$, define the internal state $q_j(t) \in Q_j$ and anchor state $a_j(t) \in A_j$.

The volume is generated by sweeping a 2D boundary along a parameterised spine:
$$V_j(t) = \text{Sweep}(c_j(s; q_j), B_j(s; q_j), R_j(s; q_j), a_j(t))$$

* **$c_j(s; q_j)$**: Spine centerline curve parameterised by $s \in [0, 1]$.
* **$B_j(s; q_j)$**: Cross-sectional boundary (the "Rib").
* **$R_j(s; q_j)$**: Twist/orientation frame along the spine.



### 1.2 Spatiotemporal Buffers (The Braking Manifold)
Raw geometry is insufficient for high-speed simulation. Codex must implement a velocity-scaled buffer $\Psi_j(t)$ around $V_j(t)$.
$$\Psi_j(t) = V_j(t) \oplus \mathcal{E}(\vec{v}_j, \mathbf{a}_{max}) \oplus (\vec{v}_j \cdot \Delta \tau)$$

* **$\oplus$**: Minkowski sum.
* **$\mathcal{E}$**: Ellipsoid stretched along the velocity vector $\vec{v}_j$ based on max deceleration $\mathbf{a}_{max}$.
* **$\Delta \tau$**: Control loop latency (dead-reckoning volume).

---

## Phase 1.3: Verification & Unit Testing (Traction & Buffers)
**Target Files:** `theta/tests/test_geometry_buffers.py`, `theta/tests/test_traction_manifold.py`

Codex must implement the following rigorous unit tests to verify the foundational physics math before attempting to simulate any full machine architectures. 

### Test Suite 1: Spatiotemporal Buffer Expansion (`test_geometry_buffers.py`)
This test suite verifies that the Braking Manifold ($\Psi$) dynamically scales correctly based on instantaneous velocity, braking limits, and latency.

* **Test 1.1: Static vs. Dynamic Volume Base Case**
    * **Setup:** Initialize an actuator with a static spherical end-effector $V_j$ of radius $r = 0.1$ m. Set $\vec{v} = [0, 0, 0]$.
    * **Assertion:** $\Psi_j(t)$ volume must perfectly equal $V_j(t)$.
* **Test 1.2: 1D Deceleration Envelope (The Comet Tail)**
    * **Setup:** Set velocity $\vec{v} = [2.0, 0, 0]$ m/s, $\mathbf{a}_{max} = 4.0$ m/s$^2$, latency $\Delta \tau = 0.05$ s.
    * **Mathematical Expectation:** The stopping distance is $d = \frac{v^2}{2a} = \frac{4.0}{8.0} = 0.5$ m. The latency distance is $d_{lat} = 2.0 \cdot 0.05 = 0.1$ m.
    * **Assertion:** The bounding box of $\Psi_j(t)$ must extend exactly $0.7$ m in the $+\vec{x}$ direction from the center of mass, while remaining exactly $0.1$ m in the $-\vec{x}$ direction.
* **Test 1.3: Minkowski Sum Dimensionality**
    * **Setup:** Apply a velocity vector off-axis $\vec{v} = [1.0, 1.0, 0.0]$.
    * **Assertion:** Verify that the expansion $\oplus \mathcal{E}$ is an ellipsoid oriented along the velocity vector, not a uniform sphere inflation. The cross-section normal to $\vec{v}$ must not exceed the base radius $r$.

### Test Suite 2: Traction Manifold Enforcement (`test_traction_manifold.py`)
This suite guarantees that the simulation rejects paths that demand impossible physical grip from the anchor manifolds.

* **Test 2.1: Coulomb Friction Cone Limit (Static Grip)**
    * **Setup:** Define a linear rail anchor with normal clamping force $\vec{F}_{normal} = [0, 0, -100]$ N, and $\mu = 0.5$.
    * **Mathematical Expectation:** Maximum tangential force is $\|\vec{F}_{tangential}\| \leq 50$ N.
    * **Assertion:** If trajectory $\ddot{q}$ demands an acceleration of $60$ N at the anchor, the system must trigger a `DynamicallyInfeasible` exception.
* **Test 2.2: Centripetal Slip on Spline Curves**
    * **Setup:** Move actuator mass $m = 5.0$ kg along a spline with curvature $\kappa = 2.0$ m$^{-1}$ at a constant speed $v = 3.0$ m/s. 
    * **Mathematical Expectation:** The required centripetal force is $F_c = m v^2 \kappa = 5.0 \cdot 9.0 \cdot 2.0 = 90.0$ N.
    * **Assertion:** If $90.0 > \mu \|\vec{F}_{normal}\|$, the test must fail the path or trigger the "Increase Clamping Force" logic if available in the actuator's `dynamic_limits`.
* **Test 2.3: Rib-Warping Reaction Force**
    * **Setup:** Hold the anchor static, but command a rapid internal shape change (compressing the "rib" $B_j$ inward) resulting in an internal mass acceleration.
    * **Assertion:** The simulation must map the internal $\ddot{q}_j$ reaction forces to the anchor. If the internal tuck breaks the traction limit, it must be rejected.

### Test Suite 3: Kinematic Strain & Singularity Exposure
* **Test 3.1: Manipulability Index Threshold**
    * **Setup:** Extend a serial arm actuator to $99\%$ of its maximum reach.
    * **Mathematical Expectation:** The manipulability index $w = \sqrt{\det(J_B J_B^T)}$ approaches $0$.
    * **Assertion:** Verify that as $w \to 0$, the inverse strain penalty $\frac{1}{w}$ in the cost function $J$ approaches infinity, forcing the pathing solver to reject the state or classify it as critically stiff.



---

## Phase 2: Inner-Loop Motion Solver (Kinodynamic Warping)
**Target Files:** `theta/theta_core/trajectory_estimator.py`, `theta/theta_core/search.py`

Replace the current heuristic `admissible` flags with an optimization loop that minimizes a cost function $J$ over the configuration space, subject to strict physics limits.

### 2.1 The Optimization Objective
Codex must implement the following scalar field evaluation for a trajectory:
$$J = w_1 \int_{0}^{T} \|\dot{q}_j(t)\|^2 dt + w_2 \int_{0}^{T} \Phi(\Psi_j(t)) dt + w_3 \int_{0}^{T} \frac{1}{w(q_j)} dt$$

* **Term 1**: Control effort/smoothness.
* **Term 2**: Collision avoidance potential field ($\Phi$ spikes when $\Psi_j$ intersects obstacles or other buffers).
* **Term 3**: Kinematic strain penalty. $w(q_j)$ is the manipulability index penalizing trajectories near singularities.

### 2.2 Traction & Torque Limits
A trajectory is only feasible if the forces do not exceed the Traction Manifold $T_M$. Codex must evaluate at each time step $k$:
$$\|\vec{F}_{tangential}[k]\| \leq \mu \|\vec{F}_{normal}[k]\|$$
If the inertial forces from $\ddot{q}_j$ or spine curvature $\kappa$ cause $\vec{F}_{tangential}$ to exceed the Coulomb friction cone, the path is marked **Dynamically Infeasible**.

---

## Phase 3: Middle-Loop Coordination (Predictive Reciprocity)
**Target Files:** `theta/theta_core/coordination_sim.py`

Deprecate the greedy iterative delay-pushing. Implement explicit 4D spatiotemporal reservations and decentralized conflict resolution.

### 3.1 4D Occupancy Reservation Table
Instead of stringing tasks together by earliest finish, Codex must track the global union of all swept carried volumes:
$$SV^{carry}_{global} = \bigcup_{j=1}^{M} \{(x, t) \mid x \in V_j(t) \cup V^{obj}_{n}(t), t \in [0, T]\}$$
Assignments are now queries against $SV^{carry}_{global}$ for an open "tube" in space-time.

### 3.2 Stiffness-Weighted Reciprocal Velocity Obstacles (RVO)
When two buffers intersect ($\Psi_i \cap \Psi_j \neq \emptyset$), resolve conflicts asynchronously using the Velocity Obstacle $VO_{i|j}$:
$$VO_{i|j} = \{ \vec{v} \mid \exists t > 0, (\vec{x}_i + \vec{v}t) \in \Psi_j(t) \oplus -\Psi_i(t) \}$$



### 3.3 Calculate Stiffness & Avoidance Responsibility
Codex must weight the avoidance maneuver by **Manifold Stiffness ($\kappa$)**:
$$\kappa_i = \alpha \left( \frac{1}{w(q_i)} \right) + \beta \left( \frac{\|\vec{F}_{tangential}\|}{\mu\|\vec{F}_{normal}\|} \right)$$

The actuator that is *more flexible* (lower $\kappa$) takes on more of the avoidance burden:
$$W_i = \frac{\kappa_j}{\kappa_i + \kappa_j}, \quad W_j = \frac{\kappa_i}{\kappa_i + \kappa_j}$$

* $M_i$ applies velocity change $\Delta \vec{v}_i = W_i \cdot \vec{u}$.
* $M_j$ applies velocity change $\Delta \vec{v}_j = W_j \cdot (-\vec{u})$.

### 3.4 The Morphological Warp Fallback
If shifting velocity ($\Delta \vec{v}$) pushes either actuator out of its Traction Manifold $T_M$, Codex must trigger the **Shape-Change Fallback**. The actuator compresses its cross-section $B_i(s; q_i)$ to shrink the lateral dimensions of $\Psi_i(t)$.

### 3.5 Multi-Agent Resolution Loop

```python
def resolve_transfer_conflicts(active_actuators, global_sv_tree, params):
    # 1. Project intents
    for m in active_actuators:
        m.project_buffer_forward()
    
    # 2. Detect overlaps in 4D
    conflicts = detect_buffer_intersections(active_actuators, global_sv_tree)
    
    # 3. Negotiate
    for conflict in conflicts:
        m_i, m_j = conflict.agents
        
        # Calculate stiffness
        kappa_i = compute_stiffness(m_i)
        kappa_j = compute_stiffness(m_j)
        
        # Distribute burden
        w_i = kappa_j / (kappa_i + kappa_j)
        w_j = kappa_i / (kappa_i + kappa_j)
        
        # Apply reciprocal adjustments (Path shift -> Shape warp -> Brake)
        apply_kinodynamic_avoidance(m_i, w_i, conflict.vector)
        apply_kinodynamic_avoidance(m_j, w_j, -conflict.vector)
```

---

## Phase 4: Outer-Loop Architecture Genotype & Evaluation
**Target Files:** `theta/benchmark/architecture_types.py` (new), `theta/evals/ablation_runner.py`, `theta/evals/benchmark_runner.py`, `theta/benchmark/task_model.yaml`

### 4.1 Architecture Instantiation Factory
Codex must implement a factory pattern in `architecture_types.py` that parses the `MachineGenotype` and builds the simulation objects (Workspace Scaffold Builder, Anchor Manifold Instantiator, Morphology Generator).

### 4.2 Multi-Objective Pareto Scoring
Codex must evaluate the trade-off of Routing Freedom vs. Mechanical Burden. Implement the outer-loop cost function $J_{arch}$:
$$J_{arch} = \alpha_1 J_{throughput} - \alpha_2 J_{collision\_risk} - \alpha_3 J_{complexity} - \alpha_4 J_{footprint} - \alpha_5 J_{robustness}$$



### 4.3 Refactoring the Runners
Codex must modify the runners to accept genotypes instead of archetype flags. Update `task_model.yaml` to point to a directory of genotype definitions. 
Expose new diagnostics:
* `architecture_complexity_score`
* `architecture_footprint_m3`
* `architecture_robustness_margin_min`
* `motion_manifold_stiffness_mean`
* `coordination_warp_events_count`

### 4.4 The MVP Search Space Bounds (Machine Genotype Schema)
Restrict the initial implementation to the following schema bounds to ensure test stability.

```python
MachineGenotype = {
    "workspace": {
        "type": str, # "linear_lane" only for MVP
        "dims": dict,
        "sources": list,
        "destinations": list,
        "obstacles": list
    },
    "actuators": [ # Limit to 1-3 actuators for MVP
        {
            "anchor": {
                "type": str, # "fixed_point", "linear_rail"
                "params": dict,
                "traction_mu": float
            },
            "morphology": {
                "family": str, # "rigid_serial", "spine_sweep", "telescoping"
                "params": dict, 
                "dynamic_limits": dict
            },
            "end_effector": {
                "type": str,
                "pickup_envelope": dict,
                "payload_max": float
            }
        }
    ],
    "coordination": {
        "mode": str, # "independent", "shared_zone" (no handover yet)
        "overlap_graph": list
    }
}
```

***

Let me know once Codex has parsed this Sprint Map. Would you like me to draft the first configuration file (`linear_lane_baseline.json`) using the new `MachineGenotype` schema so you have a working test asset ready to go?

Here are the two contrasting baseline configurations. By running `baseline_linear_dual_spine` (from earlier), `baseline_gantry_multi_head`, and `baseline_rod_link_array` through the `ablation_runner.py`, Codex will immediately expose the performance deltas of the three distinct topology families under the new physics engine.

### 1. The Gantry Baseline (`gantry_multi_head_baseline.json`)

This configuration tests the **Telescoping Morphology**. It forces Codex to evaluate dynamic mass distribution as the actuators extend downward (altering their center of mass and moment of inertia) while moving along a shared high-speed linear rail.



```json
{
  "machine_id": "baseline_gantry_multi_head",
  "workspace": {
    "type": "linear_lane",
    "dims": {
      "x_min": 0.0, "x_max": 10.0, 
      "y_min": -1.0, "y_max": 1.0, 
      "z_min": 0.0, "z_max": 2.0
    },
    "sources": [{"id": "src_1", "bounds": {"x_center": 1.0, "y_center": 0.5, "z_center": 0.5, "radius": 0.3}}],
    "destinations": [{"id": "dst_1", "bounds": {"x_center": 9.0, "y_center": -0.5, "z_center": 0.5, "radius": 0.3}}],
    "obstacles": []
  },
  "actuators": [
    {
      "id": "gantry_head_1",
      "anchor": {
        "type": "linear_rail",
        "params": {
          "start_pt": [0.0, 0.0, 2.0], 
          "end_pt": [10.0, 0.0, 2.0]
        },
        "traction_mu": 0.9
      },
      "morphology": {
        "family": "telescoping",
        "params": {
          "stages": 3,
          "retracted_length": 0.4,
          "extended_length": 1.5,
          "base_radius": 0.2
        },
        "dynamic_limits": {
          "max_velocity": 5.0, 
          "max_acceleration": 10.0, 
          "max_jerk": 20.0
        }
      },
      "end_effector": {
        "type": "suction_proxy",
        "pickup_envelope": {"radius": 0.05, "z_depth": 0.02},
        "payload_max": 2.0
      }
    },
    {
      "id": "gantry_head_2",
      "anchor": {
        "type": "linear_rail",
        "params": {
          "start_pt": [0.0, 0.0, 2.0], 
          "end_pt": [10.0, 0.0, 2.0]
        },
        "traction_mu": 0.9
      },
      "morphology": {
        "family": "telescoping",
        "params": {
          "stages": 3,
          "retracted_length": 0.4,
          "extended_length": 1.5,
          "base_radius": 0.2
        },
        "dynamic_limits": {
          "max_velocity": 5.0, 
          "max_acceleration": 10.0, 
          "max_jerk": 20.0
        }
      }
    }
  ],
  "coordination": {
    "mode": "shared_zone",
    "overlap_graph": [["gantry_head_1", "gantry_head_2"]]
  }
}
```

---

### 2. The Rod Array Baseline (`rod_link_array_baseline.json`)

This configuration uses **Fixed Point Anchors** and **Rigid Serial Morphologies**. Because the anchors cannot move, these actuators must span large volumes of space to reach the sources and destinations. This tests Codex's ability to handle high-kinematic-strain situations ($w \to 0$) and heavily intersecting swept volumes ($SV^{carry}$) without the ability to use the "Morphological Warp" (rib-tucking) fallback.



```json
{
  "machine_id": "baseline_rod_link_array",
  "workspace": {
    "type": "linear_lane",
    "dims": {
      "x_min": 0.0, "x_max": 10.0, 
      "y_min": -1.0, "y_max": 1.0, 
      "z_min": 0.0, "z_max": 2.0
    },
    "sources": [{"id": "src_1", "bounds": {"x_center": 1.0, "y_center": 0.5, "z_center": 0.5, "radius": 0.3}}],
    "destinations": [{"id": "dst_1", "bounds": {"x_center": 9.0, "y_center": -0.5, "z_center": 0.5, "radius": 0.3}}],
    "obstacles": []
  },
  "actuators": [
    {
      "id": "rod_1",
      "anchor": {
        "type": "fixed_point",
        "params": {
          "mount_pt": [2.5, 0.0, 0.5]
        },
        "traction_mu": 1.0
      },
      "morphology": {
        "family": "rigid_serial",
        "params": {
          "links": 2,
          "link_lengths": [2.0, 2.0],
          "joint_types": ["revolute", "revolute"],
          "base_radius": 0.1
        },
        "dynamic_limits": {
          "max_velocity": 3.0, 
          "max_acceleration": 6.0, 
          "max_jerk": 10.0
        }
      },
      "end_effector": {
        "type": "suction_proxy",
        "pickup_envelope": {"radius": 0.05, "z_depth": 0.02},
        "payload_max": 2.0
      }
    },
    {
      "id": "rod_2",
      "anchor": {
        "type": "fixed_point",
        "params": {
          "mount_pt": [7.5, 0.0, 0.5]
        },
        "traction_mu": 1.0
      },
      "morphology": {
        "family": "rigid_serial",
        "params": {
          "links": 2,
          "link_lengths": [2.0, 2.0],
          "joint_types": ["revolute", "revolute"],
          "base_radius": 0.1
        },
        "dynamic_limits": {
          "max_velocity": 3.0, 
          "max_acceleration": 6.0, 
          "max_jerk": 10.0
        }
      }
    }
  ],
  "coordination": {
    "mode": "shared_zone",
    "overlap_graph": [["rod_1", "rod_2"]]
  }
}
```

With these three JSONs and the Sprint Map, Codex has the exact requirements, mathematical formulas, and concrete data structures to execute the overhaul. 

Would you like to draft a set of expected outputs or metrics for the `ablation_runner.py` so we can benchmark Codex's implementation once it's complete?

