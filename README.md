# astro-figures

Command-line scripts for making publication-quality astronomy figures.

---

## Scripts

| Script | Description |
|--------|-------------|
| [`mw_hammer.py`](#mw_hammerpy) | Full-sky Hammer-projection source map over a Milky Way background |

---

## `mw_hammer.py`

Plot up to three source populations (plus an optional highlight point) over any all-sky background image, using an equal-area Hammer projection centred on the Galactic centre.

### Installation

```bash
pip install -r requirements.txt
```

### Quick start

```bash
# Recommended: everything in a YAML config file
python mw_hammer.py --config examples/lpt_plot.yaml

# Override individual fields on the fly (config takes effect first, then flags)
python mw_hammer.py --config examples/lpt_plot.yaml --output draft.png --dpi 100

# No config — pass everything inline, or omit coords entirely for demo points
python mw_hammer.py --coords examples/lpts.txt --background gaia.png --output out.pdf
```

### Coordinate files

Plain text, two whitespace-separated columns — Galactic longitude `l` and latitude `b` in degrees.
Lines beginning with `#` are ignored.

```
# l (deg)   b (deg)
332.464623  -2.600951
 22.152688  -2.062968
```

Alternatively, pass coordinates **inline** using space-separated `l,b` pairs:

```bash
--coords "332.46,-2.60 22.15,-2.06 24.55,-1.06"
```

### Config file (YAML)

Copy `examples/lpt_plot.yaml` and edit to taste.
All keys match the CLI flags below (hyphens or underscores both work).
File paths in the YAML are resolved relative to the YAML file itself.

```yaml
output: lpt_skymap.pdf
dpi: 300
background: ../gaia_mw_hammer_nobackground.png

coords: lpts.txt
coords-label: "LPTs"
coords-color: blue
coords-size: 60

subpop1: binary_lpts.txt
subpop1-label: "LPTs (Binary)"
subpop1-color: green
subpop1-size: 80

subpop2: gcrts.txt
subpop2-label: "GCRTs"
subpop2-color: purple
subpop2-size: 80

# comparison: "340.999868,-11.154955"
# comparison-label: "ASKAP J1745"
```

### All options (CLI flags override the config)

```
  --config FILE.yaml          Load options from a YAML file

Populations:
  --coords FILE_OR_PAIRS      Main population
  --coords-color / -size / -alpha / -label

  --subpop1 FILE_OR_PAIRS     Sub-population 1
  --subpop1-color / -size / -alpha / -label

  --subpop2 FILE_OR_PAIRS     Sub-population 2
  --subpop2-color / -size / -alpha / -label

  --comparison l,b            Single highlight point (star marker), e.g. "340.99,-11.15"
  --comparison-color / -size / -alpha / -label

Style:
  --background IMAGE          PNG all-sky background image
  --no-grid                   Hide the 30° graticule
  --grid-color / --grid-alpha
  --figsize W,H               Figure size in inches (default: 12,6)

Output:
  --output / -o FILE          Save to file (pdf/png/svg/…)
  --dpi INT                   Resolution (default: 150)
  --show                      Display interactively
```

### Python API

The script can also be imported and called directly:

```python
from mw_hammer import plot_hammer_projection

lpts     = [(332.46, -2.60), (22.15, -2.06)]
binaries = [(247.90, -13.64), (150.46, 55.52)]

plot_hammer_projection(
    coordinates=lpts,
    background_image="gaia_mw_hammer_nobackground.png",
    point_color="blue", point_label="LPTs",
    subpop1_coords=binaries, subpop1_color="green", subpop1_label="LPTs (Binary)",
    save_file="output.pdf", dpi=300,
)
```

### Background image

A good free background is the [Gaia EDR3 all-sky colour map in Hammer projection](https://sci.esa.int/web/gaia/-/the-colour-of-the-sky-from-gaia-s-early-data-release-3) from ESA (credit: ESA/Gaia/DPAC, CC BY-SA 3.0 IGO).
Download the full-resolution version and pass it with `--background`.

---

## Contributing

Pull requests for new figure scripts are welcome.
Each script should be self-contained, accept CLI arguments via `argparse`,
and include a matching `examples/` directory.

## License

MIT
