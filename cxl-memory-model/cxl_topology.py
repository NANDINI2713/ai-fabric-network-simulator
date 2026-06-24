"""
CXL-Based Disaggregated Memory Tier Modeling
Models 3-tier CXL memory hierarchy and analyzes access latency
across 6 AI workloads: LLM inference, ResNet training, BERT fine-tuning,
recommendation, GNN, and diffusion model.
"""

import random
import json
import csv
import os
from dataclasses import dataclass, field
from typing import List, Dict

# ── CXL Latency Constants (nanoseconds) ───────────────────────────────────────
LOCAL_DRAM_NS   =  80   # Local DDR5 DRAM
CXL_TIER1_NS    = 150   # CXL.mem Type-1 (same socket)
CXL_TIER2_NS    = 280   # CXL.mem Type-2 (switch hop)
CXL_TIER3_NS    = 450   # CXL.mem Type-3 (fabric hop)
CACHE_HIT_NS    =   5   # L3 cache hit

@dataclass
class MemoryTier:
    name:       str
    latency_ns: int
    capacity_gb: float
    bandwidth_gbps: float

@dataclass
class CXLTopology:
    tiers: List[MemoryTier] = field(default_factory=list)

    def __post_init__(self):
        self.tiers = [
            MemoryTier("Local-DRAM",  LOCAL_DRAM_NS,  512,  400.0),
            MemoryTier("CXL-Tier1",   CXL_TIER1_NS,  1024,  256.0),
            MemoryTier("CXL-Tier2",   CXL_TIER2_NS,  4096,  128.0),
            MemoryTier("CXL-Tier3",   CXL_TIER3_NS, 16384,   64.0),
        ]

    def get_access_latency(self, tier_idx: int, cache_hit: bool) -> float:
        if cache_hit:
            return CACHE_HIT_NS + random.gauss(0, 1)
        base = self.tiers[tier_idx].latency_ns
        return base + random.gauss(0, base * 0.05)

@dataclass
class AIWorkload:
    name:            str
    working_set_gb:  float
    cache_hit_rate:  float   # 0.0 - 1.0
    access_pattern:  str     # sequential | random | strided
    tier_affinity:   List[float]  # probability per tier

WORKLOADS = [
    AIWorkload("LLM-Inference",     working_set_gb=320, cache_hit_rate=0.45,
               access_pattern="sequential", tier_affinity=[0.3, 0.4, 0.2, 0.1]),
    AIWorkload("ResNet-Training",   working_set_gb=48,  cache_hit_rate=0.65,
               access_pattern="strided",    tier_affinity=[0.6, 0.3, 0.1, 0.0]),
    AIWorkload("BERT-FineTuning",   working_set_gb=96,  cache_hit_rate=0.55,
               access_pattern="random",     tier_affinity=[0.5, 0.3, 0.15, 0.05]),
    AIWorkload("Recommendation",    working_set_gb=512, cache_hit_rate=0.20,
               access_pattern="random",     tier_affinity=[0.1, 0.2, 0.4, 0.3]),
    AIWorkload("GNN-Training",      working_set_gb=128, cache_hit_rate=0.35,
               access_pattern="random",     tier_affinity=[0.2, 0.4, 0.3, 0.1]),
    AIWorkload("Diffusion-Model",   working_set_gb=80,  cache_hit_rate=0.50,
               access_pattern="strided",    tier_affinity=[0.4, 0.35, 0.2, 0.05]),
]

def simulate_workload(workload: AIWorkload, topo: CXLTopology,
                      num_accesses: int = 50000) -> Dict:
    latencies = []
    tier_hits  = [0] * len(topo.tiers)

    for _ in range(num_accesses):
        cache_hit = random.random() < workload.cache_hit_rate
        tier_idx  = random.choices(
            range(len(topo.tiers)), weights=workload.tier_affinity)[0]
        lat = topo.get_access_latency(tier_idx, cache_hit)
        latencies.append(lat)
        tier_hits[tier_idx] += 1

    latencies.sort()
    n = len(latencies)
    return {
        "workload":       workload.name,
        "avg_latency_ns": sum(latencies) / n,
        "p50_latency_ns": latencies[int(n * 0.50)],
        "p95_latency_ns": latencies[int(n * 0.95)],
        "p99_latency_ns": latencies[int(n * 0.99)],
        "cache_hit_rate": workload.cache_hit_rate,
        "tier_distribution": {
            topo.tiers[i].name: tier_hits[i] / n
            for i in range(len(topo.tiers))
        }
    }

def run_all_workloads():
    topo    = CXLTopology()
    results = []

    print("=== CXL Memory Tier Analysis ===\n")
    print(f"{'Workload':<22} {'Avg(ns)':>8} {'P50(ns)':>8} "
          f"{'P95(ns)':>8} {'P99(ns)':>8}")
    print("-" * 60)

    for wl in WORKLOADS:
        r = simulate_workload(wl, topo)
        results.append(r)
        print(f"{r['workload']:<22} {r['avg_latency_ns']:>8.1f} "
              f"{r['p50_latency_ns']:>8.1f} {r['p95_latency_ns']:>8.1f} "
              f"{r['p99_latency_ns']:>8.1f}")

    os.makedirs("../results/cxl", exist_ok=True)

    # Save CSV
    with open("../results/cxl/cxl_latency_results.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "workload", "avg_latency_ns", "p50_latency_ns",
            "p95_latency_ns", "p99_latency_ns", "cache_hit_rate"])
        writer.writeheader()
        for r in results:
            writer.writerow({k: v for k, v in r.items()
                             if k != "tier_distribution"})

    # Save JSON
    with open("../results/cxl/cxl_full_results.json", "w") as f:
        json.dump(results, f, indent=2)

    print("\nResults saved to results/cxl/")
    return results

if __name__ == "__main__":
    run_all_workloads()
