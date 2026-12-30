
# ============================================================
# CGEN PART 2 - PERSON 4
# STEP 10A: VOLTAGE LIMIT CHECK
# ============================================================

import pandas as pd

# Voltage limits (p.u.)
V_MIN = 0.95
V_MAX = 1.05


def check_voltages(results_bus):
    """
    Check whether bus voltages are within the permitted limits.

    Parameters
    ----------
    results_bus : pandas.DataFrame
        Bus results from the load flow.

    Returns
    -------
    pandas.DataFrame
        Voltage values, deviations and compliance status.
    """

    voltage_checks = results_bus[
        ["bus", "name", "vm_pu"]
    ].copy()

    voltage_checks["status"] = voltage_checks["vm_pu"].apply(
        lambda v: "OK" if V_MIN <= v <= V_MAX else "NOT OK"
    )

    voltage_checks["deviation_percent"] = (
        voltage_checks["vm_pu"] - 1.0
    ) * 100

    return voltage_checks


# ============================================================
# END OF STEP 10A
# ============================================================

# ============================================================
# STEP 10B: LINE CURRENT LIMIT CHECK
# ============================================================

def check_line_currents(results_line, line_params):
    """
    Check whether line currents are below the maximum
    admissible current of each conductor.
    """

    current_checks = results_line[
        ["line", "i_from_ka", "i_to_ka", "loading_percent"]
    ].copy()

    current_checks = current_checks.merge(
        line_params[["line", "max_i_ka"]],
        on="line",
        how="left"
    )

    # Use the highest current at either end of the line
    current_checks["max_current_ka"] = current_checks[
        ["i_from_ka", "i_to_ka"]
    ].max(axis=1)

    current_checks["status"] = current_checks.apply(
        lambda row: "OK"
        if pd.notna(row["max_i_ka"])
        and row["max_current_ka"] <= row["max_i_ka"]
        else "NOT OK",
        axis=1
    )

    return current_checks


# ============================================================
# END OF STEP 10B
# ============================================================


# ============================================================
# STEP 11: TRANSMISSION LOSSES AND EFFICIENCY
# ============================================================

def calculate_losses_and_efficiency(results_line, net):
    """
    Calculate total active power losses and transmission efficiency.
    """

    # Total active power losses in transmission lines
    total_losses_mw = results_line["pl_mw"].sum()

    # Generation from conventional generators
    generator_power_mw = net.res_gen["p_mw"].sum()

    # Generation supplied by the slack bus (gas)
    slack_power_mw = net.res_ext_grid["p_mw"].sum()

    # Total power supplied to the network
    total_generation_mw = generator_power_mw + slack_power_mw

    # Total active power consumed by loads
    total_load_mw = net.res_load["p_mw"].sum()

    # Transmission efficiency
    efficiency_percent = (
        total_load_mw / total_generation_mw
    ) * 100

    # Percentage of power lost
    losses_percent = (
        total_losses_mw / total_generation_mw
    ) * 100

    return {
        "generator_power_mw": generator_power_mw,
        "slack_power_mw": slack_power_mw,
        "total_generation_mw": total_generation_mw,
        "total_load_mw": total_load_mw,
        "total_losses_mw": total_losses_mw,
        "efficiency_percent": efficiency_percent,
        "losses_percent": losses_percent
    }


# ============================================================
# END OF STEP 11
# ============================================================


# ============================================================
# DRIVER: CHECK THE FOUR CRITICAL HOURS
# ============================================================

if __name__ == "__main__":

    from loadflow import build_case, run_loadflow

    HOURS = [524, 8620, 40, 6106]

    buses = pd.read_csv("buses.csv")
    line_params = pd.read_csv("line_parameters.csv")

    summary = []

    for hour in HOURS:

        print("\n" + "=" * 60)
        print(f"CHECKS FOR HOUR {hour}")
        print("=" * 60)

        gens = pd.read_csv(f"gens_h{hour}.csv")
        loads = pd.read_csv(f"loads_h{hour}.csv")

        # Rebuild and solve the network for this hour
        net, bus_idx = build_case(
            buses, gens, loads, line_params
        )

        results_bus, results_line = run_loadflow(net)

        # Step 10A - Voltage checks
        voltage_checks = check_voltages(results_bus)
        voltage_checks.to_csv(
            f"voltage_checks_h{hour}.csv",
            index=False
        )

        # Step 10B - Line current checks
        current_checks = check_line_currents(
            results_line, line_params
        )
        current_checks.to_csv(
            f"current_checks_h{hour}.csv",
            index=False
        )

        # Step 11 - Losses and efficiency
        losses = calculate_losses_and_efficiency(
            results_line, net
        )

        # Summary for comparison
        summary.append({
            "hour": hour,
            "min_voltage_pu": results_bus["vm_pu"].min(),
            "max_voltage_pu": results_bus["vm_pu"].max(),
            "voltage_violations": (
                voltage_checks["status"] == "NOT OK"
            ).sum(),
            "max_line_loading_percent": (
                results_line["loading_percent"].max()
            ),
            "line_current_violations": (
                current_checks["status"] == "NOT OK"
            ).sum(),
            "total_losses_mw": losses["total_losses_mw"],
            "efficiency_percent": losses["efficiency_percent"],
            "losses_percent": losses["losses_percent"],
        })

        print(f"Checks completed for hour {hour}")

    # Save the comparison table
    summary_df = pd.DataFrame(summary)

    summary_df.to_csv(
        "comparison_summary_4_hours.csv",
        index=False
    )

    print("\nCOMPARISON SUMMARY")
    print(summary_df.round(4).to_string(index=False))

    print("\nSaved comparison_summary_4_hours.csv")

