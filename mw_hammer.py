#!/usr/bin/env python3
"""
mw_hammer.py — Milky Way Hammer projection plot

Plots one or more populations of sources over a full-sky background image
(e.g. a Gaia all-sky map) using the Hammer equal-area projection centred on
the Galactic centre.

Usage
-----
  python mw_hammer.py --coords lpts.txt \
      --subpop1 binaries.txt --subpop1-color green --subpop1-label "Binaries" \
      --subpop2 gcrts.txt    --subpop2-color purple --subpop2-label "GCRTs" \
      --background gaia_mw.png \
      --output lpt_skymap.pdf --dpi 300

Coordinate files
----------------
Plain text, one source per line, two whitespace-separated columns:
    <galactic longitude l, deg>  <galactic latitude b, deg>

Coordinates can also be supplied inline:
    --coords "332.46,-2.60 22.15,-2.06 24.55,-1.06"
using space-separated l,b pairs.
"""

import argparse
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")          # non-interactive backend; switched later if showing
import matplotlib.pyplot as plt
from pathlib import Path

try:
    from PIL import Image
    HAS_PIL = True
except ImportError:
    HAS_PIL = False


# ---------------------------------------------------------------------------
# Projection helpers
# ---------------------------------------------------------------------------

def galactic_to_hammer(l, b):
    """Convert galactic (l, b) in degrees to Hammer projection (x, y).

    The Galactic centre (l = 0°) is placed at the plot centre.
    l increases to the *left* (east Galactic direction convention).
    """
    l_rad = np.radians(np.asarray(l, dtype=float))
    b_rad = np.radians(np.asarray(b, dtype=float))

    # Remap so l = 0 → centred; l ∈ (0, 180] → negative x; l ∈ (180, 360) → positive x
    l_centred = np.where(l_rad <= np.pi, -l_rad, 2 * np.pi - l_rad)

    denom = np.sqrt(1 + np.cos(b_rad) * np.cos(l_centred / 2))
    x = 2 * np.sqrt(2) * np.cos(b_rad) * np.sin(l_centred / 2) / denom
    y = np.sqrt(2) * np.sin(b_rad) / denom
    return x, y


def _grid_lines():
    """Generate (x, y) arrays for a 30-degree graticule."""
    xs, ys = [], []
    # Meridians
    for l in range(0, 360, 30):
        b_arr = np.linspace(-90, 90, 200)
        x, y = galactic_to_hammer(np.full_like(b_arr, l), b_arr)
        xs.append(x); ys.append(y)
    # Parallels
    for b in range(-60, 90, 30):
        l_arr = np.linspace(0, 360, 400)
        x, y = galactic_to_hammer(l_arr, np.full_like(l_arr, b))
        xs.append(x); ys.append(y)
    return xs, ys


# ---------------------------------------------------------------------------
# Core plot function
# ---------------------------------------------------------------------------

def plot_hammer_projection(
    coordinates=None,
    background_image=None,
    figsize=(12, 6),
    # Main population
    point_size=50, point_color="red", point_alpha=0.8, point_label="Sources",
    # Sub-population 1
    subpop1_coords=None, subpop1_size=50, subpop1_color="blue",
    subpop1_alpha=0.7, subpop1_label="Subpop 1",
    # Sub-population 2
    subpop2_coords=None, subpop2_size=50, subpop2_color="green",
    subpop2_alpha=0.7, subpop2_label="Subpop 2",
    # Comparison / highlight point
    comparison_coord=None, comparison_size=120,
    comparison_color="yellow", comparison_alpha=0.9, comparison_label="Comparison",
    # Grid
    show_grid=True, grid_alpha=0.3, grid_color="white",
    # Output
    save_file=None, dpi=150, show=True,
):
    """Create a Hammer-projection all-sky map of Galactic coordinates.

    Parameters
    ----------
    coordinates : array-like of (l, b) pairs or None
        Main population.  Defaults to canonical test points when *None*.
    background_image : str or Path, optional
        Path to a PNG/FITS image that fills the projection oval.
    figsize, dpi : figure dimensions and resolution.
    point_* : styling for the main population scatter.
    subpop1_* / subpop2_* : optional second / third population.
    comparison_coord : (l, b) tuple, optional
        Single highlighted source (plotted as a star marker).
    show_grid : bool
        Draw the 30° graticule.
    save_file : str or Path, optional
        Write the figure to this path.
    show : bool
        Call ``plt.show()`` (useful when running interactively).

    Returns
    -------
    fig, ax : matplotlib Figure and Axes
    """
    # Defaults for demo -------------------------------------------------------
    if coordinates is None:
        coordinates = [(0, 0), (180, 0), (90, 0), (270, 0), (0, 90), (0, -90)]
        print("No coordinates supplied — showing demo points.")

    def _to_array(coords):
        a = np.array(coords, dtype=float)
        return a.reshape(-1, 2) if a.ndim == 1 else a

    coords_arr = _to_array(coordinates) if len(coordinates) else None
    sub1_arr   = _to_array(subpop1_coords) if subpop1_coords else None
    sub2_arr   = _to_array(subpop2_coords) if subpop2_coords else None

    # Figure ------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=figsize, facecolor="black", dpi=dpi)
    ax.set_facecolor("black")

    x_lim, y_lim = 2 * np.sqrt(2), np.sqrt(2)
    ax.set_xlim(-x_lim, x_lim)
    ax.set_ylim(-y_lim, y_lim)

    # Background image --------------------------------------------------------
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

    # Grid --------------------------------------------------------------------
    if show_grid:
        gx, gy = _grid_lines()
        for xg, yg in zip(gx, gy):
            ax.plot(xg, yg, color=grid_color, alpha=grid_alpha,
                    linewidth=0.5, zorder=1)

    # Main population ---------------------------------------------------------
    if coords_arr is not None:
        x, y = galactic_to_hammer(coords_arr[:, 0], coords_arr[:, 1])
        ax.scatter(x, y, s=point_size, c=point_color, alpha=point_alpha,
                   edgecolors="white", linewidth=0.5, zorder=10, label=point_label)

    # Sub-population 1 --------------------------------------------------------
    if sub1_arr is not None:
        x, y = galactic_to_hammer(sub1_arr[:, 0], sub1_arr[:, 1])
        ax.scatter(x, y, s=subpop1_size, c=subpop1_color, alpha=subpop1_alpha,
                   edgecolors="white", linewidth=0.5, zorder=10, label=subpop1_label)

    # Sub-population 2 --------------------------------------------------------
    if sub2_arr is not None:
        x, y = galactic_to_hammer(sub2_arr[:, 0], sub2_arr[:, 1])
        ax.scatter(x, y, s=subpop2_size, c=subpop2_color, alpha=subpop2_alpha,
                   edgecolors="white", linewidth=0.5, zorder=10, label=subpop2_label)

    # Comparison point --------------------------------------------------------
    if comparison_coord is not None:
        xc, yc = galactic_to_hammer([comparison_coord[0]], [comparison_coord[1]])
        ax.scatter(xc, yc, s=comparison_size, c=comparison_color,
                   alpha=comparison_alpha, edgecolors="black", linewidth=1.5,
                   zorder=20, marker="*", label=comparison_label)
        circle = plt.Circle((xc[0], yc[0]), 0.1, fill=False,
                             color=comparison_color, linewidth=1,
                             alpha=0.6, zorder=20)
        ax.add_patch(circle)

    # Graticule labels --------------------------------------------------------
    if show_grid:
        for l in range(0, 360, 60):
            xl, yl = galactic_to_hammer([l], [0])
            ax.text(xl[0], yl[0] - 0.15, f"{l}°",
                    ha="center", va="top", color="white", fontsize=10)
        for b in [-60, -30, 30, 60]:
            xl, yl = galactic_to_hammer([90], [b])
            ax.text(xl[0] + 0.1, yl[0], f"{b:+d}°",
                    ha="left", va="center", color="white", fontsize=10)

    # Axes cosmetics ----------------------------------------------------------
    ax.set_xticks([]); ax.set_yticks([])
    ax.text(0, -y_lim - 0.2, "Galactic Longitude",
            ha="center", va="top", color="white", fontsize=16)
    ax.text(-x_lim - 0.3, 0, "Galactic Latitude",
            ha="center", va="center", color="white", fontsize=16, rotation=90)
    ax.set_aspect("equal")

    # Legend ------------------------------------------------------------------
    handles, labels = ax.get_legend_handles_labels()
    if handles:
        ax.legend(handles, labels, loc="upper right",
                  bbox_to_anchor=(0.98, 0.98), frameon=True,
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
    """Load an (l, b) coordinate file — two whitespace-separated columns."""
    data = np.loadtxt(path)
    if data.ndim == 1:
        data = data.reshape(1, -1)
    if data.shape[1] < 2:
        raise ValueError(f"{path}: need at least two columns (l b)")
    return data[:, :2].tolist()


def _parse_inline_coords(text):
    """Parse inline coordinate string: space-separated 'l,b' pairs.

    Example: "332.46,-2.60 22.15,-2.06"
    """
    pairs = []
    for tok in text.strip().split():
        parts = tok.split(",")
        if len(parts) != 2:
            raise ValueError(f"Cannot parse coordinate token: {tok!r}")
        pairs.append((float(parts[0]), float(parts[1])))
    return pairs


def _load_coords(arg):
    """Accept either a file path or an inline string of 'l,b' pairs."""
    if arg is None:
        return None
    p = Path(arg)
    if p.exists():
        return _parse_coord_file(p)
    # Try inline format
    return _parse_inline_coords(arg)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _build_parser():
    p = argparse.ArgumentParser(
        prog="mw_hammer.py",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    # Populations
    pop = p.add_argument_group("Populations")
    pop.add_argument("--coords",    metavar="FILE_OR_PAIRS",
                     help="Main population: coordinate file or inline 'l,b' pairs")
    pop.add_argument("--coords-color",  default="red",   metavar="COLOR")
    pop.add_argument("--coords-size",   default=50,  type=float, metavar="PT")
    pop.add_argument("--coords-alpha",  default=0.8, type=float, metavar="0-1")
    pop.add_argument("--coords-label",  default="Sources", metavar="LABEL")

    pop.add_argument("--subpop1",   metavar="FILE_OR_PAIRS",
                     help="Sub-population 1 coordinate file or inline pairs")
    pop.add_argument("--subpop1-color",  default="blue",  metavar="COLOR")
    pop.add_argument("--subpop1-size",   default=50,  type=float, metavar="PT")
    pop.add_argument("--subpop1-alpha",  default=0.7, type=float, metavar="0-1")
    pop.add_argument("--subpop1-label",  default="Subpop 1", metavar="LABEL")

    pop.add_argument("--subpop2",   metavar="FILE_OR_PAIRS",
                     help="Sub-population 2 coordinate file or inline pairs")
    pop.add_argument("--subpop2-color",  default="green", metavar="COLOR")
    pop.add_argument("--subpop2-size",   default=50,  type=float, metavar="PT")
    pop.add_argument("--subpop2-alpha",  default=0.7, type=float, metavar="0-1")
    pop.add_argument("--subpop2-label",  default="Subpop 2", metavar="LABEL")

    pop.add_argument("--comparison",  metavar="l,b",
                     help="Single highlight point as 'l,b' e.g. '340.99,-11.15'")
    pop.add_argument("--comparison-color",  default="yellow", metavar="COLOR")
    pop.add_argument("--comparison-size",   default=120, type=float, metavar="PT")
    pop.add_argument("--comparison-alpha",  default=0.9, type=float, metavar="0-1")
    pop.add_argument("--comparison-label",  default="Comparison", metavar="LABEL")

    # Style
    style = p.add_argument_group("Style")
    style.add_argument("--background", metavar="IMAGE",
                       help="Path to a PNG all-sky background image")
    style.add_argument("--no-grid", action="store_true",
                       help="Hide the 30° graticule")
    style.add_argument("--grid-color",  default="white", metavar="COLOR")
    style.add_argument("--grid-alpha",  default=0.3, type=float, metavar="0-1")
    style.add_argument("--figsize",     default="12,6", metavar="W,H",
                       help="Figure size in inches (default: 12,6)")

    # Output
    out = p.add_argument_group("Output")
    out.add_argument("--output", "-o", metavar="FILE",
                     help="Save figure to this path (pdf/png/svg/…)")
    out.add_argument("--dpi", default=150, type=int,
                     help="Resolution (default: 150)")
    out.add_argument("--show", action="store_true",
                     help="Display the figure interactively")

    return p


def main(argv=None):
    parser = _build_parser()
    args = parser.parse_args(argv)

    # Parse figsize
    try:
        fw, fh = [float(v) for v in args.figsize.split(",")]
    except Exception:
        parser.error("--figsize must be two comma-separated numbers, e.g. 12,6")

    # Parse comparison coord
    comp = None
    if args.comparison:
        parts = args.comparison.split(",")
        if len(parts) != 2:
            parser.error("--comparison must be 'l,b', e.g. '340.99,-11.15'")
        comp = (float(parts[0]), float(parts[1]))

    # Switch to interactive backend only when --show is requested
    if args.show:
        matplotlib.use("TkAgg")

    plot_hammer_projection(
        coordinates=_load_coords(args.coords),
        background_image=args.background,
        figsize=(fw, fh),
        point_color=args.coords_color,
        point_size=args.coords_size,
        point_alpha=args.coords_alpha,
        point_label=args.coords_label,
        subpop1_coords=_load_coords(args.subpop1),
        subpop1_color=args.subpop1_color,
        subpop1_size=args.subpop1_size,
        subpop1_alpha=args.subpop1_alpha,
        subpop1_label=args.subpop1_label,
        subpop2_coords=_load_coords(args.subpop2),
        subpop2_color=args.subpop2_color,
        subpop2_size=args.subpop2_size,
        subpop2_alpha=args.subpop2_alpha,
        subpop2_label=args.subpop2_label,
        comparison_coord=comp,
        comparison_color=args.comparison_color,
        comparison_size=args.comparison_size,
        comparison_alpha=args.comparison_alpha,
        comparison_label=args.comparison_label,
        show_grid=not args.no_grid,
        grid_color=args.grid_color,
        grid_alpha=args.grid_alpha,
        save_file=args.output,
        dpi=args.dpi,
        show=args.show,
    )


if __name__ == "__main__":
    main()
