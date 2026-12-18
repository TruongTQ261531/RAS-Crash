# Observation and split contract

Registered at 2e161c3 before fitting. Run `python split.py` for the complete CSV. Expected SHA-256 is `727fb3933388f699db7add32440c2c2f5007ce2ef436d1c53979acee3aae8903`. The generator asserts this hash. This is a development design, not a final protocol freeze.

| Role and domain | Inclusive group IDs | Encounter groups | Windows | Contacts | Hard braking without contact |
|---|---|---:|---:|---:|---:|
| Train A | 100000–100239 | 240 | 960 | 676 | 284 |
| Calibration A | 101000–101079 | 80 | 320 | 231 | 89 |
| Development A | 102000–102119 | 120 | 480 | 345 | 135 |
| Development B | 202000–202119 | 120 | 480 | 339 | 141 |

Only these four blocks are generated. Confirmation IDs start at 110000 and 210000. Final IDs start at 120000 and 220000. Each reserved block lists 5,000 uninstantiated seeds. No outcomes were generated or inspected for those IDs. Four geometry variants share one encounter. A seed owns pose, velocities, braking and road inputs across variants and remains intact in out-of-fold learning, resampling and transfer. D7 and stress transformations reuse the same units.

[Provenance](DATA_PROVENANCE.json) hashes the generator and every native array. Entire camera streams and sensor matrices were unique. Near duplicates among relatives are expected. A 200 Hz planar step supplies simulated gravity-free acceleration from velocity changes and yaw rate, filtered and sampled at 100 Hz, including a noisy initial sample. A pinhole renderer produces 21 front grayscale JPEGs at 10 Hz over the identical two seconds. No actual camera, phone telemetry or independently observed human outcome. First nonzero solver impulse defines a binary ego contact. Domain A uses the magnitude of the Pymunk post-solve impulse and B uses MuJoCo normal force times step duration. Never compare impulse magnitudes as equivalent severity labels. No inference access to labels, impulse, timing of contact, end markers, seeds, variant, family or file name. No pre-impact claim.

[Physical probes](validity.json) check isolated equal masses, momentum conservation, no kinetic energy creation, expected first contact near 200 ms and no impact at a 5 m gap. This numerical check does not validate crash pulse realism. Contact has no deformation model. Controllers, simplified road response and rendering are shared. Correction to the prospective description: B changes solver, mass range, focal length and brightness. It uses new draws of the same maneuver and pose distributions. Leave-one-family-out analysis separately tests maneuver shift. Pymunk and MuJoCo are used to generate original synthetic observations. No licensed third-party scenes or human records were incorporated. See [external evidence](DATA_FEASIBILITY.md) and the repository data policy.
