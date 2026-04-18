from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional, Literal

class Metadata(BaseModel):
    name: str
    created_at: str
    description: str = ""
    created_by: str = ""
    organization: str = ""

class EstimateClass(BaseModel):
    framework: str
    class_: int = Field(alias="class", ge=1, le=5)

class DecisionContext(BaseModel):
    phase: Literal["feasibility", "concept", "detailed_scope"]
    decision_type: str
    gate: str = ""
    estimate_class: Optional[EstimateClass] = None

class SystemBoundary(BaseModel):
    in_scope: List[str]
    out_of_scope: List[str]

class Unit(BaseModel):
    system: Literal["ucum", "currency", "dimensionless", "custom"]
    code: str

class Metric(BaseModel):
    title: str
    unit: Unit
    direction: Literal["min", "max"]
    aggregation: Literal["p50", "p90", "expected_value", "max", "min"] = "expected_value"
    description: str = ""

class VariableDomain(BaseModel):
    # Depending on type, could have values list, min/max, etc.
    values: Optional[List[Any]] = None
    min: Optional[float] = None
    max: Optional[float] = None

class Variable(BaseModel):
    id: str
    type: Literal["categorical", "integer", "real", "boolean", "set"]
    description: str
    domain: VariableDomain
    default: Optional[Any] = None
    tags: List[str] = []

class Constraint(BaseModel):
    kind: Literal["var_bound", "metric_bound", "compatibility", "implication", "all_of", "any_of", "not"]
    # Extensible fields
    metric: Optional[str] = None
    op: Optional[Literal["<", "<=", "==", ">=", ">"]] = None
    value: Optional[Any] = None

class Objective(BaseModel):
    metric: str
    priority: Literal["primary", "secondary"] = "primary"

class Scenario(BaseModel):
    id: str
    title: str
    probability: float = 0.0
    inputs: Dict[str, Any]

class ThetaProblemDefinition(BaseModel):
    """
    Root model for the Theta Architecture Problem Definition
    """
    kind: Literal["theta.arch_problem"]
    spec_version: str
    id: str
    metadata: Metadata
    decision_context: DecisionContext
    system_boundary: SystemBoundary
    metrics: Dict[str, Metric]
    variables: List[Variable]
    constraints: List[Constraint]
    objectives: List[Objective]
    scenarios: List[Scenario]
    
    # Optional fields (could be extended)
    uncertainty: Optional[Dict[str, Any]] = None
    assumptions: Optional[List[Dict[str, Any]]] = None
    provenance: Optional[Dict[str, Any]] = None
