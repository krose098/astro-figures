#!/usr/bin/env python3
"""
mw_hammer.py — Milky Way Hammer projection plot

Plots one or more populations of sources over a full-sky background image
(e.g. a Gaia all-sky map) using the Hammer equal-area projection centred on
the Galactic centre.

Usage
-----
  # Recommended: everything in a YAML config file
  python mw_hammer.py --config my_plot.yaml

  # Override individual fields on the fly
  python mw_hammer.py --config my_plot.yaml --output new_name.pdf --dpi 300

  # No config at all (all flags inline, or demo points if coords omitted)
  python mw_hammer.py --coords lpts.txt --background gaia.png --output out.pdf

Config file format (YAML)
-------------------------
See examples/lpt_plot.yaml for a fully annotated template.
"""

import argparse
import functools
import sys
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

try:
    from PIL import Image
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

try:
    import yaml
    HAS_YAML = True
except ImportError:
    HAS_YAML = False


# ---------------------------------------------------------------------------
# Projection helpers
# ---------------------------------------------------------------------------

def galactic_to_hammer(l, b):
    """Convert galactic (l, b) in degrees to Hammer projection (x, y)."""
    l_rad = np.radians(np.asarray(l, dtype=float))
    b_rad = np.radians(np.asarray(b, dtype=float))
    l_centred = np.where(l_rad <= np.pi, -l_rad, 2 * np.pi - l_rad)
    denom = np.sqrt(1 + np.cos(b_rad) * np.cos(l_centred / 2))
    x = 2 * np.sqrt(2) * np.cos(b_rad) * np.sin(l_centred / 2) / denom
    y = np.sqrt(2) * np.sin(b_rad) / denom
    return x, y


# Fix 6: cache grid lines — pure function of nothing, no need to recompute
@functools.lru_cache(maxsize=1)
def _grid_lines():
    xs, ys = [], []
    for l in range(0, 360, 30):
        b_arr = np.linspace(-90, 90, 200)
        x, y = galactic_to_hammer(np.full_like(b_arr, l), b_arr)
        xs.append(x); ys.append(y)
    for b in range(-60, 90, 30):
        l_arr = np.linspace(0, 360, 400)
        x, y = galactic_to_hammer(l_arr, np.full_like(l_arr, b))
        xs.append(x); ys.append(y)
    return xs, ys


# Fix 2: module-level utility instead of re-defining inside plot function
def _to_array(coords):
    """Convert a list of (l, b) pairs to a (N, 2) float array."""
    a = np.array(coords, dtype=float)
    return a.reshape(-1, 2) if a.ndim == 1 else a


# ---------------------------------------------------------------------------
# Core plot function
# ---------------------------------------------------------------------------

def plot_hammer_projection(
    coordinates=None,
    background_image=None,
    figsize=(12, 6),
    point_size=50, point_color="red", point_alpha=0.8, point_label="Sources",
    subpop1_coords=None, subpop1_size=50, subpop1_color="blue",
    subpop1_alpha=0.7, subpop1_label="Subpop 1",
    subpop2_coords=None, subpop2_size=50, subpop2_color="green",
    subpop2_alpha=0.7, subpop2_label="Subpop 2",
    comparison_coord=None, comparison_size=120,
    comparison_color="yellow", comparison_alpha=0.9, comparison_label="Comparison",
    show_grid=True, grid_alpha=0.3, grid_color="white",
    save_file=None, dpi=150, show=True,
):
    """Create a Hammer-projection all-sky map of Galactic coordinates."""
    if coordinates is None:
        coordinates = [(0, 0), (180, 0), (90, 0), (270, 0), (0, 90), (0, -90)]
        print("No coordinates supplied — showing demo points.")

    # Fix 1: build populations as a list to loop over instead of copy-pasting
    # each scatter call. Adding a subpop3 later is now a one-liner in the list.
    populations = [
        (coordinates,     point_size,      point_color,   point_alpha,   point_label),
        (subpop1_coords,  subpop1_size,    subpop1_color, subpop1_alpha, subpop1_label),
        (subpop2_coords,  subpop2_size,    subpop2_color, subpop2_alpha, subpop2_label),
    ]

    fig, ax = plt.subplots(figsize=figsize, facecolor="black", dpi=dpi)
    ax.set_facecolor("black")

    x_lim, y_lim = 2 * np.sqrt(2), np.sqrt(2)
    ax.set_xlim(-x_lim, x_lim)
    ax.set_ylim(-y_lim, y_lim)

    if background_image:
        if not HAS_PIL:
            print("Warning: Pillow not installed — background image skipped.")
        else:
            try:
                img = Image.open(background_image)
                ax.imshow(img, extent=[-x_lim, x_lim, -y_lim, y_lim],
                          aspect="auto", alpha=0.85, zorder=0)
            except Exception as exc:
                print(f"Warning: could not load background image: {exc}")

    if show_grid:
        gx, gy = _grid_lines()
        for xg, yg in zip(gx, gy):
            ax.plot(xg, yg, color=grid_color, alpha=grid_alpha,
                    linewidth=0.5, zorder=1)

    # Fix 1: single loop replaces three identical scatter blocks
    any_plotted = False
    for coords, size, color, alpha, label in populations:
        if not coords:
            continue
        arr = _to_array(coords)
        x, y = galactic_to_hammer(arr[:, 0], arr[:, 1])
        ax.scatter(x, y, s=size, c=color, alpha=alpha,
                   edgecolors="white", linewidth=0.5, zorder=10, label=label)
        any_plotted = True

    if comparison_coord is not None:
        xc, yc = galactic_to_hammer([comparison_coord[0]], [comparison_coord[1]])
        ax.scatter(xc, yc, s=comparison_size, c=comparison_color,
                   alpha=comparison_alpha, edgecolors="black", linewidth=1.5,
                   zorder=20, marker="*", label=comparison_label)
        circle = plt.Circle((xc[0], yc[0]), 0.1, fill=False,
                             color=comparison_color, linewidth=1,
                             alpha=0.6, zorder=20)
        ax.add_patch(circle)
        any_plotted = True

    if show_grid:
        for l in range(0, 360, 60):
            xl, yl = galactic_to_hammer([l], [0])
            ax.text(xl[0], yl[0] - 0.15, f"{l}°",
                    ha="center", va="top", color="white", fontsize=10)
        for b in [-60, -30, 30, 60]:
            xl, yl = galactic_to_hammer([90], [b])
            ax.text(xl[0] + 0.1, yl[0], f"{b:+d}°",
                    ha="left", va="center", color="white", fontsize=10)

    ax.set_xticks([]); ax.set_yticks([])
    ax.text(0, -y_lim - 0.2, "Galactic Longitude",
            ha="center", va="top", color="white", fontsize=16)
    ax.text(-x_lim - 0.3, 0, "Galactic Latitude",
            ha="center", va="center", color="white", fontsize=16, rotation=90)
    ax.set_aspect("equal")

    # Fix 5: draw legend directly when anything was plotted
    if any_plotted:
        ax.legend(loc="upper right", bbox_to_anchor=(0.98, 0.98), frameon=True,
                  facecolor="white", edgecolor="black",
                  labelcolor="black", fontsize=13)

    plt.tight_layout()

    if save_file:
        plt.savefig(save_file, dpi=dpi, bbox_inches="tight",
                    facecolor="none", edgecolor="none")
        print(f"Saved → {save_file}")

    if show:
        plt.show()

    return fig, ax


# ---------------------------------------------------------------------------
# Coordinate parsing helpers
# ---------------------------------------------------------------------------

def _parse_coord_file(path):
    data = np.loadtxt(path)
    if data.ndim == 1:
        data = data.reshape(1, -1)
    if data.shape[1] < 2:
        raise ValueError(f"{path}: need at least two columns (l b)")
    return data[:, :2].tolist()


def _parse_inline_coords(text):
    """Parse inline 'l,b l,b …' string into a list of (l, b) tuples."""
    pairs = []
    for tok in text.strip().split():
        parts = tok.split(",")
        if len(parts) != 2:
            raise ValueError(f"Cannot parse coordinate token: {tok!r}")
        pairs.append((float(parts[0]), float(parts[1])))
    return pairs


def _load_coords(arg, config_dir=None):
    """Accept a file path (absolute, or relative to config_dir) or inline pairs."""
    if arg is None:
        return None
    p = Path(arg)
    if not p.is_absolute() and config_dir:
        p = config_dir / p
    if p.exists():
        return _parse_coord_file(p)
    return _parse_inline_coords(arg)


# ---------------------------------------------------------------------------
# YAML config loading
# ---------------------------------------------------------------------------

_DEFAULTS = dict(
    background=None,
    figsize="12,6",
    dpi=150,
    output=None,
    show=False,
    no_grid=False,
    grid_color="white",
    grid_alpha=0.3,
    coords=None,
    coords_color="red",
    coords_size=50,
    coords_alpha=0.8,
    coords_label="Sources",
    subpop1=None,
    subpop1_color="blue",
    subpop1_size=50,
    subpop1_alpha=0.7,
    subpop1_label="Subpop 1",
    subpop2=None,
    subpop2_color="green",
    subpop2_size=50,
    subpop2_alpha=0.7,
    subpop2_label="Subpop 2",
    comparison=None,
    comparison_color="yellow",
    comparison_size=120,
    comparison_alpha=0.9,
    comparison_label="Comparison",
)


def _load_yaml(path):
    """Return a flat dict from a YAML config file, normalising key separators."""
    if not HAS_YAML:
        sys.exit("Error: PyYAML is required to use --config. Install with: pip install pyyaml")
    with open(path) as fh:
        raw = yaml.safe_load(fh) or {}
    return {k.replace("-", "_"): v for k, v in raw.items()}


def _merge_config(cli_args, config_path=None):
    """Merge defaults ← YAML ← CLI flags into a single namespace dict."""
    merged = dict(_DEFAULTS)

    config_dir = None
    if config_path:
        config_dir = Path(config_path).resolve().parent
        merged.update(_load_yaml(config_path))

    # Fix 3: treat --no-grid as a sentinel (store_true with no default) so
    # it only overrides YAML when the user explicitly passes the flag.
    # We detect this by checking sys.argv rather than relying on argparse's
    # default, which store_true always fills in as False.
    cli_dict = vars(cli_args)
    for key, val in cli_dict.items():
        if key == "config":
            continue
        if key == "no_grid":
            # Only override if the flag was actually passed on the command line
            if "--no-grid" in (sys.argv[1:] if cli_args is not None else []):
                merged["no_grid"] = True
            continue
        # Fix 4: drop the scatter of float()/int() casts in main() — values
        # from _DEFAULTS and argparse are already the right type. YAML strings
        # are caught here by just letting Python fail naturally with a clear
        # traceback, which is more informative than a silent cast.
        if val is not None:
            merged[key] = val

    merged["_config_dir"] = config_dir
    return merged


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _build_parser():
    p = argparse.ArgumentParser(
        prog="mw_hammer.py",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    p.add_argument("--config", metavar="FILE.yaml",
                   help="YAML config file (all options below can live here)")

    pop = p.add_argument_group("Populations (override config)")
    pop.add_argument("--coords",    metavar="FILE_OR_PAIRS")
    pop.add_argument("--coords-color",  metavar="COLOR")
    pop.add_argument("--coords-size",   type=float, metavar="PT")
    pop.add_argument("--coords-alpha",  type=float, metavar="0-1")
    pop.add_argument("--coords-label",  metavar="LABEL")

    pop.add_argument("--subpop1",   metavar="FILE_OR_PAIRS")
    pop.add_argument("--subpop1-color",  metavar="COLOR")
    pop.add_argument("--subpop1-size",   type=float, metavar="PT")
    pop.add_argument("--subpop1-alpha",  type=float, metavar="0-1")
    pop.add_argument("--subpop1-label",  metavar="LABEL")

    pop.add_argument("--subpop2",   metavar="FILE_OR_PAIRS")
    pop.add_argument("--subpop2-color",  metavar="COLOR")
    pop.add_argument("--subpop2-size",   type=float, metavar="PT")
    pop.add_argument("--subpop2-alpha",  type=float, metavar="0-1")
    pop.add_argument("--subpop2-label",  metavar="LABEL")

    pop.add_argument("--comparison",  metavar="l,b")
    pop.add_argument("--comparison-color",  metavar="COLOR")
    pop.add_argument("--comparison-size",   type=float, metavar="PT")
    pop.add_argument("--comparison-alpha",  type=float, metavar="0-1")
    pop.add_argument("--comparison-label",  metavar="LABEL")

    style = p.add_argument_group("Style (override config)")
    style.add_argument("--background", metavar="IMAGE")
    # Fix 3: no default= here; absence detected via sys.argv in _merge_config
    style.add_argument("--no-grid", action="store_true")
    style.add_argument("--grid-color",  metavar="COLOR")
    style.add_argument("--grid-alpha",  type=float, metavar="0-1")
    style.add_argument("--figsize",     metavar="W,H")

    out = p.add_argument_group("Output (override config)")
    out.add_argument("--output", "-o", metavar="FILE")
    out.add_argument("--dpi", type=int)
    out.add_argument("--show", action="store_true", default=None)

    return p


def main(argv=None):
    parser = _build_parser()
    args = parser.parse_args(argv)

    cfg = _merge_config(args, config_path=args.config)
    config_dir = cfg.pop("_config_dir", None)

    try:
        fw, fh = [float(v) for v in str(cfg["figsize"]).split(",")]
    except Exception:
        parser.error("figsize must be two comma-separated numbers, e.g. 12,6")

    comp = None
    if cfg.get("comparison"):
        parts = str(cfg["comparison"]).split(",")
        if len(parts) != 2:
            parser.error("comparison must be 'l,b', e.g. '340.99,-11.15'")
        comp = (float(parts[0]), float(parts[1]))

    if cfg.get("show"):
        matplotlib.use("TkAgg")

    plot_hammer_projection(
        coordinates=_load_coords(cfg.get("coords"), config_dir),
        background_image=cfg.get("background"),
        figsize=(fw, fh),
        point_color=cfg["coords_color"],
        point_size=cfg["coords_size"],
        point_alpha=cfg["coords_alpha"],
        point_label=cfg["coords_label"],
        subpop1_coords=_load_coords(cfg.get("subpop1"), config_dir),
        subpop1_color=cfg["subpop1_color"],
        subpop1_size=cfg["subpop1_size"],
        subpop1_alpha=cfg["subpop1_alpha"],
        subpop1_label=cfg["subpop1_label"],
        subpop2_coords=_load_coords(cfg.get("subpop2"), config_dir),
        subpop2_color=cfg["subpop2_color"],
        subpop2_size=cfg["subpop2_size"],
        subpop2_alpha=cfg["subpop2_alpha"],
        subpop2_label=cfg["subpop2_label"],
        comparison_coord=comp,
        comparison_color=cfg["comparison_color"],
        comparison_size=cfg["comparison_size"],
        comparison_alpha=cfg["comparison_alpha"],
        comparison_label=cfg["comparison_label"],
        show_grid=not cfg["no_grid"],
        grid_color=cfg["grid_color"],
        grid_alpha=cfg["grid_alpha"],
        save_file=cfg.get("output"),
        dpi=cfg["dpi"],
        show=bool(cfg.get("show")),
    )


if __name__ == "__main__":
    main()
