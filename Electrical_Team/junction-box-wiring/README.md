# Junction box wiring

WireViz drawings for the junction box internal wiring.

## Setup (once) in terminal

### Windows

1. Install **Python 3.13** and **Graphviz** (`winget install Graphviz.Graphviz`)
2. Create the venv and install WireViz:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### Mac

1. Install **Python 3.13** and **Graphviz** with [Homebrew](https://brew.sh):

```bash
brew install python@3.13 graphviz
```

2. Create the venv and install WireViz:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

## Render

(run the render.py file in an IDE or do the below...)
Render every harness:

```powershell
# Windows
.venv\Scripts\python.exe render.py
```

```bash
# Mac
.venv/bin/python render.py
```

Or just one (or a few):

```powershell
# Windows
.venv\Scripts\python.exe render.py harnesses\isospi_chain.yml
```

```bash
# Mac
.venv/bin/python render.py harnesses/isospi_chain.yml
```

Use `render.py`, not plain `wireviz.exe`: it merges the connector library into
each harness and adds the custom **HV** colour code (orange swatch labelled
"HV") used to mark high-voltage pins.

Outputs are named after each harness file. The `.svg`, `.html` and `.bom.tsv`
stay next to the YAML in `harnesses/`. Harness PNGs only go to `renders/` if the
harness is listed in `KEEP_HARNESS_PNGS` in `render.py` (currently just
`isospi_chain`). None of the outputs are committed: render locally after pulling.

`renders/` ends up with: the board pages, `isospi_chain.png` and `overview.png`.
A full run (no arguments) clears old PNGs from `renders/` first.

Every run also draws one **board page** per board, with every connector from the
library on it (whether a harness uses it yet or not):
`renders/board_MCU.png`, `board_CMU.png`, `board_DCDC.png`, `board_IMD.png`.
Connectors are sorted onto pages by name prefix, set in `BOARDS` at the top of
`render.py` (e.g. `MASTER_` goes on the MCU page). A connector matching no prefix
lands on `board_Other.png`.

A full run (no arguments) also rebuilds an **overview sheet** with all the
harness renders on one page, grouped into boxed sections:

- `renders/overview.png`: one big image, for sending or printing
- `harnesses/overview.html`: open in a browser, stays sharp when zoomed, with section links

To change the sections, edit `SECTIONS` at the top of `overview.py`. A new harness
that isn't listed there lands in an "Other" section automatically.

## Layout

```
library/                    connector definitions, each defined once
  connectors_power.yml      DCDC, DCDC_FAN, IMD
  connectors_cmu.yml        CMU_V_LO, CMU_V_HI, CMU_TEMP_Left/Right, CMU_SPI_A/B
  connectors_master.yml     MASTER_U9, MASTER_H1, MASTER_H7/H8 (CAN),
                            MASTER_H14 (SWD), MASTER_U58 (UART), MASTER_USB3
harnesses/                  one file per physical harness: cables + connections only
  junction_box.yml          DC-DC, DC-DC fan, IMD
  master_main.yml           master U9: 12V, CAN, contactors, enables, fan, DC-DC
  can_bus.yml               master CAN headers H7, H8
  master_programming.yml    master SWD, UART, USB (bench only)
  isospi_chain.yml          master H1 to CMU SPI_A (crossed pair), SPI_B onward
  cmu_cell_taps.yml         CMU cell voltage taps
  cmu_ntc.yml               CMU thermistors
renders/                    generated PNGs: board_*.png, isospi_chain.png, overview.png (not committed)
render.py                   merges library/ into each harness and renders it
overview.py                 builds renders/overview.png and harnesses/overview.html
```

- Use a connector in a harness just by its name, e.g. `- CMU_SPI_A: [1, 2]`.
- Connector names must be unique across all library files: `render.py` stops
  with an error if one is defined twice.
- Each harness only draws the connectors its `connections` use.
- New harness: add a `.yml` to `harnesses/`; new part: add it to a `library/` file.

## Potential problems

Found while checking the connectors against `WM&WR_CMU_sch_2026-11-04.pdf` and
`WM&WR_MCU_sch_2026-11-04.pdf`. The connector pinouts in the YAML match the
schematics; these are issues in the schematics themselves.

| # | Where | Problem | Effect | How to check / fix | Status |
|---|-------|---------|--------|--------------------|--------|
| 1 | CMU NTC pull-up / filter section (10k + 10nF per sensor) | Net labels misspelled: `NET6`, `NCT8`, `NCT9` instead of `NTC6`, `NTC8`, `NTC9` | EasyEDA connects nets by name, so NTC6, NTC8 and NTC9 have no pull-up and the mux reads a floating voltage | Rename the three labels to `NTC6`, `NTC8`, `NTC9` | Open |
| 2 | CMU volts connector U14 (C8–C15) | Every wire has a grey dot (label end) next to a red dot (wire end); U12's wires don't | The C8–C15 labels may not actually join the wires to U14's pins, so cells 8–15 wouldn't be measured | In EasyEDA, click a C8 wire on U14 and check the whole C8 net highlights, or run the design check | Open |
| 3 | CMU NTC multiplexers | `NTC15` is a mux input with no connector | A floating mux channel reads noise | Tie it to GND, or ignore that channel in firmware | Open |
| 4 | Master isoSPI header H1, pin 2 | IM wire ends in grey (unconnected) dots at pin 2; pin 1 joins cleanly | If IM isn't joined to H1 pin 2, the isoSPI link to every CMU is dead | In EasyEDA, click the IM net and check H1 pin 2 highlights | Open |
| 5 | Master U3 (43045-2427, 24-pin) | Every pin unconnected | Either a spare connector on the BOM, or wiring that was never drawn | Confirmed an accident: U3 is not used, removed from the library. Delete it from the schematic and BOM so it isn't fitted. | Closed |
| 6 | Master U9 pin 10 `DCDC` | Master drives a "DCDC" signal, but the DC-DC board has no enable (CNT tied to -VIN) | The signal goes nowhere, or the DC-DC board is wrong | Decide: drop it, or use it to read the DC-DC's IOG (power good) | Open |
| 7 | Master USB3 (105164-0001) | Sheet title says USB-C, but the VCC/D-/D+/ID/GND pinout is micro-USB | Wrong cable / footprint assumption | Check the part actually fitted | Open |
