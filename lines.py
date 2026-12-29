# Transmission line design and electrical parameters
# CGEN - Group 11 - Part 2

import numpy as np
import pandas as pd

# System parameters
V_NOMINAL = 220  # kV
FREQUENCY = 50   # Hz
S_BASE = 100     # MVA

OMEGA = 2 * np.pi * FREQUENCY

Z_BASE = V_NOMINAL**2 / S_BASE
I_BASE = S_BASE / (np.sqrt(3) * V_NOMINAL)
Y_BASE = 1 / Z_BASE

# ACSR conductor properties
# Source: Project handout, Annex VII

CONDUCTORS = {
    "ACSR500": {
        "diameter_mm": 30.87,
        "r_ohm_per_km": 0.0578,
        "max_current_a": 697,
        "kg": 0.809
    },
    "ACSR630": {
        "diameter_mm": 33.75,
        "r_ohm_per_km": 0.0459,
        "max_current_a": 794,
        "kg": 0.809
    },
    "ACSR1000": {
        "diameter_mm": 42.08,
        "r_ohm_per_km": 0.0289,
        "max_current_a": 1031,
        "kg": 0.808 # Assumed value; 72/7 not listed in kg table
    }
}

# Preliminary transmission line design

LINES = [
    ("L1", "nuclear", "hydro",   45, "single", "ACSR1000"),
    ("L2", "hydro",   "wind1",   85, "double", "ACSR1000"),
    ("L3", "wind1",   "wind2",   40, "single", "ACSR500"),
    ("L4", "wind2",   "solar",   90, "bundle", "ACSR630"),
    ("L5", "solar",   "gas",     60, "double", "ACSR1000"),
    ("L6", "gas",     "storage", 35, "double", "ACSR1000"),
    ("L7", "storage", "load",    25, "double", "ACSR1000"),
    ("L8", "load",    "nuclear", 50, "bundle", "ACSR1000")
]

def single_line_parameters(conductor, d12=5, d23=5, d31=10):
    """Calculate electrical parameters of a single-circuit line."""

    data = CONDUCTORS[conductor]

    # Conductor radius in meters
    r = data["diameter_mm"] / 2000

    # Resistance in ohm/km
    R = data["r_ohm_per_km"]

    # Geometric mean distance and radius
    GMD = (d12 * d23 * d31) ** (1 / 3)
    GMR = data["kg"] * r

    # Inductance in mH/km
    L = 0.2 * np.log(GMD / GMR)

    # Capacitance in nF/km
    C = 1000 / (18 * np.log(GMD / r))

    # Reactance in ohm/km
    X = OMEGA * L * 1e-3

    # Maximum current in kA
    I_max = data["max_current_a"] / 1000

    return R, L, C, X, I_max

def double_line_parameters(conductor, dv=5, dh=8):
    """Calculate equivalent parameters of a double-circuit line."""

    data = CONDUCTORS[conductor]

    r = data["diameter_mm"] / 2000
    kg = data["kg"]

    # Equivalent resistance
    R = data["r_ohm_per_km"] / 2

    # Distances between conductors
    d12 = dv
    d23 = dv
    d31 = 2 * dv

    d12_cross = np.sqrt(dv**2 + dh**2)
    d23_cross = np.sqrt(dv**2 + dh**2)
    d31_cross = np.sqrt((2 * dv)**2 + dh**2)

    # Equivalent geometric mean distances
    GMD12 = (d12**2 * d12_cross**2)**0.25
    GMD23 = (d23**2 * d23_cross**2)**0.25
    GMD31 = (d31**2 * d31_cross**2)**0.25

    GMD = (GMD12 * GMD23 * GMD31)**(1 / 3)

    # Equivalent GMR and radius
    GMR = np.sqrt(kg * r * dh)
    r_eq = np.sqrt(r * dh)

    # Inductance and capacitance
    L = 0.2 * np.log(GMD / GMR)
    C = 1000 / (18 * np.log(GMD / r_eq))

    # Reactance
    X = OMEGA * L * 1e-3

    # Combined current capacity in kA
    I_max = 2 * data["max_current_a"] / 1000

    return R, L, C, X, I_max

def bundle_line_parameters(conductor, n=2, db=0.4,
                           d12=5, d23=5, d31=10):
    """Calculate electrical parameters of a bundled conductor line."""

    data = CONDUCTORS[conductor]

    r = data["diameter_mm"] / 2000
    kg = data["kg"]

    # Equivalent resistance
    R = data["r_ohm_per_km"] / n

    # Geometric mean distance
    GMD = (d12 * d23 * d31)**(1 / 3)

    # Bundle radius
    r_bundle = db / (2 * np.sin(np.pi / n))

    # Equivalent GMR and radius
    GMR = (n * kg * r * r_bundle**(n - 1))**(1 / n)
    r_eq = (n * r * r_bundle**(n - 1))**(1 / n)

    # Inductance and capacitance
    L = 0.2 * np.log(GMD / GMR)
    C = 1000 / (18 * np.log(GMD / r_eq))

    # Reactance
    X = OMEGA * L * 1e-3

    # Maximum current capacity in kA
    I_max = n * data["max_current_a"] / 1000

    return R, L, C, X, I_max

def calculate_all_lines():
    """Calculate electrical parameters for all transmission lines."""

    results = []

    for name, from_bus, to_bus, length, line_type, conductor in LINES:

        # Select the appropriate calculation function
        if line_type == "single":
            R, L, C, X, I_max = single_line_parameters(conductor)

        elif line_type == "double":
            R, L, C, X, I_max = double_line_parameters(conductor)

        elif line_type == "bundle":
            R, L, C, X, I_max = bundle_line_parameters(conductor)

        else:
            raise ValueError(f"Unknown line type: {line_type}")

        # Select transmission line model
        if length < 80:
            model = "short"
            C_model = 0.0

        elif length <= 250:
            model = "medium"
            C_model = C

        else:
            raise ValueError("Line length exceeds 250 km")

        # Total electrical parameters
        R_total = R * length
        X_total = X * length
        B_total = OMEGA * C_model * 1e-9 * length

        results.append({
            "line": name,
            "from_bus": from_bus,
            "to_bus": to_bus,
            "length_km": length,
            "line_type": line_type,
            "conductor": conductor,
            "r_ohm_per_km": R,
            "l_mh_per_km": L,
            "x_ohm_per_km": X,
            "c_physical_nf_per_km": C,
            "c_nf_per_km": C_model,
            "max_i_ka": I_max,
            "model": model,
            "R_ohm": R_total,
            "X_ohm": X_total,
            "B_S": B_total
        })

    df = pd.DataFrame(results)

    # Per-unit electrical parameters
    df["R_pu"] = df["R_ohm"] / Z_BASE
    df["X_pu"] = df["X_ohm"] / Z_BASE
    df["B_pu"] = df["B_S"] / Y_BASE
    df["I_max_pu"] = df["max_i_ka"] / I_BASE

    return df

def validate_lines(df):
    """Validate transmission line parameters."""

    checks = {
        "number_of_lines": len(df) == 8,

        "unique_line_names": df["line"].is_unique,

        "valid_line_lengths":
            ((df["length_km"] > 0) &
             (df["length_km"] <= 250)).all(),

        "all_line_types_present":
            {"single", "double", "bundle"}.issubset(
                set(df["line_type"])
            ),

        "positive_resistance":
            (df["r_ohm_per_km"] > 0).all(),

        "positive_reactance":
            (df["x_ohm_per_km"] > 0).all(),

        "positive_current_capacity":
            (df["max_i_ka"] > 0).all(),

        "short_line_capacitance":
            (df.loc[df["model"] == "short",
                    "c_nf_per_km"] == 0).all(),

        "medium_line_capacitance":
            (df.loc[df["model"] == "medium",
                    "c_nf_per_km"] > 0).all(),

        "resistance_consistency":
            np.allclose(
                df["R_ohm"],
                df["r_ohm_per_km"] * df["length_km"]
            ),

        "reactance_consistency":
            np.allclose(
                df["X_ohm"],
                df["x_ohm_per_km"] * df["length_km"]
            ),

        "susceptance_consistency":
            np.allclose(
                df["B_S"],
                OMEGA * df["c_nf_per_km"]
                * 1e-9 * df["length_km"]
            )
    }

    return checks

if __name__ == "__main__":

    line_parameters = calculate_all_lines()

    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 200)

    print("\nTransmission Line Parameters - 220 kV\n")
    print(line_parameters.round(6).to_string(index=False))

    # Validation
    checks = validate_lines(line_parameters)

    print("\nValidation Results\n")

    for name, result in checks.items():
        print(f"{name}: {result}")

    if all(checks.values()):

        print("\nAll validation checks passed.")

        # Export results
        line_parameters.to_csv(
            "line_parameters.csv",
            index=False
        )

        print("Results saved to line_parameters.csv")

    else:
        raise ValueError("Line parameter validation failed.")