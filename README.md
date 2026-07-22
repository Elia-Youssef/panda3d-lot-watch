# LotWatch: Parking Occupancy Monitor

[![Python 3](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Panda3D 1.10.16](https://img.shields.io/badge/Panda3D-1.10.16-E34F26)](https://www.panda3d.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

> Runtime source lives in `project/`. Commands that use `main.py` or `requirements.txt`
> should be run from that directory unless the command explicitly starts at the repository root.

LotWatch is a continuously running Panda3D parking-facility simulation. Vehicles
arrive automatically, enter through a responsive barrier, occupy one of 20 marked
bays, dwell, and leave so the same capacity can be used again. A persistent
dashboard keeps the physical occupancy count and facility status visible throughout
the cycle.

![LotWatch at full occupancy](project/docs/images/lotwatch_04_full.png)

## Features

- Automatic vehicle arrival, entry, parking, dwell, departure, and capacity reuse.
- Random selection among open bay targets instead of repeatedly favoring one fixed bay.
- A visible entrance gate that raises for arriving traffic and lowers after passage.
- Twenty readable parking spaces in two banks, with outlines, curb stops, and distinct
  green available and red occupied states.
- A live dashboard for total, occupied, available, occupancy percentage, and
  `AVAILABLE` or `FULL` facility status.
- Keyboard and on-screen reset paths that restore one clean baseline without adding
  tasks, event bindings, nodes, intervals, collision solids, or interface elements.
- Delta-time-based simulation with a fixed 30 Hz simulation tick and an accumulator
  that preserves frame remainder instead of dropping elapsed time.
- Procedural presentation with no third-party asset files bundled in the project.

## Requirements

The verified development environment is:

- Python 3.13.3
- Panda3D 1.10.16
- Windows 11

`requirements.txt` intentionally pins `panda3d==1.10.16`. Other Python, Panda3D,
operating-system, and graphics-driver combinations have not been verified in this
checkout.

## Installation

From the directory containing `main.py`, install the pinned runtime dependency:

```powershell
python -m pip install -r requirements.txt
```

No external models, textures, audio, or font files need to be downloaded.

## Run

Launch from the directory containing `main.py`:

```powershell
python main.py
```

The application opens at 1280x720 and begins generating vehicles automatically.

## Controls

| Input | Action |
|---|---|
| `R` | Clear every vehicle and restore all 20 bays and dashboard values. |
| `RESET (R)` button | Run the same complete reset from the dashboard. |
| `Esc` | Exit the application. |

There are no driving controls. LotWatch is an operations monitor, not a driving game.

## Simulation lifecycle

1. A vehicle appears on the inbound lane and joins the three-position entrance queue.
2. The front vehicle receives an open bay target only when it is ready to enter.
3. The gate raises, the vehicle follows fixed waypoints into its target, and the bay
   becomes occupied when parking completes.
4. After a randomized 26-46 second dwell, the vehicle leaves through the outbound lane.
5. The bay becomes available after the vehicle clears it, then a later arrival can use
   it again.

The route is deliberately simple. LotWatch does not implement pathfinding, collision
avoidance, autonomous navigation, realistic vehicle physics, or a reservation system.

## Dashboard semantics

| Field | Meaning |
|---|---|
| Total Spaces | The fixed capacity of 20 physical bays. |
| Occupied Spaces | Bays containing parked vehicles. |
| Available Spaces | Physical bays not currently occupied. |
| Occupancy | `occupied / total`, rounded to a whole percentage. |
| Facility Status | `FULL` only at 20 occupied bays; otherwise `AVAILABLE`. |

Metrics are derived from the parking-space states on every update. They are not tracked
in a second counter, which prevents the display from drifting away from the lot.

## Screenshots

| Controlled entry | Filling |
|---|---|
| ![Gate raised for an arriving vehicle](project/docs/images/lotwatch_02_gate_entry.png) | ![LotWatch filling with live dashboard values](project/docs/images/lotwatch_03_filling.png) |

| Turnover | Reset |
|---|---|
| ![A departing vehicle returns one bay to available](project/docs/images/lotwatch_06_turnover.png) | ![LotWatch restored to its empty baseline](project/docs/images/lotwatch_07_reset.png) |

The full-state interface also remains visible after a square-window resize:
[900x900 full-state capture](project/docs/images/lotwatch_05_full_square.png).

## Reset behavior

Both reset inputs call the same idempotent path. Reset removes all live vehicle nodes,
clears assignment history and timers, returns every bay to `FREE`, lowers the gate,
creates a fresh random generator, and rewrites the five existing dashboard values.
The world, dashboard, event bindings, and single `lot-update` task are reused.

## Project structure

```text
main.py             Application setup, input, fixed simulation ticks, and reset
theme.py            Colors, layout dimensions, timing, and tuning constants
geometry.py         Solid-color box/card/outline helpers, camera, and lighting
lot.py              Parking spaces, physical occupancy, and static facility scene
gate.py             Demand-driven entrance barrier
vehicles.py         Vehicle visuals, queue, lifecycle state machine, and assignment
dashboard.py        Persistent metrics panel, legend, occupancy bar, and reset button
Config.prc          Window, antialiasing, and disabled-audio configuration
requirements.txt    Exact Panda3D runtime dependency
docs/images/        Reviewed public screenshots generated from the running application
README.md           Installation, operation, verification, and project notes
```

In the development checkout, the automated suites are stored beside the distributable
project at `../tests/`. The same test files also support a standalone repository with
runtime files at the root and tests in `tests/`.

## Automated verification

From this directory in the development checkout, run the complete non-interactive
verification workflow:

```powershell
python -B ../tests/run_all.py
```

The runner executes static/source-quality checks, natural lifecycle and reset
integration checks, an offscreen task-loop smoke test, and deterministic soak tests.
The soak covers 30 simulated minutes across three seeds, 10-120 fps schedules, long
frame hitches, identical cross-rate lifecycle signatures, and 100 repeated active
resets.

Run an individual suite from this directory when isolating a failure:

```powershell
python -B ../tests/test_static.py
python -B ../tests/test_logic.py
python -B ../tests/test_smoke.py
python -B ../tests/test_soak.py
```

After assembling a standalone repository with `tests/` at its root, the equivalent
command is:

```powershell
python -B tests/run_all.py
```

Validate the exact sanitized standalone layout in a temporary directory with:

```powershell
python -B ../tests/verify_public_copy.py
```

In a standalone repository, use `python -B tests/verify_public_copy.py` instead.

Generate fresh local visual-review captures from the development checkout with:

```powershell
python -B ../tests/capture.py ../tests/_screens
```

The capture directory is intentionally ignored. The curated images under
`docs/images/` are the reviewed public set.

## Manual stability checklist

1. Start `python main.py` and confirm an empty 20-space dashboard appears with no
   traceback or missing-asset message.
2. Observe automatic arrivals, a raised and lowered gate, parking in multiple bays,
   live dashboard changes, full occupancy, natural departure, and capacity reuse.
3. Press `R` while vehicles are active and confirm an immediate empty baseline.
4. Click `RESET (R)` and confirm the same result without relaunching.
5. Resize the window and confirm the dashboard, spaces, and vehicles remain readable.
6. Repeat resets, then press `Esc` and confirm the window and process exit cleanly.

## Assets and dependency provenance

LotWatch ships no third-party model, texture, audio, or font files. Facility geometry,
vehicle arrangements, colors, and interface composition are authored in Python. Box
meshes use Panda3D's bundled `models/box` primitive with its texture state disabled;
text uses Panda3D's default renderer. The screenshots in `docs/images/` are captures
of this project and are documentation, not runtime dependencies.

Panda3D is a separate dependency distributed under its own
[Modified BSD license](https://github.com/panda3d/panda3d/blob/v1.10.16/LICENSE).
That license does not license the LotWatch source code.

## Scope and limitations

LotWatch focuses on one continuously operating desktop facility. It does not include
manual driving, advanced traffic behavior, pathfinding, collision avoidance,
autonomous navigation, networking, persistence, save/load, payment processing,
reservations, realistic physics, scoring, objectives, progression, victory, or defeat.
The queue and route are intentionally compact, the camera is fixed, there is no audio,
and only the exact environment listed above has been verified.

## License

The original source code and documentation are available under the [MIT License](LICENSE).
Third-party assets, where present, retain the terms recorded in the asset notice.
