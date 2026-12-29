# Part 2.1 - Salma: system topology and demand

Run `Part2_1_Salma.py` (normal Python script, e.g. Spyder F5) or `Part2_1_Salma.ipynb` (the same steps in Jupyter). Both call the functions in `topology.py`.
The single-line diagram reads `line_parameters.csv` from the same folder or the folder above (made by `lines.py`, Person 2).
Bus names: nuclear, hydro, wind1, wind2, solar, storage, gas, load (the same as in `lines.py`).

| File | Content |
|---|---|
| `constants_part2.py` | Shared settings: 220 kV, 100 MVA base, voltage limits, bus names, demand split 50/30/20, power factor 0.95 |
| `topology.py` | Hour selection, buses, generation and demand per bus, single-line diagram |
| `dispatch_default.csv` | Input: hourly dispatch of the Part 1 default case (kW) |
| `buses.csv` | Output: the 8 buses (for Persons 2 and 3) |
| `gens_h524.csv`, `loads_h524.csv` | Output: generation and loads (MW, Mvar) at the maximum-demand hour |
| `gens_h8620.csv`, `loads_h8620.csv` | Output: the same at the minimum-demand hour |
| `single_line_diagram_max.png`, `single_line_diagram_min.png` | Single-line diagram with the MW of the maximum- and minimum-demand hour |
