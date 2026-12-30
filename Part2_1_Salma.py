# Part 2.1 - Salma: system topology and demand
#
# Same steps as Part2_1_Salma.ipynb, as a normal Python script.
# Run it in Spyder with F5 (or: python Part2_1_Salma.py).
#
# Input : dispatch_default.csv (Part 1), line_parameters.csv (Zeynep, lines.py)
# Output: buses.csv, gens_h524.csv, loads_h524.csv, gens_h8620.csv,
#         loads_h8620.csv, single_line_diagram_max.png, single_line_diagram_min.png

import os

import pandas as pd
import matplotlib.pyplot as plt

import topology as top
from constants_part2 import BUS_NAMES, POWER_FACTOR, DEMAND_SHARE, V_KV, S_BASE_MVA

# work in the folder of this script, so the CSV files are always found
os.chdir(os.path.dirname(os.path.abspath(__file__)))
pd.set_option("display.width", 120)

# ---------------------------------------------------------------
# Step 0 - Settings
# ---------------------------------------------------------------
print("Voltage level:", V_KV, "kV  |  Base power:", S_BASE_MVA, "MVA")
print("Buses:", BUS_NAMES)
print("Power factor of the loads:", POWER_FACTOR, " |  Demand share:", DEMAND_SHARE)


# ---------------------------------------------------------------
# Step 1 - Selection of the four critical hours
# ---------------------------------------------------------------
df, demand = top.load_part1_results()  # hourly dispatch of Part 1

hours = {
    "max": top.select_hour(df, demand, "max"),  # h524
    "min": top.select_hour(df, demand, "min"),  # h8620
    "high_renewables_curtailment": 40,          # h40
    "high_gas_dependency": 6106,                # h6106
}

print("\nStep 1 - Chosen hours")
for case, h in hours.items():
    t_utc = pd.Timestamp("2025-01-01") + pd.Timedelta(hours=h)
    print(
        f"  {case}: hour {h}, "
        f"{t_utc:%d %b %H:%M} UTC, "
        f"demand {demand[h] / 1000:.1f} MW"
    )

print("\nStep 1 - Chosen hours")
for case, h in hours.items():
    t_utc = pd.Timestamp("2025-01-01") + pd.Timedelta(hours=h)
    print(f"  {case}: hour {h}, {t_utc:%d %b %H:%M} UTC, demand {demand[h] / 1000:.1f} MW")

# Generation of each technology in those hours (MW)
snaps = {case: top.snapshot_mw(df, demand, h) for case, h in hours.items()}
print("\nGeneration per technology (MW)")
print(pd.DataFrame(snaps).round(1))

# ---------------------------------------------------------------
# Step 2 - Buses, generation and demand per bus
# ---------------------------------------------------------------
buses = top.define_buses()
print("\nStep 2 - Buses")
print(buses)

results = {}
for case, snap in snaps.items():
    gens, loads = top.split_generation_and_demand(snap, buses)
    results[case] = (gens, loads)
    print(f"\n=== {case} demand, hour {snap['hour']} ===")
    print(gens.round(1))
    print(loads.round(1))

# Check: total generation = total demand
print("\nPower balance (MW)")
print(pd.DataFrame({case: top.power_balance(g, l) for case, (g, l) in results.items()}).round(2))

# Save the tables for Persons 2 and 3
buses.to_csv("buses.csv", index=False)
for case, (gens, loads) in results.items():
    h = hours[case]
    gens.to_csv(f"gens_h{h}.csv", index=False)
    loads.to_csv(f"loads_h{h}.csv", index=False)
    print(f"saved gens_h{h}.csv and loads_h{h}.csv")

# ---------------------------------------------------------------
# Step 3 - Single-line diagram (with Zeynep's lines)
# ---------------------------------------------------------------
lines = top.load_lines()
print("\nStep 3 - Lines")
print(lines[["line", "from_bus", "to_bus", "length_km", "line_type", "conductor"]])


for case in hours:
    gens, loads = results[case]
    h = hours[case]

    top.plot_single_line(
        buses,
        lines,
        gens,
        loads,
        save_path=f"single_line_diagram_h{h}.png"
    )

    print(f"saved single_line_diagram_h{h}.png")

plt.show()
