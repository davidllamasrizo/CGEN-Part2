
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
