_is_initialized = False

def _get_gs():
    try:
        import genesis as gs
        return gs
    except ImportError as e:
        raise RuntimeError(
            "Genesis simulation support is not installed. "
            "Install with: python -m pip install -e .[sim]"
        ) from e


def init_genesis():
    global _is_initialized
    if not _is_initialized:
        gs = _get_gs()
        # Initialize Genesis with PyTorch GPU backend for batched environments
        gs.init(backend=gs.gpu, precision="32")
        _is_initialized = True

def _build_batched_scene(urdf_path: str, batch_size: int):
    gs = _get_gs()
    # Initialize the base scene
    scene = gs.Scene(
        show_viewer=False,
        rigid_options=gs.options.RigidOptions(),
        sim_options=gs.options.SimOptions()
    )

    # Load the procedurally generated URDF into the scene
    robot_asset = scene.add_entity(
        gs.morphs.URDF(
            file=urdf_path,
            pos=(0.0, 0.0, 0.0)
        ),
    )

    # Note: For thousands of candidates, instead of making a scene per robot,
    # we would build the scene and clone the environments horizontally
    scene.build(n_envs=batch_size)
    return scene, robot_asset

def calculate_swept_scene_collision(urdf_path: str, trajectory_waypoints: list[tuple[float, float, float]]) -> bool:
    """
    Given a URDF representation of a robot and an array of waypoints,
    run the Genesis IK/FK solvers across the trajectory array to determine if
    the robot collides with itself or the environment bounds.
    """
    # Currently a skeletal mock: This replaces `generate_swept_volume` heuristics
    scene, robot = _build_batched_scene(urdf_path, batch_size=1)

    # Vectorized check_collision logic using gs.scene logic per timestep
    # would go here. For now, it returns a generic pass flag.
    # We will refine this along with trajectory_solver.py
    return False

def pull_dynamic_limits_from_urdf(urdf_path: str) -> dict[str, float]:
    """
    Returns generic dynamic physics properties determined directly
    by Genesis loading the URDF parameters.
    """
    scene, robot = _build_batched_scene(urdf_path, batch_size=1)

    # For now, proxy defaults matching Cartesian dynamics.
    # Production will read robot.get_dofs_velocity_limit() etc.
    return {
        "mass_kg": 15.0, # Replace with actual URDF sum
        "max_deceleration_m_per_s2": 6.5,
        "control_latency_s": 0.02,
        "rib_scale": 1.0,
    }
