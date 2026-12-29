# PERSON 1: system topology and demand (steps 1, 2, 3)
#
# Output for the others:
#   buses  -> DataFrame [bus, name, has_gen, has_load]           (to Persons 2 and 3)
#   gens   -> DataFrame [bus_name, tech, p_mw]                   (to Person 3)
#   loads  -> DataFrame [bus_name, p_mw, q_mvar]                 (to Person 3)
# All powers in MW / MVAr, for the chosen hour.

import os

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from constants_part2 import BUS_NAMES, POWER_FACTOR, DEMAND_SHARE, PART1_FILE, SLACK_BUS


def load_part1_results(path=PART1_FILE):
    """Read the saved Part 1 dispatch (8760 h, kW).

    Returns (df, demand): df with the dispatch columns (nuclear, hydro, wind, solar,
    gas, battery_discharge, battery_charge, curtailment, ...) and demand as an array in kW.
    """
    df = pd.read_csv(path, index_col="hour")
    demand = df["demand"].to_numpy()
    return df, demand


def select_hour(df, demand, criterion="max") -> int:
    """Return the hour (0..8759) used for the load flow.

    criterion="max": hour of maximum demand (main case, teacher's choice).
    criterion="min": hour of minimum demand (second check).
    """
    if criterion == "max":
        return int(np.argmax(demand))
    if criterion == "min":
        return int(np.argmin(demand))
    raise ValueError("criterion must be 'max' or 'min'")


def snapshot_mw(df, demand, hour) -> dict:
    """Generation per technology and demand at `hour`, in MW (Part 1 data is in kW).

    Wind and solar are given as DELIVERED power: the curtailed energy of Part 1
    (surplus that could not be stored or used) is subtracted from them in
    proportion to their available power, so that generation = demand.
    """
    row = df.loc[hour] / 1000.0           # kW -> MW

    wind_av, solar_av = row["wind"], row["solar"]
    curtailed = row["curtailment"]
    variable = wind_av + solar_av
    # fraction of wind and solar that is really delivered (1.0 if nothing is curtailed)
    factor = (variable - curtailed) / variable if variable > 0 else 1.0
    factor = min(max(factor, 0.0), 1.0)

    return {
        "hour": int(hour),
        "demand": demand[hour] / 1000.0,
        "nuclear": row["nuclear"],
        "hydro": row["hydro"],
        "wind_available": wind_av,
        "solar_available": solar_av,
        "curtailed": curtailed,
        "wind": wind_av * factor,          # delivered
        "solar": solar_av * factor,        # delivered
        "battery_discharge": row["battery_discharge"],
        "battery_charge": row["battery_charge"],
        "gas": row["gas"],
    }


def define_buses() -> pd.DataFrame:
    """The 8 buses of the system.

    One bus per plant, wind split over two buses, one load-only bus;
    the buses in DEMAND_SHARE (load, solar and hydro) have demand.
    """
    has_load = set(DEMAND_SHARE)
    return pd.DataFrame({
        "bus": range(len(BUS_NAMES)),
        "name": BUS_NAMES,
        "has_gen": [name != "load" for name in BUS_NAMES],
        "has_load": [name in has_load for name in BUS_NAMES],
    })


def split_generation_and_demand(snap, buses, demand_share=DEMAND_SHARE,
                                power_factor=POWER_FACTOR):
    """Assign the hour's generation and demand to the buses.

    - Each plant on its own bus; wind split 50/50 between wind1 and wind2.
    - Storage: discharge -> generator at 'storage'; charge -> load at 'storage'.
    - Gas is the slack bus: its p_mw here is the Part 1 value, for reference only.
    - Demand split between the load buses with demand_share;
      reactive power Q = P * tan(acos(power factor)).
    - A plant at 0 MW stays as a generator with p_mw = 0.

    Returns (gens, loads) DataFrames.
    """
    gens = pd.DataFrame([
        ("nuclear", "nuclear", snap["nuclear"]),
        ("hydro", "hydro", snap["hydro"]),
        ("wind1", "wind", snap["wind"] / 2),
        ("wind2", "wind", snap["wind"] / 2),
        ("solar", "solar", snap["solar"]),
        ("storage", "storage", snap["battery_discharge"]),
        (SLACK_BUS, "gas", snap["gas"]),
    ], columns=["bus_name", "tech", "p_mw"])

    tan_phi = np.tan(np.arccos(power_factor))
    rows = []
    for bus_name, share in demand_share.items():
        p = snap["demand"] * share
        rows.append((bus_name, p, p * tan_phi))
    if snap["battery_charge"] > 0:                 # charging battery = a load, Q = 0
        rows.append(("storage", snap["battery_charge"], 0.0))
    loads = pd.DataFrame(rows, columns=["bus_name", "p_mw", "q_mvar"])

    return gens, loads


def power_balance(gens, loads) -> dict:
    """Check: total generation - total load should be about 0 MW (before losses)."""
    p_gen = gens["p_mw"].sum()
    p_load = loads["p_mw"].sum()
    return {"generation_MW": p_gen, "load_MW": p_load, "difference_MW": p_gen - p_load}


# Line table of Person 2 (lines.py), saved at the root of the repository
# (works with the file in the same folder or in the folder above)
_HERE = os.path.dirname(os.path.abspath(__file__))
LINES_FILE = next((p for p in (os.path.join(_HERE, "line_parameters.csv"),
                               os.path.join(_HERE, "..", "line_parameters.csv"))
                   if os.path.exists(p)), os.path.join(_HERE, "line_parameters.csv"))


def load_lines(path=LINES_FILE) -> pd.DataFrame:
    """Person 2's line table (line_parameters.csv): line, from_bus, to_bus,
    length_km, line_type, conductor and the electrical parameters."""
    return pd.read_csv(path)


# Drawing positions of the buses (only for the diagram): the 8 buses form a
# ring, drawn in the order of the lines L1..L8
RING_ORDER = ["nuclear", "hydro", "wind1", "wind2", "solar", "gas", "storage", "load"]
BUS_XY = {
    "nuclear": (0.0, 3.2), "hydro": (2.0, 3.2), "wind1": (4.0, 3.2), "wind2": (6.0, 3.2),
    "solar": (6.0, 0.0), "gas": (4.0, 0.0), "storage": (2.0, 0.0), "load": (0.0, 0.0),
}


def plot_single_line(buses, lines=None, gens=None, loads=None, save_path=None):
    """Single-line diagram (question 1).

    Buses as thick bars. Generators (circle with G) above the top row and below the
    bottom row; loads as arrows. `lines` is Person 2's table; each line is labelled
    with its name, length and type. With `gens` and `loads`, the MW of the chosen
    hour are written next to each generator and load.
    """
    fig, ax = plt.subplots(figsize=(6.3, 4.6))
    top = {n for n, (x, y) in BUS_XY.items() if y > 1}

    if lines is not None:
        for _, ln in lines.iterrows():
            (x1, y1), (x2, y2) = BUS_XY[ln["from_bus"]], BUS_XY[ln["to_bus"]]
            if x1 == x2:                  # side lines start at the outer end of the bar
                x1 = x2 = x1 + (-0.3 if x1 < 3 else 0.3)
            ax.plot([x1, x2], [y1, y2], color="0.35", lw=1.2, zorder=1)
            label = f"{ln['line']}: {ln['length_km']:.0f} km"
            if isinstance(ln.get("line_type"), str) and ln["line_type"] not in ("", "tbd"):
                label += f"\n{ln['line_type']}"
                if isinstance(ln.get("conductor"), str):
                    label += f"\n{ln['conductor']}"
            vertical = x1 == x2
            inner = -0.1 if y1 > 1 else 0.1           # label inside the ring
            if vertical:
                ax.text(x1 + (0.1 if x1 < 3 else -0.1), (y1 + y2) / 2, label,
                        ha="left" if x1 < 3 else "right", va="center", fontsize=9)
            else:
                ax.text((x1 + x2) / 2, y1 + inner, label, ha="center",
                        va="top" if inner < 0 else "bottom", fontsize=9)

    p_gen = gens.groupby("bus_name")["p_mw"].sum() if gens is not None else None
    p_load = loads.groupby("bus_name")["p_mw"].sum() if loads is not None else None
    for _, b in buses.iterrows():
        name = b["name"]
        x, y = BUS_XY[name]
        ax.plot([x - 0.4, x + 0.4], [y, y], color="black", lw=4, zorder=2)
        up = name in top
        d = 1 if up else -1
        ax.text(x, y + 1.0 * d, name, ha="center", va="bottom" if up else "top",
                fontsize=9, fontweight="bold")      # bus name outside the ring
        if b["has_gen"]:                       # generator on the outer side
            gx = x - 0.2 if b["has_load"] else x
            ax.plot([gx, gx], [y, y + 0.3 * d], color="black", lw=1)
            ax.add_patch(plt.Circle((gx, y + 0.42 * d), 0.12, fill=False, lw=1))
            ax.text(gx, y + 0.42 * d, "G", ha="center", va="center", fontsize=8)
            if p_gen is not None:
                tag = "slack" if name == SLACK_BUS else f"{p_gen.get(name, 0):.0f} MW"
                ax.text(gx, y + 0.62 * d, tag, ha="center",
                        va="bottom" if up else "top", fontsize=8)
        if b["has_load"]:                      # load arrow on the outer side
            lx = x + 0.2 if b["has_gen"] else x
            ax.annotate("", xy=(lx, y + 0.45 * d), xytext=(lx, y),
                        arrowprops=dict(arrowstyle="-|>", lw=1, color="black"))
            if p_load is not None:
                ax.text(lx + 0.05, y + 0.62 * d, f"{p_load.get(name, 0):.0f} MW",
                        ha="left" if b["has_gen"] else "center",
                        va="bottom" if up else "top", fontsize=8)

    ax.set_xlim(-1.3, 7.3)
    ax.set_ylim(-1.4, 4.6)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.tight_layout()
    if save_path:
        fig.savefig(save_path, dpi=300, bbox_inches="tight")
    return fig

