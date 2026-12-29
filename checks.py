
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

    Parameters
    ----------
    results_line : pandas.DataFrame
        Line results from pandapower.
    line_params : pandas.DataFrame
        Line parameters including maximum current ratings.

    Returns
    -------
    pandas.DataFrame
        Current values, maximum ratings and compliance status.
    """

    current_checks = results_line[
        ["line", "i_ka", "loading_percent"]
    ].copy()

    current_checks = current_checks.merge(
        line_params[["line", "max_i_ka"]],
        on="line",
        how="left"
    )

    current_checks["status"] = current_checks.apply(
        lambda row: "OK"
        if row["i_ka"] <= row["max_i_ka"]
        else "NOT OK",
        axis=1
    )

    return current_checks


# ============================================================
# END OF STEP 10B
# ============================================================
