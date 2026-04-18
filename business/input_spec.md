# JSON File Specification for Defining Architecture Problems in Theta

## Economic rationale behind a front-end architecture definition file

Theta’s stated value proposition—helping teams choose a machine/system architecture *before* committing capital to detailed engineering, procurement, and build—fits squarely into what capital-project disciplines call the front-end: the period where scope, constraints, and trade-offs are specified tightly enough to make a defensible go/kill decision. That front-end is commonly described using terms like front-end planning (FEP), front-end loading (FEL), and the engineering-heavy component often called front-end engineering design (FEED). citeturn3view2turn2view3

From the perspective of established capital-project research and governance bodies, the front-end is explicitly about producing *sufficient strategic information* so owners can address risk and decide whether to commit resources—the same economic “bucket” Theta is targeting. citeturn2view3

Two findings from the literature are directly relevant to why a *structured, machine-validated “architecture problem definition” file* is not just nice-to-have, but economically material:

- **Front-end planning quality correlates with downstream performance.** A entity["organization","National Research Council","us science advisory body"] report (published by entity["organization","National Academies Press","Washington, DC, US"]) cites benchmarking data from entity["organization","Construction Industry Institute","Austin, TX, US"] showing a *positive correlation* between front-end planning and project performance (cost, schedule, change orders, and operational performance), and reports mean front-end planning spend of **4.3%** of total cost for industrial projects (and **2.4%** for building projects) in the cited database. citeturn3view0  
- **FEED accuracy is associated with cost-growth outcomes in large industrial projects.** A study by entity["people","Mounir El Asmar","construction engineering researcher"] and entity["people","G. Edward Gibson Jr.","construction engineering researcher"] analyzes **33** completed large industrial projects totaling **~$8.83B** installed cost and reports that higher FEED “accuracy scores” are associated with smaller cost change, including cases of negative cost growth, with a statistically significant relationship reported for their linear regression. citeturn2view0turn2view1

In parallel, CII’s own materials emphasize that effective front-end planning “sets the stage” for better cost performance, fewer changes, and reduced schedule, and it characterizes the process as spanning feasibility, concept, and detailed scope phases. citeturn3view1turn2view4

**Implication for Theta:** if Theta is a “front-end decision system,” then the system’s core input artifact must behave like a *repeatable, auditable scope/decision definition package*—but expressed in a way that software and LLM agents can parse, validate, and reason over. A JSON-based file specification is a pragmatic way to turn “front-end thinking” into a deterministic interface.

image_group{"layout":"carousel","aspect_ratio":"16:9","query":["front end planning gated process feasibility concept detailed scope diagram","Pareto front multi objective optimization tradeoff curve diagram"],"num_per_query":1}

## Design requirements derived from FEED/FEL practice and decision-science needs

A useful specification must match the reality of front-end work: incomplete information, heavy uncertainty, and the need to make defensible, gated decisions rather than “perfect designs.” Three research-backed requirements follow.

First, the file must **encode maturity explicitly**, not just values. Estimating and funding frameworks emphasize that estimate class and expected accuracy depend primarily on the *maturity of project definition deliverables*, and that estimate classification is intended to align estimating with stage-gate scope development and decision-making. citeturn1view1turn2view2  
This points to a structural requirement: the spec must include a “maturity model” section (phase, estimate class, definition confidence) so Theta can (a) adjust uncertainty ranges and (b) prevent false precision.

Second, the file must represent **trade-offs as first-class**, not as ad-hoc notes. Multi-objective engineering problems commonly involve competing criteria with no single “best” solution; instead, teams explore trade-offs (e.g., Pareto-efficient solutions) and then apply preferences or stakeholder weighting to select among them. citeturn5search10turn5search15turn5search23  
Therefore, the spec must represent objectives, constraints, and preference models in a structured way that supports both Pareto exploration and MCDA-style selection.

Third, the file must support **auditable provenance** because front-end decisions are justification-heavy (why this architecture, under what assumptions). Provenance standards exist specifically to capture the entities, activities, and agents involved in producing a data artifact so its reliability and trustworthiness can be assessed. citeturn5search1turn5search5  
Therefore, the spec should incorporate a lightweight provenance block (sources, assumptions, versions, authorship) consistent with those concepts.

Implementation-level requirements follow from the choice of JSON.

- JSON should follow the interoperability guidance of the IETF JSON standard (shape, types, portability expectations). citeturn4view3
- The spec should ship with a validation schema using JSON Schema, which is explicitly intended to define the structure of JSON data and enable validation/documentation. citeturn4view1turn4view2
- Quantities should use an unambiguous, machine-oriented unit coding system; UCUM is expressly designed to enable unambiguous electronic communication of quantities with units. citeturn5search0turn5search16

## Proposed file format: Theta Architecture Problem Definition

This section defines a candidate specification you can implement as a contract between (a) humans, (b) LLM agents, and (c) Theta’s evaluation/optimization engine.

### Scope and non-goals

**Scope:** represent an *architecture decision problem* for an automated physical system, including requirements, decision variables, constraints, scenarios, objectives, evaluation model hooks, and provenance—at front-end maturity.

**Non-goals:** replace CAD, SysML, or detailed FEED deliverables. Instead, the file should be a front-end “decision basis” artifact, analogous to the structured definition emphasis seen in front-end planning research and tools (e.g., checklist/scoring approaches that reflect definition completeness). citeturn3view2turn3view0

### File identity and naming

A single JSON document:

- Suggested extensions: `.theta.problem.json` or `.taps.json` (Theta Architecture Problem Spec).
- Top-level identity fields:
  - `kind`: constant string to prevent misrouting (e.g., `"theta.arch_problem"`).
  - `spec_version`: semantic version string for migration handling.
  - `id`: stable identifier (UUID or slug).
  - `metadata`: human-facing name/description and governance fields.

### High-level structure

At the top level, the document is conceptually split into:

- **Decision context:** what decision is being made, at what gate, with what stakeholders and constraints originating from “outside the machine.”
- **Problem definition:** requirements, metrics, variables, constraints, scenarios.
- **Evaluation contract:** pointers to models and how to map data into them (cost models, performance models, reliability models).
- **Assumptions and provenance:** what was assumed, where inputs came from, and what confidence is attached.

This mirrors the front-end emphasis on linking business need → scope/cost/schedule and maintaining that linkage across the lifecycle. citeturn3view2turn3view1

## Core data model and semantics

### Decision context block

The decision context encodes “why we’re here” and the maturity level, which is fundamental to how much uncertainty and how much fidelity Theta should apply. This aligns with the stage-gate alignment emphasized in cost-estimate classification guidance. citeturn2view2turn1view1

Recommended fields:

- `decision_context.phase`  
  Example values: `feasibility`, `concept`, `detailed_scope` (consistent with front-end gated views commonly used in front-end planning descriptions). citeturn2view4turn3view1
- `decision_context.gate`  
  A string identifier meaningful to the organization (e.g., `"PG3"`, `"CD-2"`, `"FEL2"`).
- `decision_context.estimate_class`  
  An object like `{ "framework": "AACE_18R-97_process", "class": 4 }` to align expectations with estimate maturity and typical accuracy ranges, which AACE provides as part of its matrix. citeturn2view2
- `decision_context.decision_type`  
  Example: `select_architecture`, `shortlist_vendors`, `decide_to_proceed`.

### System boundary and environment

Front-end decisions fail when “the system” is underspecified—what’s inside the architecture decision and what’s exogenous. The file should define:

- `system_boundary.in_scope` (what Theta is allowed to vary)
- `system_boundary.out_of_scope` (fixed plant infrastructure, upstream feed specs, site utilities, etc.)
- `operating_environment` (site conditions, regulatory/safety context, operator skill assumptions)

This is consistent with front-end planning’s focus on defining existing conditions thoroughly and identifying risks of new technologies/locations early. citeturn3view2

### Requirements and metrics

To keep the format executable, requirements should not just be prose; they should bind to **metrics** that can be evaluated (via models or calculations).

A practical split:

- `requirements[]`: human-meaningful statements with IDs and rationales.
- `metrics{}`: machine-meaningful, unambiguous definitions.

Recommended requirement fields:

- `id`, `title`, `statement`
- `type`: `functional` | `performance` | `safety` | `regulatory` | `operational` | `interface`
- `priority`: `must` | `should` | `could`
- `verification`: at minimum, “how we will tell” (metric + acceptance criteria)

For metrics:

- `metrics[metric_id].unit`: UCUM code (or a declared alternative for currency) to support unambiguous computation. citeturn5search0turn5search16
- `metrics[metric_id].aggregation`: how to combine scenario results (e.g., `p50`, `p90`, `max`, `expected_value`)
- `metrics[metric_id].direction`: `min` or `max`

### Decision variables and architecture space

Architecture problems need a formal decision space. The spec should support at least these variable types:

- `categorical` (choose one among enumerated options)
- `integer`
- `real`
- `boolean`
- `set` (choose k items)

Each variable should have:

- `id`, `description`
- `type`
- `domain` (allowed values or bounds)
- `default` (optional)
- `tags` for grouping (e.g., `powertrain`, `sensing`, `material_handling`)
- `links` to architecture constructs (optional mapping from variable choices to components/interfaces)

This supports both:
1) human-defined candidate architectures, and  
2) LLM/agent generation of candidate architectures under constraints.

### Constraints, objectives, and preference model

Constraints should be expressed in a way that is:

- **declarative** (not arbitrary code),
- **composable** (AND/OR),
- **referentially transparent** (depends on variables/metrics only).

A minimal-but-powerful pattern is:

- atomic constraint types: `var_bound`, `metric_bound`, `compatibility`, `implication`
- composition: `all_of`, `any_of`, `not`

Objectives should refer to metrics and define whether the aim is to minimize or maximize (multi-objective by default).

Because front-end decisions are trade-off decisions, the file should explicitly encode the selection approach:

- `preference_model.mode`: `pareto` | `weighted_sum` | `lexicographic` | `goal_programming`
- Optional `weights` or `targets` when using MCDA/goal-oriented selection.

This aligns with standard descriptions of multi-criteria decision analysis as a way to support rational choice among options with conflicting objectives, and with the common engineering practice of exploring Pareto trade-offs before selecting a preferred solution. citeturn5search15turn5search10turn5search23

### Scenarios and uncertainty

The front-end phase is uncertainty-heavy; the file must treat uncertainty as data, not as a footnote.

Recommended approach:

- `scenarios[]`: named operating cases (nominal, peak, degraded, maintenance mode, etc.)
- `uncertainty.parameters[]`: distributions or ranges tied to variables/inputs (e.g., demand, feed variability, yield, downtime drivers)
- `confidence` fields: per-parameter and per-source

This is consistent with the broader idea that early estimates have wide accuracy ranges and tighten as maturity increases. citeturn2view2

### Provenance and traceability

Front-end artifacts become decision records. Provenance blocks should capture:

- sources (documents, interviews, measurements)
- transformations (what was estimated, normalized, or inferred)
- agents (human or software/LLM) who produced edits
- timestamps and version lineage

This is directly aligned with the purpose of provenance standards: assessing quality/reliability/trustworthiness by recording entities, activities, and people/agents involved. citeturn5search1turn5search5

## JSON Schema and example files

### JSON Schema skeleton

Below is a **starter** JSON Schema (Draft 2020-12) skeleton for validation. It is intentionally incomplete (you will likely extend it), but it shows the key strategy: strict top-level shape, typed blocks, and `$defs` for reuse. JSON Schema is designed for validation and documentation of JSON instance structure. citeturn4view1turn4view2

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://theta.example/specs/arch-problem/1.0.0/schema.json",
  "title": "Theta Architecture Problem Definition",
  "type": "object",
  "additionalProperties": false,
  "required": ["kind", "spec_version", "id", "metadata", "decision_context", "system_boundary", "metrics", "variables", "constraints", "objectives", "scenarios"],
  "properties": {
    "kind": { "const": "theta.arch_problem" },
    "spec_version": { "type": "string", "pattern": "^[0-9]+\\.[0-9]+\\.[0-9]+$" },
    "id": { "type": "string", "minLength": 1 },
    "metadata": { "$ref": "#/$defs/metadata" },

    "decision_context": { "$ref": "#/$defs/decision_context" },
    "system_boundary": { "$ref": "#/$defs/system_boundary" },

    "requirements": {
      "type": "array",
      "items": { "$ref": "#/$defs/requirement" },
      "default": []
    },

    "metrics": {
      "type": "object",
      "additionalProperties": { "$ref": "#/$defs/metric" }
    },

    "variables": {
      "type": "array",
      "items": { "$ref": "#/$defs/variable" },
      "minItems": 1
    },

    "constraints": {
      "type": "array",
      "items": { "$ref": "#/$defs/constraint" },
      "minItems": 1
    },

    "objectives": {
      "type": "array",
      "items": { "$ref": "#/$defs/objective" },
      "minItems": 1
    },

    "preference_model": { "$ref": "#/$defs/preference_model" },

    "scenarios": {
      "type": "array",
      "items": { "$ref": "#/$defs/scenario" },
      "minItems": 1
    },

    "uncertainty": { "$ref": "#/$defs/uncertainty" },

    "models": {
      "type": "array",
      "items": { "$ref": "#/$defs/model_binding" },
      "default": []
    },

    "assumptions": {
      "type": "array",
      "items": { "$ref": "#/$defs/assumption" },
      "default": []
    },

    "provenance": { "$ref": "#/$defs/provenance" }
  },

  "$defs": {
    "metadata": {
      "type": "object",
      "additionalProperties": false,
      "required": ["name", "created_at"],
      "properties": {
        "name": { "type": "string" },
        "description": { "type": "string", "default": "" },
        "created_at": { "type": "string" },
        "created_by": { "type": "string", "default": "" },
        "organization": { "type": "string", "default": "" }
      }
    },

    "decision_context": {
      "type": "object",
      "additionalProperties": false,
      "required": ["phase", "decision_type"],
      "properties": {
        "phase": { "enum": ["feasibility", "concept", "detailed_scope"] },
        "gate": { "type": "string", "default": "" },
        "decision_type": { "type": "string" },
        "estimate_class": {
          "type": "object",
          "additionalProperties": false,
          "required": ["framework", "class"],
          "properties": {
            "framework": { "type": "string" },
            "class": { "type": "integer", "minimum": 1, "maximum": 5 }
          }
        }
      }
    },

    "system_boundary": {
      "type": "object",
      "additionalProperties": false,
      "required": ["in_scope", "out_of_scope"],
      "properties": {
        "in_scope": { "type": "array", "items": { "type": "string" } },
        "out_of_scope": { "type": "array", "items": { "type": "string" } }
      }
    },

    "unit": {
      "type": "object",
      "additionalProperties": false,
      "required": ["system", "code"],
      "properties": {
        "system": { "enum": ["ucum", "currency", "dimensionless", "custom"] },
        "code": { "type": "string" }
      }
    },

    "quantity": {
      "type": "object",
      "additionalProperties": false,
      "required": ["value", "unit"],
      "properties": {
        "value": { "type": "number" },
        "unit": { "$ref": "#/$defs/unit" }
      }
    },

    "metric": {
      "type": "object",
      "additionalProperties": false,
      "required": ["title", "unit", "direction"],
      "properties": {
        "title": { "type": "string" },
        "unit": { "$ref": "#/$defs/unit" },
        "direction": { "enum": ["min", "max"] },
        "aggregation": { "enum": ["p50", "p90", "expected_value", "max", "min"], "default": "expected_value" },
        "description": { "type": "string", "default": "" }
      }
    },

    "variable": {
      "type": "object",
      "additionalProperties": false,
      "required": ["id", "type", "description", "domain"],
      "properties": {
        "id": { "type": "string", "pattern": "^[a-zA-Z][a-zA-Z0-9_]*$" },
        "type": { "enum": ["categorical", "integer", "real", "boolean", "set"] },
        "description": { "type": "string" },
        "domain": { "type": "object" },
        "default": {},
        "tags": { "type": "array", "items": { "type": "string" }, "default": [] }
      }
    },

    "constraint": {
      "type": "object",
      "additionalProperties": false,
      "required": ["kind"],
      "properties": {
        "kind": { "enum": ["var_bound", "metric_bound", "compatibility", "implication", "all_of", "any_of", "not"] },
        "var": { "type": "string" },
        "metric": { "type": "string" },
        "op": { "enum": ["<", "<=", "==", ">=", ">"] },
        "value": {},
        "constraints": { "type": "array", "items": { "$ref": "#/$defs/constraint" } },
        "if": { "$ref": "#/$defs/constraint" },
        "then": { "$ref": "#/$defs/constraint" }
      }
    },

    "objective": {
      "type": "object",
      "additionalProperties": false,
      "required": ["metric"],
      "properties": {
        "metric": { "type": "string" },
        "priority": { "enum": ["primary", "secondary"], "default": "primary" }
      }
    },

    "preference_model": {
      "type": "object",
      "additionalProperties": false,
      "properties": {
        "mode": { "enum": ["pareto", "weighted_sum", "lexicographic", "goal_programming"], "default": "pareto" },
        "weights": {
          "type": "object",
          "additionalProperties": { "type": "number", "minimum": 0 }
        }
      },
      "default": {}
    },

    "scenario": {
      "type": "object",
      "additionalProperties": false,
      "required": ["id", "title", "inputs"],
      "properties": {
        "id": { "type": "string" },
        "title": { "type": "string" },
        "probability": { "type": "number", "minimum": 0, "maximum": 1, "default": 0 },
        "inputs": { "type": "object" }
      }
    },

    "uncertainty": {
      "type": "object",
      "additionalProperties": false,
      "properties": {
        "parameters": {
          "type": "array",
          "items": { "$ref": "#/$defs/uncertain_parameter" },
          "default": []
        }
      },
      "default": {}
    },

    "uncertain_parameter": {
      "type": "object",
      "additionalProperties": false,
      "required": ["name", "target", "distribution"],
      "properties": {
        "name": { "type": "string" },
        "target": { "type": "string" },
        "distribution": {
          "type": "object",
          "additionalProperties": false,
          "required": ["type"],
          "properties": {
            "type": { "enum": ["fixed", "uniform", "triangular", "normal", "lognormal"] },
            "params": { "type": "object", "default": {} }
          }
        },
        "confidence": { "type": "number", "minimum": 0, "maximum": 1, "default": 0.5 },
        "source_ref": { "type": "string", "default": "" }
      }
    },

    "model_binding": {
      "type": "object",
      "additionalProperties": false,
      "required": ["id", "type"],
      "properties": {
        "id": { "type": "string" },
        "type": { "enum": ["cost_model", "performance_model", "reliability_model", "schedule_model"] },
        "uri": { "type": "string", "default": "" },
        "input_mapping": { "type": "object", "default": {} }
      }
    },

    "requirement": {
      "type": "object",
      "additionalProperties": false,
      "required": ["id", "statement", "type", "priority"],
      "properties": {
        "id": { "type": "string" },
        "title": { "type": "string", "default": "" },
        "statement": { "type": "string" },
        "type": { "type": "string" },
        "priority": { "enum": ["must", "should", "could"] },
        "rationale": { "type": "string", "default": "" },
        "verification": { "type": "object", "default": {} }
      }
    },

    "assumption": {
      "type": "object",
      "additionalProperties": false,
      "required": ["id", "statement"],
      "properties": {
        "id": { "type": "string" },
        "statement": { "type": "string" },
        "impact": { "type": "string", "default": "" },
        "confidence": { "type": "number", "minimum": 0, "maximum": 1, "default": 0.5 },
        "source_ref": { "type": "string", "default": "" }
      }
    },

    "provenance": {
      "type": "object",
      "additionalProperties": false,
      "properties": {
        "sources": {
          "type": "array",
          "items": { "$ref": "#/$defs/source" },
          "default": []
        },
        "generated_by": { "type": "string", "default": "" },
        "generated_at": { "type": "string", "default": "" },
        "revision_of": { "type": "string", "default": "" }
      },
      "default": {}
    },

    "source": {
      "type": "object",
      "additionalProperties": false,
      "required": ["id", "kind"],
      "properties": {
        "id": { "type": "string" },
        "kind": { "enum": ["document", "interview", "measurement", "simulation", "estimate"] },
        "title": { "type": "string", "default": "" },
        "uri": { "type": "string", "default": "" },
        "accessed_at": { "type": "string", "default": "" }
      }
    }
  }
}
```

### Minimal example problem file

This example is intentionally small—it represents what a team might plausibly know at feasibility/concept stage, while still making the decision space executable.

```json
{
  "kind": "theta.arch_problem",
  "spec_version": "1.0.0",
  "id": "packaging_line_v1",
  "metadata": {
    "name": "Packaging cell architecture selection",
    "description": "Select a packaging cell architecture before FEED spend.",
    "created_at": "2026-04-06T10:30:00+13:00",
    "created_by": "team@example.com",
    "organization": "ExampleCo"
  },

  "decision_context": {
    "phase": "concept",
    "gate": "FEL2",
    "decision_type": "select_architecture",
    "estimate_class": { "framework": "AACE_18R-97_process", "class": 4 }
  },

  "system_boundary": {
    "in_scope": ["cell layout", "material handling", "robot count", "sensing approach", "controls architecture"],
    "out_of_scope": ["building utilities", "upstream product formulation", "warehouse management system"]
  },

  "metrics": {
    "capex_total": {
      "title": "Total installed CAPEX",
      "unit": { "system": "currency", "code": "USD" },
      "direction": "min",
      "aggregation": "p50"
    },
    "throughput": {
      "title": "Steady-state throughput",
      "unit": { "system": "ucum", "code": "1/h" },
      "direction": "max",
      "aggregation": "min"
    },
    "footprint": {
      "title": "Cell footprint",
      "unit": { "system": "ucum", "code": "m2" },
      "direction": "min",
      "aggregation": "max"
    },
    "energy_per_unit": {
      "title": "Energy per unit packaged",
      "unit": { "system": "ucum", "code": "kW.h/1" },
      "direction": "min",
      "aggregation": "expected_value"
    }
  },

  "variables": [
    {
      "id": "material_handling",
      "type": "categorical",
      "description": "How parts move between stations",
      "domain": { "values": ["belt_conveyor", "servo_indexer", "agv"] },
      "default": "belt_conveyor",
      "tags": ["flow"]
    },
    {
      "id": "robot_count",
      "type": "integer",
      "description": "Number of robots in cell",
      "domain": { "min": 0, "max": 6 },
      "default": 2,
      "tags": ["robotics"]
    },
    {
      "id": "vision_mode",
      "type": "categorical",
      "description": "Primary perception strategy",
      "domain": { "values": ["none", "fixed_2d", "stereo_3d"] },
      "default": "fixed_2d",
      "tags": ["sensing"]
    }
  ],

  "constraints": [
    {
      "kind": "metric_bound",
      "metric": "capex_total",
      "op": "<=",
      "value": { "value": 4500000, "unit": { "system": "currency", "code": "USD" } }
    },
    {
      "kind": "metric_bound",
      "metric": "footprint",
      "op": "<=",
      "value": { "value": 120, "unit": { "system": "ucum", "code": "m2" } }
    },
    {
      "kind": "metric_bound",
      "metric": "throughput",
      "op": ">=",
      "value": { "value": 1800, "unit": { "system": "ucum", "code": "1/h" } }
    }
  ],

  "objectives": [
    { "metric": "capex_total", "priority": "primary" },
    { "metric": "energy_per_unit", "priority": "secondary" }
  ],

  "preference_model": {
    "mode": "pareto"
  },

  "scenarios": [
    {
      "id": "nominal",
      "title": "Nominal operation",
      "probability": 0.7,
      "inputs": {
        "demand_rate": { "value": 1800, "unit": { "system": "ucum", "code": "1/h" } }
      }
    },
    {
      "id": "peak",
      "title": "Peak operation",
      "probability": 0.3,
      "inputs": {
        "demand_rate": { "value": 2400, "unit": { "system": "ucum", "code": "1/h" } }
      }
    }
  ],

  "assumptions": [
    {
      "id": "a1",
      "statement": "One operator per shift available for the cell.",
      "impact": "May constrain achievable uptime and recovery from jams.",
      "confidence": 0.6,
      "source_ref": "ops_interview_2026_04_01"
    }
  ],

  "provenance": {
    "sources": [
      {
        "id": "ops_interview_2026_04_01",
        "kind": "interview",
        "title": "Operations manager interview (staffing assumptions)",
        "uri": "",
        "accessed_at": "2026-04-01T16:00:00+13:00"
      }
    ],
    "generated_by": "theta_cli 0.3.1",
    "generated_at": "2026-04-06T10:30:00+13:00",
    "revision_of": ""
  }
}
```

### Notes on standards alignment

- The file is JSON per the Internet Standards Track definition of JSON as a lightweight, language-independent interchange format with defined primitive types and portability guidance. citeturn4view3  
- The validation layer uses JSON Schema Draft 2020-12, which defines a JSON-based format for describing and validating the structure of JSON documents (schemas themselves are JSON documents). citeturn4view1turn4view2  
- Unit codes are designed to be compatible with UCUM to ensure unambiguous, machine-to-machine communication of quantities with units. citeturn5search0turn5search16

## Governance, versioning, and LLM-agent ergonomics

### Conformance levels tied to front-end maturity

To prevent accidental “false precision,” define conformance tiers that intentionally mirror front-end deliverable maturity concepts emphasized in estimating and front-end practice. citeturn2view2turn3view2

A practical pattern:

- **Tier A (Feasibility):** required = decision context, system boundary, top metrics, coarse variables, coarse constraints, scenarios. Uncertainty recommended.
- **Tier B (Concept / FEL2):** add requirements with verification bindings, explicit uncertainty distributions, at least one model binding.
- **Tier C (Detailed scope):** add richer compatibility constraints, risk register, traceability from each constraint/objective back to sources and assumptions.

### Preventing agent-induced ambiguity

LLM/agent authorship is useful, but it adds a known failure mode: plausible text that is not grounded in data. The spec should therefore include two structural guardrails:

- **Every important number should be either (a) sourced or (b) explicitly marked as an assumption with confidence.** This matches the front-end emphasis on decision-ready information and the provenance motivation of assessing reliability/trustworthiness. citeturn5search1turn2view3
- **No “free-form” code execution inside the file.** Constraints/objectives must be declarative so the evaluation engine is deterministic and auditable, consistent with the goal of creating “informed decisions” at the front end. citeturn2view0turn2view3

### Record-keeping as a first-class outcome

Front-end planning often aims to reduce changes and improve cost/schedule outcomes by improving definition and alignment early. citeturn3view1turn3view0  
A JSON problem-definition file can serve as the “decision basis record” if you enforce:

- immutability-by-default (new revisions reference `revision_of`)
- provenance capture for each revision
- stable IDs for requirements/metrics/variables, enabling traceability across iterations

This makes the artifact usable not only for computing trade-offs and generating candidate architectures, but also for governance: the organization can audit *what was believed when the capital was committed*, which is exactly what front-end gating is meant to formalize. citeturn2view3turn3view2