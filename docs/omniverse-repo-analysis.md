# Omniverse repository analysis

The master specification assumes an existing NVIDIA Omniverse / OpenUSD digital-twin repository is
provided under `/integrations/omniverse-twin`, to be inspected and reused before building an
integration bridge.

## Finding
**No Omniverse/OpenUSD repository was supplied with this course repo.** The repository contained
only the NVIDIA *Adversarial Machine Learning* course materials (notebooks + Python scripts). The
`integrations/omniverse-twin/` directory therefore exists as a placeholder for a future drop-in.

Rather than fabricate a 3D scene (which would violate the platform's own evidence-integrity
principle), we ship:
1. A single canonical `TwinStateEngine` (`services/api/app/twins/engine.py`) that already drives the
   web twins, and
2. A stable **bridge contract** an external renderer can consume without any change to the engine.

## What we would inspect (when a repo is provided)
Per the brief, before modifying an existing Omniverse repo we would document: the Kit application
structure, extensions, USD stage layout, existing simulation/state architecture, streaming
functionality, and the reusable components — then define the minimal changes to subscribe it to our
shared state. See [nvidia-omniverse-deployment.md](nvidia-omniverse-deployment.md) and
[OMNIVERSE_INTEGRATION.md](OMNIVERSE_INTEGRATION.md).

## Adaptation for this subject
Adversarial ML is not a physical-systems domain, so a 3D twin is less central than for, say, an
inference data center. The high-value, honest visualizations here are the interactive 2D twins
(decision boundaries, query budgets, ROC/AUC, poison rates, robustness/accuracy trade-offs), which
are fully implemented. A 3D layer remains an optional enhancement, cleanly enabled by the bridge.
