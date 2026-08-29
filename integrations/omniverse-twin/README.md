# integrations/omniverse-twin (placeholder)

The master spec expects an existing NVIDIA Omniverse / OpenUSD digital-twin repository here to be
reused. **None was supplied with this course repo** (which contained only the NVIDIA Adversarial ML
notebooks + scripts).

Drop an Omniverse Kit app / OpenUSD project into this directory and it becomes the external
renderer for the shared `TwinStateEngine` via the SSE bridge. See:
- [`docs/omniverse-repo-analysis.md`](../../docs/omniverse-repo-analysis.md)
- [`docs/OMNIVERSE_INTEGRATION.md`](../../docs/OMNIVERSE_INTEGRATION.md)
- [`docs/nvidia-omniverse-deployment.md`](../../docs/nvidia-omniverse-deployment.md)

Until then, the web-based 2D twins are fully functional and require no Omniverse runtime.
