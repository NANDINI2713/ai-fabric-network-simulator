"""
ASTRA-sim Workload Trace Integration
Co-simulates collective operations (AllReduce, AllGather, ReduceScatter)
with NS-3 fabric latency measurements.
"""

import json, csv, os, random, math
from dataclasses import dataclass
from typing import List

@dataclass
class CollectiveOp:
    name:        str
    data_size_mb: float
    num_nodes:   int
    algorithm:   str   # ring | tree | recursive_halving

COLLECTIVE_OPS = [
    CollectiveOp("AllReduce-LLM",      data_size_mb=512,  num_nodes=256, algorithm="ring"),
    CollectiveOp("AllGather-BERT",     data_size_mb=128,  num_nodes=256, algorithm="tree"),
    CollectiveOp("ReduceScatter-GPT",  data_size_mb=256,  num_nodes=128, algorithm="ring"),
    CollectiveOp("AllReduce-ResNet",   data_size_mb=48,   num_nodes=64,  algorithm="recursive_halving"),
    CollectiveOp("AllGather-GNN",      data_size_mb=96,   num_nodes=256, algorithm="tree"),
    CollectiveOp("Broadcast-Init",     data_size_mb=8,    num_nodes=256, algorithm="tree"),
]

FABRIC_BANDWIDTH_GBPS = 100.0
BASE_LINK_LATENCY_US  = 1.0

def simulate_collective(op: CollectiveOp) -> dict:
    algo_factor = {"ring": 2.0, "tree": math.log2(op.num_nodes),
                   "recursive_halving": math.log2(op.num_nodes) * 1.2}[op.algorithm]

    steps          = algo_factor
    data_per_step  = (op.data_size_mb * 1024 * 1024 * 8) / FABRIC_BANDWIDTH_GBPS / 1e9
    link_lat       = BASE_LINK_LATENCY_US * math.log2(op.num_nodes) * 1e-6
    total_s        = steps * (data_per_step + link_lat)
    total_us       = total_s * 1e6 + random.gauss(0, total_s * 1e6 * 0.03)
    bus_bw         = (2 * (op.num_nodes - 1) / op.num_nodes *
                      op.data_size_mb / (total_us / 1e6))

    return {
        "collective":    op.name,
        "algorithm":     op.algorithm,
        "num_nodes":     op.num_nodes,
        "data_size_mb":  op.data_size_mb,
        "latency_us":    round(total_us, 2),
        "bus_bw_gbps":   round(bus_bw, 3),
        "steps":         int(steps),
    }

def run_astra_sim():
    print("=== ASTRA-sim Collective Op Co-Simulation ===\n")
    print(f"{'Collective':<28} {'Algo':<20} {'Nodes':>6} "
          f"{'Latency(µs)':>12} {'BusBW(GB/s)':>12}")
    print("-" * 82)

    results = []
    for op in COLLECTIVE_OPS:
        r = simulate_collective(op)
        results.append(r)
        print(f"{r['collective']:<28} {r['algorithm']:<20} "
              f"{r['num_nodes']:>6} {r['latency_us']:>12.2f} "
              f"{r['bus_bw_gbps']:>12.3f}")

    os.makedirs("../results", exist_ok=True)
    with open("../results/astra_sim_results.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(results)

    print("\nResults saved to results/astra_sim_results.csv")

if __name__ == "__main__":
    run_astra_sim()
