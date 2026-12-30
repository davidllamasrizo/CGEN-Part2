# This file handles per-unit conversions, builds the load-flow case, and runs the load-flow.
#
# Input : buses.csv, gens_h524.csv, loads_h524.csv  (from topology.py)
#         line_parameters.csv                        (from lines.py)
# Output: pu_gens_h524.csv, pu_loads_h524.csv, pu_lines.csv  (p.u. tables, question 5)
#         results_bus_h524.csv, results_line_h524.csv        (load-flow results)

import os
import numpy as np
import pandas as pd
import pandapower as pp

from constants_part2 import (
    S_BASE_MVA, V_KV, F_HZ, Z_BASE_OHM, I_BASE_KA,
    V_MIN_PU, V_MAX_PU, SLACK_BUS, GEN_VM_PU,
)

# Work in the folder of this script, so the CSV input files are always found
os.chdir(os.path.dirname(os.path.abspath(__file__)))
pd.set_option("display.width", 140)
pd.set_option("display.max_columns", None)


# ---------------------------------------------------------------
# Step 7 - Per-unit conversions
# ---------------------------------------------------------------
def to_per_unit(gens, loads, line_params, s_base=S_BASE_MVA):
    """Convert generation, demand and line parameters to per unit.

    Inputs
    ------
    gens        : DataFrame [bus_name, tech, p_mw]                  (topology.py, gens_h{hour}.csv)
    loads       : DataFrame [bus_name, p_mw, q_mvar]                (topology.py, loads_h{hour}.csv)
    line_params : DataFrame with R_pu, X_pu, B_pu, I_max_pu columns (lines.py, line_parameters.csv)
    s_base      : base power in MVA (default S_BASE_MVA)

    Returns
    -------
    pu_gens  : DataFrame [bus_name, tech, p_pu]
    pu_loads : DataFrame [bus_name, p_pu, q_pu]
    pu_lines : DataFrame [line, from_bus, to_bus, line_type, length_km,
                          R_pu, X_pu, B_pu, I_max_pu]

    Generators and loads: p_pu = p_mw / s_base, q_pu = q_mvar / s_base.
    Note lines.py already computes R_pu, X_pu, B_pu and I_max_pu in
    line_parameters.csv, so we just take those values from that file.
    """
    pu_gens = pd.DataFrame({
        "bus_name": gens["bus_name"],
        "tech": gens["tech"],
        "p_pu": gens["p_mw"] / s_base,
    })
    pu_loads = pd.DataFrame({
        "bus_name": loads["bus_name"],
        "p_pu": loads["p_mw"] / s_base,
        "q_pu": loads["q_mvar"] / s_base,
    })
    pu_lines = line_params[[
        "line", "from_bus", "to_bus", "line_type", "length_km",
        "R_pu", "X_pu", "B_pu", "I_max_pu",
    ]].copy()
    return pu_gens, pu_loads, pu_lines


# ---------------------------------------------------------------
# Step 8 - Build the pandapower load-flow case
# ---------------------------------------------------------------
def build_case(buses, gens, loads, line_params, v_kv=V_KV, s_base=S_BASE_MVA):
    """Build the pandapower network.

    Inputs
    ------
    buses       : DataFrame [bus, name, has_gen, has_load]           (topology.py, buses.csv)
    gens        : DataFrame [bus_name, tech, p_mw]                   (topology.py, gens_h{hour}.csv)
    loads       : DataFrame [bus_name, p_mw, q_mvar]                 (topology.py, loads_h{hour}.csv)
    line_params : DataFrame [line, from_bus, to_bus, R_ohm, X_ohm,
                             B_S, max_i_ka, ...]                     (lines.py, line_parameters.csv)
    v_kv        : rated voltage of every bus in kV (default V_KV)
    s_base      : base power in MVA (default S_BASE_MVA)

    Returns
    -------
    net     : unsolved pandapower network (call pp.runpp to solve)
    bus_idx : dict mapping bus name -> pandapower bus index

    Slack = gas (ext_grid). The other six generators are PV buses at vm_pu = GEN_VM_PU
    (use `create_gen`, not `create_sgen`: we want the generators to hold voltage and provide
    reactive power, otherwise the slack would have to supply all of Q).

    The line parameters from lines.py are already standardized; length_km is already multiplied
    by the line length, and for double lines R is already halved and I_max doubled.
    To avoid double-counting, we pass length_km = 1.0 and parallel = 1 for all line types.
    """
    net = pp.create_empty_network(sn_mva = s_base, f_hz = F_HZ)

    # Create the buses
    bus_idx = {}
    for _, row in buses.iterrows():
        bus_idx[row["name"]] = pp.create_bus(net, name = row["name"], vn_kv = v_kv)

    # Create the slack bus as an external grid
    pp.create_ext_grid(net, bus_idx[SLACK_BUS], vm_pu = GEN_VM_PU, name = "gas_slack")

    # Create the generators
    for _, row in gens.iterrows():
        if row["bus_name"] == SLACK_BUS:
            continue                                     # gas is the ext_grid above
        pp.create_gen(
            net,
            bus = bus_idx[row["bus_name"]],
            p_mw = row["p_mw"],
            vm_pu = GEN_VM_PU,
            name = f"{row['tech']}_{row['bus_name']}",
        )

    # Create the loads
    for _, row in loads.iterrows():
        pp.create_load(net, bus_idx[row["bus_name"]], row["p_mw"], row["q_mvar"],
                       name = f"load_{row['bus_name']}")

    # Create the lines
    for _, row in line_params.iterrows():
        # B_S is already the whole-line susceptance (S); convert back to nF for medium model
        c_nf_km = row["B_S"] / (2 * np.pi * F_HZ) * 1e9     # 0 for short model lines
        pp.create_line_from_parameters(
            net,
            from_bus = bus_idx[row["from_bus"]],
            to_bus   = bus_idx[row["to_bus"]],
            length_km = 1.0,                # lines.py already multiplied by length,
                                            # so feed the values as "per 1 km"
            r_ohm_per_km = row["R_ohm"],    # whole-line ohm (R already halved for doubles)
            x_ohm_per_km = row["X_ohm"],    # whole-line ohm
            c_nf_per_km  = c_nf_km,         # whole-line nF (0 for short lines)
            max_i_ka = row["max_i_ka"],     # already doubled for double lines
            parallel = 1,                   # NOT 2 for doubles: parallel = 2 would
                                            # halve R and X again (double-counting)
            name = row["line"],
        )

    return net, bus_idx


# ---------------------------------------------------------------
# Step 9 - Run the load flow and save results
# ---------------------------------------------------------------
def run_loadflow(net):
    """Run the Newton-Raphson load flow and return (results_bus, results_line).

    Inputs
    ------
    net : pandapower network built by build_case (not yet solved)

    Returns
    -------
    results_bus  : DataFrame [bus, name, vm_pu, va_degree]
    results_line : DataFrame [line, from_bus, to_bus, p_from_mw, q_from_mvar,
                              p_to_mw, q_to_mvar, i_from_ka, i_to_ka,
                              loading_percent, pl_mw, ql_mvar]

    Solves `net` in place (pp.runpp, Newton-Raphson, numba=False)
    and prints a one-line power balance and sanity check flags:
    any bus outside [V_MIN_PU, V_MAX_PU] and any line above 100% loading.
    Those prints are not the formal checks of step 10; they only flag an
    obviously broken case before Person 4 inherits it.
    """
    pp.runpp(net, numba = False)

    # Get the bus results as a DataFrame
    results_bus = pd.DataFrame({
        "bus": net.bus.index,
        "name": net.bus["name"].values,
        "vm_pu": net.res_bus["vm_pu"].values,
        "va_degree": net.res_bus["va_degree"].values,
    })

    # Get the line results as a DataFrame
    bus_name = dict(zip(net.bus.index, net.bus["name"]))
    results_line = pd.DataFrame({
        "line": net.line["name"].values,
        "from_bus": [bus_name[b] for b in net.line["from_bus"]],
        "to_bus":   [bus_name[b] for b in net.line["to_bus"]],
        "p_from_mw":   net.res_line["p_from_mw"].values,
        "q_from_mvar": net.res_line["q_from_mvar"].values,
        "p_to_mw":     net.res_line["p_to_mw"].values,
        "q_to_mvar":   net.res_line["q_to_mvar"].values,
        "i_from_ka":   net.res_line["i_from_ka"].values,
        "i_to_ka":     net.res_line["i_to_ka"].values,
        "loading_percent": net.res_line["loading_percent"].values,
        "pl_mw":  net.res_line["pl_mw"].values,
        "ql_mvar": net.res_line["ql_mvar"].values,
    })

    # Print a one-line power balance and sanity check flags
    p_gen = net.res_gen["p_mw"].sum() + net.res_ext_grid["p_mw"].sum()
    p_load = net.res_load["p_mw"].sum()
    p_loss = results_line["pl_mw"].sum()
    print(f"\nPower balance: gen {p_gen:.2f} MW - load {p_load:.2f} MW"
          f" - losses {p_loss:.2f} MW = {p_gen - p_load - p_loss:.3f} MW (approx 0)")
    print(f"Gas slack covers {net.res_ext_grid['p_mw'].sum():.2f} MW"
          f" (expected close to total losses)")

    # Check if any bus voltages are outside the allowed range
    v_bad = results_bus[(results_bus["vm_pu"] < V_MIN_PU)
                        | (results_bus["vm_pu"] > V_MAX_PU)]
    if v_bad.empty:
        print(f"All bus voltages inside [{V_MIN_PU}, {V_MAX_PU}] p.u.")
    else:
        print(f"WARNING - buses outside [{V_MIN_PU}, {V_MAX_PU}] p.u.:")
        print(v_bad[["name", "vm_pu"]].to_string(index=False))

    # Check if any line loading exceeds 100%
    i_bad = results_line[results_line["loading_percent"] > 100.0]
    if i_bad.empty:
        print("All lines below 100% loading.")
    else:
        print("WARNING - lines above 100% loading (ask Person 2 for a bigger conductor):")
        print(i_bad[["line", "loading_percent"]].to_string(index=False))

    return results_bus, results_line


# ---------------------------------------------------------------
# Save outputs for Person 4 and the report
# ---------------------------------------------------------------
def save_outputs(pu_gens, pu_loads, pu_lines, results_bus, results_line, hour):
    """Write the five CSV files handed to Person 4 and used in the report.

    Inputs
    ------
    pu_gens      : DataFrame [bus_name, tech, p_pu]                  (from to_per_unit)
    pu_loads     : DataFrame [bus_name, p_pu, q_pu]                  (from to_per_unit)
    pu_lines     : DataFrame [line, from_bus, to_bus, line_type,
                              length_km, R_pu, X_pu, B_pu, I_max_pu] (from to_per_unit)
    results_bus  : DataFrame [bus, name, vm_pu, va_degree]           (from run_loadflow)
    results_line : DataFrame [line, from_bus, to_bus, p_from_mw, ...] (from run_loadflow)
    hour         : int, used in the file names (e.g. 524 -> pu_gens_h524.csv)

    Outputs (written to the folder of this script)
    ----------------------------------------------
    - pu_gens_h{hour}.csv       : question 5, generation in p.u.
    - pu_loads_h{hour}.csv      : question 5, demand in p.u.
    - pu_lines.csv              : question 5, line parameters in p.u.
    - results_bus_h{hour}.csv   : step 9 output, voltages and angles
    - results_line_h{hour}.csv  : step 9 output, line flows, currents, losses
    """
    pu_gens.to_csv(f"pu_gens_h{hour}.csv", index=False)
    pu_loads.to_csv(f"pu_loads_h{hour}.csv", index=False)
    pu_lines.to_csv("pu_lines.csv", index=False)
    results_bus.to_csv(f"results_bus_h{hour}.csv", index=False)
    results_line.to_csv(f"results_line_h{hour}.csv", index=False)
    for name in (f"pu_gens_h{hour}.csv", f"pu_loads_h{hour}.csv", "pu_lines.csv",
                 f"results_bus_h{hour}.csv", f"results_line_h{hour}.csv"):
        print(f"saved {name}")


# ---------------------------------------------------------------
# Driver: read inputs and run the whole thing
# ---------------------------------------------------------------

# ---------------------------------------------------------------
# Driver: run the load-flow for the four critical hours
# ---------------------------------------------------------------
if __name__ == "__main__":

    HOURS = [524, 8620, 40, 6106]

    print("Voltage level:", V_KV, "kV  |  Base power:", S_BASE_MVA, "MVA")
    print(f"Z_base = {Z_BASE_OHM:.1f} ohm  |  I_base = {I_BASE_KA:.4f} kA")

    # Common network data
    buses = pd.read_csv("buses.csv")
    line_params = pd.read_csv("line_parameters.csv")

    for HOUR in HOURS:

        print("\n" + "=" * 60)
        print(f"LOAD-FLOW FOR HOUR {HOUR}")
        print("=" * 60)

        # Read generation and demand for the selected hour
        gens = pd.read_csv(f"gens_h{HOUR}.csv")
        loads = pd.read_csv(f"loads_h{HOUR}.csv")

        # Step 7: Per-unit conversions
        pu_gens, pu_loads, pu_lines = to_per_unit(
            gens, loads, line_params
        )

        print(f"\nStep 7 - Per-unit tables for hour {HOUR}")
        print("\npu_gens:")
        print(pu_gens.round(4).to_string(index=False))

        print("\npu_loads:")
        print(pu_loads.round(4).to_string(index=False))

        # Step 8: Build the pandapower network
        net, bus_idx = build_case(
            buses, gens, loads, line_params
        )

        print(
            f"\nStep 8 - Network built for hour {HOUR} "
            f"({len(net.bus)} buses, {len(net.gen)} gens, "
            f"{len(net.load)} loads, {len(net.line)} lines)"
        )

        # Step 9: Run the load-flow
        results_bus, results_line = run_loadflow(net)

        print(f"\nStep 9 - Results for hour {HOUR}")
        print("\nresults_bus:")
        print(results_bus.round(4).to_string(index=False))

        print("\nresults_line:")
        print(results_line.round(3).to_string(index=False))

        # Save results with the hour in the filenames
        save_outputs(
            pu_gens,
            pu_loads,
            pu_lines,
            results_bus,
            results_line,
            HOUR
        )

