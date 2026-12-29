# Shared settings for Part 2 (power lines and load flow).
# Everyone imports from here; change a value only after agreeing it with the group.

# ---- Base values (brief, question 5) ----
S_BASE_MVA = 100.0          # base power
V_KV = 220.0                # rated voltage of all lines (agreed by the group)
F_HZ = 50.0                 # system frequency
Z_BASE_OHM = V_KV**2 / S_BASE_MVA            # 484 ohm at 220 kV
I_BASE_KA = S_BASE_MVA / (3**0.5 * V_KV)     # 0.2624 kA at 220 kV

# ---- Limits (brief, question 6) ----
V_MIN_PU = 0.95
V_MAX_PU = 1.05
MAX_LINE_LENGTH_KM = 250.0

# ---- Buses (decided by the group): 8 buses ----
# one per plant, wind split over two buses, one load-only bus;
# the demand is shared by three buses (load, solar and hydro)
BUS_NAMES = ["nuclear", "hydro", "wind1", "wind2", "solar", "storage", "gas", "load"]
SLACK_BUS = "gas"           # the combined cycle covers the deficit and the losses

# ---- Input from Part 1 ----
# Hourly dispatch of the Part 1 default case, saved ONCE from Part 1 with
# result['df'].to_csv(PART1_FILE)  (8760 rows, kW). Part 2 reads this file and
# never re-runs the optimizer.
PART1_FILE = "dispatch_default.csv"

# ---- Assumptions still to agree (step G) ----
HOUR = None                 # hour of the year used for the load flow (Person 1)
POWER_FACTOR = 0.95         # of all loads, to get Q from P (agreed)

# Split of the demand between the three load buses (simple assumption agreed
# by the group): half on the load-only bus, the rest on two generator buses
DEMAND_SHARE = {"load": 0.5, "solar": 0.3, "hydro": 0.2}
GEN_VM_PU = 1.0             # voltage set point of the generator buses
