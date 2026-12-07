# Jesse's three-snapshot power-flow results, compact form

Source: Jesse Litvin's packages `handoff_tanmay_v1.zip` and `handoff_tanmay_v1_njnet.zip` (batch run 23 Nov 2026), received 6 Dec 2026.
Each holds 71 storms x 1,000 Monte Carlo runs of his pandapower cascade on a reduced 50-bus NYC network, evaluated 12 h before the
storm peak, 6 h before it, and at the peak. The second package replaces the four fixed New Jersey import generators with a model of
the New Jersey network; flood depths and random draws are the same in both.

This folder carries his results only. His code and network model are not in the repository.

| File | What it is |
|---|---|
| `tanmay_v1_runs.csv.gz`, `tanmay_v1_njnet_runs.csv.gz` | One row per storm and run: his OSI node ids first out of service at -12 h, at -6 h, and at the peak. A failed node stays failed, so the running union is the state at each snapshot. |
| `tanmay_v1_osi_marginals.csv`, `tanmay_v1_njnet_osi_marginals.csv` | His own per-node failure counts per storm and snapshot, with the cause split at the peak (own flooding, tied bus, both). Used to check the loader against a second output of his. |
| `batch_summary_*.csv` | His summary, one row per storm and snapshot, as delivered. |
| `JESSE_README_*.md` | His READMEs, as delivered: inputs, failure curve, cascade rules, the GOETHALS rescue for Staten Island, the New Jersey model, caveats. |
| `osi_node_ward_assignment_v2.csv` | His 175 OSI nodes and the network bus each is tied to, as delivered with this batch. Seven bus ties differ from `../jesse_power/osi_node_ward_assignment.csv`; names and coordinates are the same, so the join to project nodes is unchanged (121 project power nodes). |
| `storm_map_v1.csv` | Project storm name -> his storm name, as delivered (71 rows). |
| `MANIFEST_*.json` | sha256 of the delivered zip and of every file above. |

Rebuild: unzip a package and run `python scripts/week36_build_jesse3_library_v1.py --handoff <folder> --batch tanmay_v1 --zip <zip>`.
The build is deterministic (the two `.gz` files come out byte-identical).

Read by `src/simulation/intra_power.py` (`PowerLibrary3Snap`) when `power_coupling.library` is `three_snapshot`.
