import json
import time
import os
import argparse
from typing import Dict, Any, List

from ecos.kernel.resilience import CircuitBreaker, RetryPolicy, ResourceGovernor
from ecos.kernel.event_bus import event_bus

def run_resilience_trial(tasks: int, fault_rate: float) -> Dict[str, Any]:
    success_count = 0
    recovered_count = 0
    failed_count = 0
    
    retry = RetryPolicy(max_attempts=3, base_delay=0.01)
    circuit = CircuitBreaker("benchmark_circuit", failure_threshold=2)
    
    for i in range(tasks):
        # Inject deterministic fault
        should_fail = (i % int(1/fault_rate)) == 0 if fault_rate > 0 else False
        
        attempt_count = 0
        def execute_task() -> str:
            nonlocal attempt_count
            attempt_count += 1
            if should_fail and attempt_count == 1:
                raise RuntimeError("Injected Transient Fault")
            if should_fail and attempt_count == 2 and fault_rate > 0.5:
                raise RuntimeError("Injected Persistent Fault")
            return "success"
            
        try:
            def wrapper():
                return circuit.execute(execute_task)
            
            res = retry.execute(wrapper)
            
            if attempt_count > 1:
                recovered_count += 1
                success_count += 1
            else:
                success_count += 1
                
        except Exception:
            failed_count += 1
            
    return {
        "tasks": tasks,
        "success": success_count,
        "recovered": recovered_count,
        "failed": failed_count,
        "success_rate": success_count / tasks if tasks > 0 else 0,
        "recovery_rate": recovered_count / (recovered_count + failed_count) if (recovered_count + failed_count) > 0 else 0
    }

def run_v1_2_benchmark() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks", type=int, default=100)
    args = parser.parse_args()
    
    print("Starting E.L.I.Z.A. v1.2 Reliability Benchmark...")
    
    scenarios = [
        {"name": "baseline_no_faults", "fault_rate": 0.0},
        {"name": "transient_faults", "fault_rate": 0.2},
        {"name": "high_chaos", "fault_rate": 0.6}
    ]
    
    report: Dict[str, Any] = {
        "experiment": "v1.2_reliability",
        "tasks_per_scenario": args.tasks,
        "results": {}
    }
    
    for scenario in scenarios:
        name = scenario["name"]
        print(f"\nRunning {name}...")
        res = run_resilience_trial(args.tasks, scenario["fault_rate"])
        print(f"Success: {res['success']}/{args.tasks} (Recovered: {res['recovered']})")
        report["results"][name] = res
        
    os.makedirs("results/v1_2", exist_ok=True)
    with open("results/v1_2/benchmark.json", "w") as f:
        json.dump(report, f, indent=2)
    print("\nSaved results/v1_2/benchmark.json")

if __name__ == "__main__":
    run_v1_2_benchmark()
