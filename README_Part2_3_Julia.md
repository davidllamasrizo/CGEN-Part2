# Part 2.3 - Julia: per unit, load-flow case, load-flow run

Run `loadflow.py` (normal Python script, e.g. `python loadflow.py`). It reads the CSV outputs of
Person 1 and Person 2 from this folder, builds the pandapower network, solves the load flow for the
peak-demand hour (h = 524), and writes the five CSV files for Person 4 to use.

Requires `pandapower`, plus the `pandas`/`numpy`/`matplotlib` libraries already used in Parts 1 and 2.

## Inputs (already in this folder from previous parts)

| File | From | Content |
|---|---|---|
| `buses.csv` | Person 1 | 8 buses |
| `gens_h524.csv` | Person 1 | generation per bus at the peak hour (MW) |
| `loads_h524.csv` | Person 1 | demand per load bus at the peak hour (MW, Mvar) |
| `line_parameters.csv` | Person 2 | line list with R, X, B and current rating in ohm / S / kA and per unit |

## Outputs

| File | Content |
|---|---|
| `pu_gens_h524.csv` | generation per bus in p.u. (S_base = 100 MVA) |
| `pu_loads_h524.csv` | demand per bus in p.u. |
| `pu_lines.csv` | lines in p.u. (R, X, B, I_max) for the report table of question 5 |
| `results_bus_h524.csv` | load-flow result per bus: `vm_pu`, `va_degree` |
| `results_line_h524.csv` | load-flow result per line: `p_from_mw`, `q_from_mvar`,
`p_to_mw`, `q_to_mvar`, `i_from_ka`, `i_to_ka`, `loading_percent`, `pl_mw`, `ql_mvar` |

## Modeling choices

- **Slack bus**: `gas` as `pp.create_ext_grid` (vm_pu = 1.0). The gas
combined cycle power plant already fills any production gaps in Part 1,
so it also fills in the transmission losses here.
- **Other generators**: Use `pp.create_gen` (PV buses, vm_pu = 1.0) for `nuclear, hydro, wind1, wind2, solar, storage`.
We use `gen` rather than `sgen` because the plants are supposed to hold voltage and provide reactive
power; with `sgen` the slack would have to supply all of Q.
- **Loads**: `pp.create_load` with the P, Q from Person 1 (Q from P with power factor 0.95).
- **Lines**: Person 2's `R_ohm`, `X_ohm`, `B_S`, `max_i_ka` are already **halved / doubled** for
double-circuit lines. We pass these values to `create_line_from_parameters` with `length_km = 1.0` and
`parallel = 1` so pandapower does not multiply by length or divide R/X again.
The medium-model shunt capacitance `c_nf_per_km` is recovered from `B_S` via `C = B / (2 pi f) * 1e9`.

## Sanity check prints

After solving, the script prints:

- the power balance `gen - load - losses` (should be approximately 0);
- the gas slack contribution (should be close to the total line losses);
- any bus with `vm_pu` outside `[0.95, 1.05]` p.u.;
- any line with `loading_percent` above 100%.

These flag an obviously broken case before Person 4 inherits it, but the detailed/specific checks
are left for Person 4.
