# Large-Scale AI Fabric Network Simulator

Simulates 256-node AI accelerator clusters using NS-3, ASTRA-sim workload
traces, and CXL disaggregated memory modeling.

## Components
- NS-3 fat-tree & torus topologies (256 nodes, 4 routing policies)
- ASTRA-sim collective op co-simulation (AllReduce, AllGather, ReduceScatter)
- CXL memory tier latency modeling (6 AI workloads)
- Automated sweep pipeline (200+ parameter configurations)

## Setup
```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
```

## Run
```bash
python3 cxl-memory-model/cxl_topology.py
python3 astra-sim-integration/run_astrasim.py
python3 sweep-pipeline/sweep.py
```

## Tech Stack
NS-3, ASTRA-sim, Python, C++, CXL, Plotly Dash
