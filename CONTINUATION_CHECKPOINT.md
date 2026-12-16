# V4 continuation • 2026-12-16

Bounded execution COMPLETED. Scientific FAIL, generalization FAIL, engineering HOLD. No background job or new data access needed. Implementation branch research/sensor-vision. Started from c70a752, read independent 5c313c0, registered at e20c3ac, trained at fa567c9, replay at b605a5e. Preserve each commit. No final test evaluated.

From the branch root the exact non-training verification is

```sh
python -m unittest discover -s tests -p test_recovery_v4.py -v
(cd docs/research/recovery_v4 && sha256sum -c repeat.sha256)
```

For isolated CPU reproduction follow [MODEL.md](docs/research/recovery_v4/MODEL.md). Start from the [decision](docs/research/recovery_v4/README.md) and [source evidence](docs/research/recovery_v4/DATA.md) before any new work. All public outputs are on the implementation branch. Regenerate scratch, never commit it. Hold dependent experiments until materially new paired evidence resolves the blocker.
