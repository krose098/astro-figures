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
# Minimal — demo points, no background
python mw_hammer.py

# LPTs + binary LPTs + GCRTs over a Gaia all-sky map
python mw_hammer.py \
  --coords      examples/lpts.txt        --coords-color blue  --coords-label "LPTs" \
  --subpop1     examples/binary_lpts.txt --subpop1-color green --subpop1-label "LPTs (Binary)" \
  --subpop2     examples/gcrts.txt       --subpop2-color purple --subpop2-size 80 --subpop2-label "GCRTs" \
  --background  gaia_mw_hammer_nobackground.png \
  --output      lpt_skymap.pdf --dpi 300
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

### All options

```
Populations:
  --coords FILE_OR_PAIRS      Main population
  --coords-color COLOR        (default: red)
  --coords-size PT            Marker size (default: 50)
  --coords-alpha 0-1          (default: 0.8)
  --coords-label LABEL        Legend label (default: Sources)

  --subpop1 FILE_OR_PAIRS     Sub-population 1
  --subpop1-color / -size / -alpha / -label

  --subpop2 FILE_OR_PAIRS     Sub-population 2
  --subpop2-color / -size / -alpha / -label

  --comparison l,b            Single highlight point (star marker)
  --comparison-color / -size / -alpha / -label

Style:
  --background IMAGE          PNG all-sky background image
  --no-grid                   Hide the 30° graticule
  --grid-color COLOR          (default: white)
  --grid-alpha 0-1            (default: 0.3)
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

A good free background is the [Gaia DR3 all-sky map](https://www.esa.int/ESA_Multimedia/Images/2022/06/Gaia_s_all-sky_view) from ESA.
Download the full-resolution version and pass it with `--background`.

---

## Contributing

Pull requests for new figure scripts are welcome.
Each script should be self-contained, accept CLI arguments via `argparse`,
and include a matching `examples/` directory.

## License

MIT
