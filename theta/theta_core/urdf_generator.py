import tempfile
import os
from typing import Any, Dict
import urdfpy

def build_urdf_for_candidate(family: str, params: Dict[str, Any], mover_count: int, output_path: str | None = None) -> str:
    """
    Programmatically builds a URDF file based on the theta candidate architecture parameters.
    Returns the file path to the generated URDF.
    """
    # Create an empty URDF to build upon
    robot = urdfpy.URDF(name=f"{family}_candidate")
    
    # Simple base link
    base_link = urdfpy.Link(name="base_link")
    robot.links = [base_link]
    
    if family == "cartesian_multi_arm":
        travel_x = float(params.get("travel_x_m", 1.0))
        travel_y = float(params.get("travel_y_m", 0.6))
        travel_z = float(params.get("travel_z_m", 0.3))
        
        # Link X
        x_link = urdfpy.Link(name="link_x")
        robot.links.append(x_link)
        x_joint = urdfpy.Joint(
            name="joint_x",
            parent="base_link",
            child="link_x",
            joint_type="prismatic",
            limit=urdfpy.JointLimit(effort=1000, velocity=2, lower=0, upper=travel_x)
        )
        robot.joints = [x_joint]
        
        # We can expand this with more detailed joints per parameters as needed
        # (travel_y, travel_z, multiple grippers based on mover_count etc.)
        
    elif family == "rod_link_grabber_array":
        rod_length = float(params.get("rod_length_m", 0.5))
        # Add joints and links specific to rod_link
        
    elif family == "gantry_multi_head":
        span_x = float(params.get("gantry_span_x_m", 1.0))
        span_y = float(params.get("gantry_span_y_m", 0.8))
        # Add joints and links specific to gantry
        
    elif family == "delta_parallel":
        # Delta robots use parallel revolute structures
        base_radius = float(params.get("base_radius_m", 0.3))
        upper_arm_length = float(params.get("upper_arm_m", 0.4))
        forearm_length = float(params.get("forearm_m", 0.6))
        
        for i in range(3):
            # Hip link
            hip = urdfpy.Link(name=f"hip_link_{i}")
            robot.links.append(hip)
            hip_joint = urdfpy.Joint(
                name=f"hip_joint_{i}",
                parent="base_link",
                child=f"hip_link_{i}",
                joint_type="revolute",
                limit=urdfpy.JointLimit(effort=1000, velocity=2, lower=-1.5, upper=1.5)
            )
            robot.joints.append(hip_joint)
            
            # Forearm link
            forearm = urdfpy.Link(name=f"forearm_link_{i}")
            robot.links.append(forearm)
            knee_joint = urdfpy.Joint(
                name=f"knee_joint_{i}",
                parent=f"hip_link_{i}",
                child=f"forearm_link_{i}",
                joint_type="revolute",
                limit=urdfpy.JointLimit(effort=1000, velocity=2, lower=-1.5, upper=1.5)
            )
            robot.joints.append(knee_joint)
            
        print("Delta geometry structured.")

    else:
        # Generic fallback or customizable via other params
        pass

    if output_path is None:
        fd, output_path = tempfile.mkstemp(suffix=".urdf", text=True)
        os.close(fd)
        
    robot.save(output_path)
    return output_path
