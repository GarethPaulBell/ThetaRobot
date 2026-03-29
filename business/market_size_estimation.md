# TAM, SAM, and SOM Estimate for Theta as an Architecture Decision Engine for Automated Physical Systems

## What market Theta is actually in

Theta’s value proposition is a *front-end decision system* for automated physical systems: it helps teams choose a machine/system architecture **before** they commit capital to detailed engineering, procurement, and build. In capital projects language, this maps to the same economic “bucket” as **front-end planning / front-end loading (FEP/FEL)** and the engineering component often called **front-end engineering design (FEED)**—i.e., the period where the project’s architecture, constraints, and trade‑offs are defined tightly enough to justify (or kill) the spend. citeturn5search2turn4view0

Why that mapping matters: empirical work on large industrial projects shows that higher FEED accuracy is associated with better cost performance (lower cost growth), and the study explicitly frames the front-end phase as where owners make “informed decisions” about whether to proceed. citeturn4view0turn4view1

This is also consistent with construction/capital program bodies emphasizing that front-end planning improves cost/schedule outcomes and reduces changes and “project disasters,” which is directionally the same economic rationale Theta is selling: pay a small amount early to avoid large error later. citeturn5search2

image_group{"layout":"carousel","aspect_ratio":"16:9","query":["warehouse automation robotics ASRS sortation system","packaging machinery automated packaging line palletizing robot","factory simulation software discrete event simulation manufacturing"],"num_per_query":1}

## Sizing method and assumptions used

Because Theta is a *decision engine* rather than a piece of hardware, the cleanest market sizing approach is to anchor on two independently observable “spend pools,” then triangulate:

**Spend pool A (capex-driven, front-end share):**  
1) Identify the annual spend on automated-system categories where architecture choice is material (warehouse automation, packaging machinery, broader factory automation). citeturn9view0turn10view0turn4view3turn4view4  
2) Estimate the portion of project cost typically spent in front-end engineering. Industry guidance for process-industry projects commonly places **engineering at ~10–20% of total installed cost (TIC)** and **FEED at ~2–3% of TIC** (with FEED depth varying). citeturn5search1  
3) Theta’s *addressable* portion of that front-end spend is then the sub-share specifically tied to architecture search/evaluation (not all FEED deliverables).

**Spend pool B (software-driven, “closest substitute”):**  
Use markets that already monetize similar activities: discrete-event simulation software, warehouse simulation, and adjacent digital-twin/simulation usage in manufacturing/logistics. citeturn11view0turn12view0turn13view1

### Two parameters to keep explicit
These drive the final TAM/SAM more than anything else:

**Front-end share (F):** 2–3% of TIC used as an approximation for “front-end design + definition work.” citeturn5search1  
**Theta capture share (C):** the fraction of that front-end spend plausibly paid to Theta as software + enablement (licenses, integration, training, decision support), acknowledging most FEED spend is still human engineering work.

In the absence of Theta-specific pricing and conversion data, this report treats **C as a scenario variable (5% / 10% / 15%)**, not as a claimed industry fact.

## TAM estimate

### Core TAM definition used
**Core TAM (what Theta is credibly “about” from day 1):** annual spend on **front-end architecture decision work** for automated physical systems in factory and warehouse automation.

A defensible way to bound this is to start from published automation market totals and then take the front-end share.

A well-cited industry synthesis (database-style) estimates:
- **Factory automation** market size around **$102B (2023)** and **~$196B (2030)** (figure shows growth acceleration to ~10% CAGR post‑2023). citeturn4view3  
- **Warehouse automation** market size around **$21B (2023)** with a trajectory toward **~$50B by 2030** (figure shows ~13% growth expectation). citeturn4view4  
- Combined factory+warehouse automation in that same source is therefore on the order of **$123B (2023)**. citeturn4view3turn4view4

To express this nearer “today,” another market source places **warehouse automation at $36.24B in 2026**. citeturn9view0  
For factory automation, the 2023-to-2030 growth path shown above implies a mid‑decade level meaningfully above 2023 (the figure explicitly indicates stronger growth from 2023–2030). citeturn4view3

### Core TAM calculation (capex → front-end → Theta)
Using the factory+warehouse automation scale and applying the FEED-style front-end share:

- **Front-end spend pool ≈ (factory + warehouse automation) × F**  
- **Core TAM (Theta revenue) ≈ (factory + warehouse automation) × F × C**

Using a mid‑decade combined capex footprint on the order of the 2023 base scaled forward by the post‑2023 growth shown (to keep the math transparent, treat this as an order‑of‑magnitude estimate anchored in the cited market sizes and growth). citeturn4view3turn4view4

**Resulting Core TAM (annual):** roughly **$0.2B to $0.75B** (software + associated enablement), with a reasonable “planning midpoint” around **$0.35B–$0.5B**, driven primarily by whether Theta can capture 10% vs 15% of the front-end decision spend pool.

This range is consistent with (and bounded by) the fact that the global **discrete-event simulation software market**—a close substitute for “model-before-build” decisions—was estimated around **$1.70B in 2025** (growing from $1.56B in 2024). citeturn11view0  
Theta is not the whole DES market, but it can credibly live inside it as a specialized decision engine focused on architecture enumeration/ranking rather than general-purpose simulation authoring.

### Expansion TAM (if Theta generalizes beyond discrete automation)
If Theta extends to a broader share of industrial automation (including areas closer to traditional industrial automation spend), one market estimate places **industrial automation at ~$299B in 2026**. citeturn6search21  
Applying the same front-end share logic yields a larger front-end decision pool.

**Expansion TAM (annual):** plausibly **$0.3B–$1.35B**, depending mainly on whether Theta remains niche to discrete automation architecture decisions or becomes a broader front-end decision standard across industrial automation categories. citeturn6search21turn5search1

## SAM estimate

### SAM definition used
**SAM (serviceable available market):** the portion of the Core TAM that matches the *highest-probability, near-term* Theta fit:

- **Warehouse automation** projects (AS/RS, sortation, AMRs, high-throughput fulfillment)  
- **Packaging machinery / packaging-line automation** (cartoning, palletizing, end-of-line cells, line balancing and buffering decisions)

These are domains where:
- Throughput/coordination trade-offs are central (Theta’s evaluation outputs map cleanly), and
- Capex stakes are high enough to support paid decision tooling, and
- Market size data is available to anchor a sizing model. citeturn9view0turn10view0

### SAM calculation (anchored to warehouse automation + packaging machinery)
Anchors:
- Warehouse automation: **$36.24B in 2026**. citeturn9view0  
- Packaging machinery: **$59.30B in 2024** and **$62.08B in 2025**. citeturn10view0  

Treating these as a combined “Theta-wedge capex pool” near **~$98B/year** (warehouse automation 2026 + packaging machinery 2025) yields:

- Front-end spend pool = **$98B × (2–3%) ≈ $2.0B–$3.0B** (using the FEED share as an approximation). citeturn5search1turn9view0turn10view0  
- SAM (Theta revenue) = that pool × C, where C is Theta’s capture share of front-end architecture decision work.

**SAM (annual, software + enablement):** approximately **$0.10B–$0.44B**, with a practical midpoint around **$0.15B–$0.30B**.

This is directionally supported by the existence of a distinct, monetized “warehouse simulation” software segment (valued **~$552M in 2023**, with strong growth). citeturn12view0  
In other words: there is already a substantial spend category focused specifically on simulating warehouse operations—Theta is positioned to either (a) sell into those same budgets, or (b) replace some of the manual model-building effort by turning architecture search into a structured, reusable engine.

### Geographic note
If you narrow SAM to geographies where you can sell/support first (e.g., North America + Europe initial‑go‑to‑market), one warehouse automation source provides regional shares (North America ~32%, Europe ~26%, Asia‑Pacific ~34%). citeturn9view0  
That implies that a “Western-first” wedge could still cover a majority-ish share of warehouse automation spend without requiring APAC penetration on day one. citeturn9view0

## SOM estimate

### SOM definition used
**SOM (serviceable obtainable market):** what Theta can realistically capture within ~3–5 years given:
- adoption friction (toolchain integration, model trust, validation requirements),
- competitive substitutes (consulting studies + existing simulation platforms), and
- typical enterprise buying cycles for capex and engineering software.

This section therefore presents a scenario-based SOM (because any single-point SOM would be false precision without your actual ACV, cycle time, and conversion).

### Adoption constraints that materially cap SOM
Two constraints are visible directly in adjacent-market descriptions:

1) Warehouse automation is widely described as facing **high upfront capital investment and integration complexity**, which makes buyers risk-sensitive and slows decision cycles (good for value-based sale, bad for fast volume). citeturn9view0  
2) Discrete-event simulation and digital-twin tooling is increasingly tied to cloud/subscription models and AI-enhanced analytics, but adoption still requires data and workflow maturity. citeturn11view0turn13view1turn12view0  

This tends to create a market where early wins cluster among:
- large integrators/OEMs doing repeated system design, and
- owner-operators with frequent automation programs (portfolio effect).

### SOM scenarios (5-year horizon), expressed as Theta annual revenue
To keep this operational, SOM is framed as: **# of paying accounts × average annual contract value (ACV)**.  
ACV is left as a scenario variable (typical of engineering decision software: enterprise pricing varies widely by scope and seats; public list pricing is often unavailable). citeturn8view0turn8view1

A useful external sanity check on “how many big integrators exist” is that the entity["organization","WTWH Media","publisher of control engineering"] “System Integrator Giants” program ranks the top system integrators by self-reported integration revenue, demonstrating a visible tier of large integrator firms that could be early channel partners or direct customers. citeturn6search10turn6search11

**Conservative SOM (slow adoption, high-touch deployments):**
- 25–40 accounts (mix of integrators + OEMs + owner-operators)  
- $150k–$250k ACV  
- **SOM ≈ $4M–$10M ARR**

**Base SOM (credible product-market pull in warehouse + packaging):**
- 75–125 accounts  
- $200k–$300k ACV  
- **SOM ≈ $15M–$38M ARR**

**Upside SOM (category leadership in “architecture decision before build”):**
- 200–300 accounts  
- $250k–$400k ACV  
- **SOM ≈ $50M–$120M ARR**

These ranges are consistent with a SAM on the order of ~$0.15B–$0.30B/year: a 5-year SOM of ~$15M–$38M corresponds to roughly **5–25% of that midpoint SAM**, which is aggressive but not absurd if Theta becomes a repeatable workflow tool embedded in integrator/OEM processes rather than a one-off study product. citeturn9view0turn10view0turn5search1

## Summary table and sensitivities

### Point-in-time estimates (annual, USD)

| Metric | Definition used | Estimated range | “Planning midpoint” |
|---|---|---:|---:|
| TAM (Core) | Front-end architecture decisions in factory + warehouse automation | $0.2B–$0.75B | $0.35B–$0.5B |
| TAM (Expansion) | Broader industrial automation front-end decisions if Theta generalizes | $0.3B–$1.35B | $0.6B–$0.9B |
| SAM | Warehouse automation + packaging machinery wedge | $0.10B–$0.44B | $0.15B–$0.30B |
| SOM (5-year) | Obtainable revenue under adoption constraints | $4M–$120M ARR | $15M–$38M ARR |

All TAM/SAM values are derived from (1) cited market sizes for warehouse automation and packaging machinery, (2) cited engineering/FEED share heuristics (2–3% of TIC), and (3) explicit scenario assumptions for Theta’s capture share. citeturn9view0turn10view0turn5search1turn4view3turn4view4turn6search21

### Sensitivity: what moves the answer most
The spread is dominated by two multipliers:

1) **Front-end share (F):** 2% vs 3% is a 1.5× swing in TAM/SAM. citeturn5search1  
2) **Theta capture share (C):** 5% vs 15% is a 3× swing.

So the combined swing from low-case (2%, 5%) to high-case (3%, 15%) is **~4.5×**, which matches the width of the TAM/SAM ranges above. This is why the best way to tighten the estimate is not “more market reports,” but measuring your actual *conversion of front-end dollars into Theta spend* in pilots.

## Evidence-aligned interpretation

The market evidence supports the core thesis that (a) front-end accuracy matters economically, and (b) there is already non-trivial spend on simulation/digital representations to de-risk operations and capex decisions. citeturn4view0turn4view1turn12view0turn11view0turn13view1

Put differently: Theta’s business case is not a greenfield bet on whether people pay to model-before-build—it’s a bet on whether you can **productize** and **compress** a mix of simulation + engineering judgment into a structured architecture search that reliably produces decision-grade outputs faster/cheaper than the current mix of expert intuition, vendor-shaped solutioning, and bespoke simulation studies. citeturn11view0turn12view0turn9view0