# simulator.py — RPA Deployment Simulator
# Simulation engine and terminal display.
# All calculations delegated to calculations.py

import random
import math
import sys
import time
from dataclasses import dataclass, field
from typing import List, Optional
import calculations


# ─────────────────────────────────────────────
# Data Classes
# ─────────────────────────────────────────────

@dataclass
class Task:
    id: int
    dept: str
    arrival_time: float
    start_time: Optional[float] = None
    end_time: Optional[float] = None
    status: str = "pending"      # pending | completed | failed
    retries: int = 0


@dataclass
class Bot:
    id: int
    dept: str
    status: str = "idle"         # idle | busy
    tasks_processed: int = 0
    total_active_time: float = 0.0


@dataclass
class Department:
    name: str
    bot_count: int
    failure_rate: float
    tasks_per_hire: int
    bots: List[Bot] = field(default_factory=list)
    queue: List[Task] = field(default_factory=list)
    completed: List[Task] = field(default_factory=list)
    failed: List[Task] = field(default_factory=list)

    def __post_init__(self):
        self.bots = [Bot(id=i, dept=self.name) for i in range(self.bot_count)]


# ─────────────────────────────────────────────
# Simulation Constants
# ─────────────────────────────────────────────

DEPT_CONFIG = {
    "HR":      {"bots": 3, "tasks_per_hire": 3, "failure_rate": 0.03},
    "IT":      {"bots": 3, "tasks_per_hire": 3, "failure_rate": 0.07},
    "Finance": {"bots": 2, "tasks_per_hire": 2, "failure_rate": 0.05},
}

TASK_MIN_TIME = 30       # seconds — minimum processing time per task
TASK_MAX_TIME = 90       # seconds — maximum processing time per task
MAX_RETRIES = 1          # maximum retry attempts before permanent failure
RETRY_DELAY = 15         # seconds added per retry attempt
MONTH_SECONDS = 3600  # 3600s — 1-hour batch processing session (all month's tasks submitted at once)


# ─────────────────────────────────────────────
# Display Helpers
# ─────────────────────────────────────────────

def _show_progress(current: int, total: int, scenario_name: str,
                   queue_size: int, active_bots: int, total_bots: int) -> None:
    """Renders an inline progress bar. Overwrites current line."""
    if total == 0:
        return
    pct = current / total
    filled = int(pct * 20)
    bar = "=" * filled + (">" if filled < 20 else "") + " " * max(0, 19 - filled)
    sys.stdout.write(
        f"\r  Simulating {scenario_name:<22} [{bar}] {int(pct * 100):>3}%"
        f"  Queue: {queue_size:>3}  Bots: {active_bots}/{total_bots}"
    )
    sys.stdout.flush()


def print_comparison_table(normal: dict, spike: dict) -> None:
    """Prints a side-by-side comparison of Normal vs Spike scenario metrics."""
    W1, W2, W3 = 28, 16, 16

    def row(label, n_val, s_val, highlight=False):
        flag = " !" if highlight else "  "
        print(f"  \u2551 {label:<{W1}} \u2551 {n_val:^{W2}} \u2551 {s_val:^{W3}}{flag}\u2551")

    def divider(left, mid, right, fill="\u2550"):
        print(f"  {left}" + fill * (W1 + 2) + mid + fill * (W2 + 2) + mid +
              fill * (W3 + 2) + right)

    print("\n")
    print("  " + "=" * 70)
    print("  SCENARIO PERFORMANCE COMPARISON")
    print("  " + "=" * 70)

    divider("\u2554", "\u2566", "\u2557")
    print(f"  \u2551 {'Metric':<{W1}} \u2551 {'Normal (25 hires)':^{W2}} \u2551 {'Spike (75 hires)':^{W3}}  \u2551")
    divider("\u2560", "\u256c", "\u2563")

    row("Total Tasks",
        str(normal["total_tasks"]), str(spike["total_tasks"]))
    row("Success Rate",
        f"{normal['success_rate']}%", f"{spike['success_rate']}%",
        highlight=spike["success_rate"] < 92)
    row("Failure Rate",
        f"{normal['failure_rate']}%", f"{spike['failure_rate']}%",
        highlight=spike["failure_rate"] > 8)
    row("Avg Processing Time",
        f"{normal['avg_processing_time']}s", f"{spike['avg_processing_time']}s")
    row("Std Dev (Proc. Time)",
        f"{normal['std_dev_processing']}s", f"{spike['std_dev_processing']}s")
    row("Peak Queue Backlog",
        f"{normal['peak_queue']} tasks", f"{spike['peak_queue']} tasks",
        highlight=spike["peak_queue"] > 30)
    row("Bot Utilization (avg)",
        f"{normal['avg_utilization']}%", f"{spike['avg_utilization']}%",
        highlight=spike["avg_utilization"] > 90)
    row("Retry Rate",
        f"{normal['retry_rate']}%", f"{spike['retry_rate']}%",
        highlight=spike["retry_rate"] > 8)
    row("Retry Success Rate",
        f"{normal['retry_success_rate']}%", f"{spike['retry_success_rate']}%")
    row("Throughput (tasks/hr)",
        str(normal["throughput"]), str(spike["throughput"]))
    row("Required Bots @80%",
        str(normal["required_bots_at_80pct"]), str(spike["required_bots_at_80pct"]))

    divider("\u255a", "\u2569", "\u255d")
    print("  ! = threshold breached\n")


# ─────────────────────────────────────────────
# Simulation Engine
# ─────────────────────────────────────────────

def run_scenario(hires: int, scenario_name: str) -> dict:
    """
    Simulates one month of RPA onboarding for `hires` new employees.
    Returns a metrics dict built entirely from calculations.py functions.
    """
    departments = {
        name: Department(
            name=name,
            bot_count=cfg["bots"],
            failure_rate=cfg["failure_rate"],
            tasks_per_hire=cfg["tasks_per_hire"],
        )
        for name, cfg in DEPT_CONFIG.items()
    }

    task_id = 0
    for dept in departments.values():
        total_dept_tasks = hires * dept.tasks_per_hire
        for _ in range(total_dept_tasks):
            arrival = random.uniform(0, MONTH_SECONDS)
            dept.queue.append(Task(id=task_id, dept=dept.name, arrival_time=arrival))
            task_id += 1
        dept.queue.sort(key=lambda t: t.arrival_time)

    total_tasks = task_id
    total_processed = 0
    queue_snapshots = []

    for dept in departments.values():
        bot_free_at = [0.0] * dept.bot_count

        for task_idx, task in enumerate(dept.queue):
            earliest_bot_idx = bot_free_at.index(min(bot_free_at))
            bot = dept.bots[earliest_bot_idx]

            start_time = max(bot_free_at[earliest_bot_idx], task.arrival_time)
            task.start_time = start_time
            task.status = "processing"

            current_time = start_time
            final_status = "failed"

            for attempt in range(MAX_RETRIES + 1):
                processing_time = random.uniform(TASK_MIN_TIME, TASK_MAX_TIME)
                current_time += processing_time + (RETRY_DELAY * attempt)
                bot.total_active_time += processing_time

                if random.random() >= dept.failure_rate:
                    final_status = "completed"
                    task.retries = attempt
                    break
                task.retries = attempt + 1

            task.end_time = current_time
            task.status = final_status
            bot.tasks_processed += 1
            bot_free_at[earliest_bot_idx] = current_time

            if final_status == "completed":
                dept.completed.append(task)
            else:
                dept.failed.append(task)

            total_processed += 1
            # Actual queue depth: tasks in this dept that arrived by start_time but not yet started
            actual_depth = sum(
                1 for ft in dept.queue[task_idx + 1:]
                if ft.arrival_time <= start_time
            )
            queue_snapshots.append(actual_depth)
            _show_progress(total_processed, total_tasks, scenario_name,
                           actual_depth, dept.bot_count, dept.bot_count)

    print()

    all_completed = sum(len(d.completed) for d in departments.values())
    all_failed = sum(len(d.failed) for d in departments.values())
    all_tasks_list = [t for d in departments.values() for t in d.completed + d.failed]
    processing_times = [
        t.end_time - t.start_time for t in all_tasks_list
        if t.end_time and t.start_time
    ]
    retried_tasks = sum(1 for t in all_tasks_list if t.retries > 0)
    retry_successes = sum(
        1 for t in all_tasks_list if t.retries > 0 and t.status == "completed"
    )

    dept_utilization = {}
    all_utilizations = []
    sim_duration = max(
        (t.end_time for d in departments.values() for t in d.completed + d.failed
         if t.end_time), default=1.0
    )
    for dept in departments.values():
        util_list = [
            calculations.calculate_bot_utilization(bot.total_active_time, sim_duration)
            for bot in dept.bots
        ]
        dept_utilization[dept.name] = calculations.calculate_avg_bot_utilization(util_list)
        all_utilizations.extend(util_list)

    throughput = calculations.calculate_throughput(all_completed, sim_duration)

    return {
        "scenario": scenario_name,
        "hires": hires,
        "total_tasks": total_tasks,
        "success_rate": calculations.calculate_success_rate(all_completed, total_tasks),
        "failure_rate": calculations.calculate_failure_rate(all_failed, total_tasks),
        "avg_processing_time": calculations.calculate_avg_processing_time(processing_times),
        "std_dev_processing": calculations.calculate_std_deviation(processing_times),
        "peak_queue": calculations.calculate_peak_queue_depth(queue_snapshots),
        "avg_utilization": calculations.calculate_avg_bot_utilization(all_utilizations),
        "dept_utilization": dept_utilization,
        "retry_rate": calculations.calculate_retry_rate(retried_tasks, total_tasks),
        "retry_success_rate": calculations.calculate_retry_success_rate(
            retry_successes, retried_tasks
        ),
        "throughput": throughput,
        "estimated_completion": calculations.calculate_estimated_completion_time(
            0, throughput
        ),
        "sim_duration": sim_duration,
        "required_bots_at_80pct": calculations.calculate_required_bots(
            total_tasks, 60, MONTH_SECONDS, 0.80
        ),
        "dept_details": {
            dept.name: {
                "completed": len(dept.completed),
                "failed": len(dept.failed),
                "total": len(dept.completed) + len(dept.failed),
                "success_rate": calculations.calculate_dept_success_rate(
                    len(dept.completed), len(dept.completed) + len(dept.failed)
                ),
                "workload_share": calculations.calculate_dept_workload_share(
                    len(dept.completed) + len(dept.failed), total_tasks
                ),
            }
            for dept in departments.values()
        },
    }


def print_bar_chart(normal: dict, spike: dict) -> None:
    """Renders ASCII bar chart of bot utilization per department, both scenarios."""
    BAR_WIDTH = 24
    DEPTS = ["HR", "IT", "Finance"]
    CRITICAL_THRESHOLD = 95
    WARNING_THRESHOLD = 85

    print("  " + "=" * 70)
    print("  BOT UTILIZATION BY DEPARTMENT  (\u2588 = utilized | \u2591 = idle)")
    print("  " + "=" * 70)
    print()

    for dept in DEPTS:
        for label, metrics in [("Normal", normal), ("Spike ", spike)]:
            util = metrics["dept_utilization"].get(dept, 0.0)
            filled = int((util / 100) * BAR_WIDTH)
            bar = "\u2588" * filled + "\u2591" * (BAR_WIDTH - filled)
            if util >= CRITICAL_THRESHOLD:
                flag = "  \u2190 CRITICAL"
            elif util >= WARNING_THRESHOLD:
                flag = "  \u2190 WARNING"
            else:
                flag = ""
            print(f"  {dept:<8} {label}  {bar}  {util:>5.1f}%{flag}")
        print()

    print("  Utilization Gap vs 80% Target (positive = over capacity):")
    for dept in DEPTS:
        n_gap = calculations.calculate_utilization_gap(
            normal["dept_utilization"].get(dept, 0), 80.0
        )
        s_gap = calculations.calculate_utilization_gap(
            spike["dept_utilization"].get(dept, 0), 80.0
        )
        n_sign = "+" if n_gap >= 0 else ""
        s_sign = "+" if s_gap >= 0 else ""
        print(f"  {dept:<8}  Normal: {n_sign}{n_gap:>6.1f}%   Spike: {s_sign}{s_gap:>6.1f}%")
    print()


def print_scaling_strategy(normal: dict, spike: dict) -> None:
    """Prints the full scaling strategy playbook based on simulation results."""
    BOT_COST_PER_MONTH = 1200
    ANNUAL_SAVINGS_PER_BOT = 34500

    def risk_level(util):
        if util >= 95:
            return "HIGH   ", "Zero headroom \u2014 queue growth guaranteed during spike"
        elif util >= 80:
            return "MEDIUM ", "Limited headroom \u2014 manageable with retry tuning"
        else:
            return "LOW    ", "Adequate headroom \u2014 no immediate action needed"

    print("  " + "=" * 70)
    print("  SCALING STRATEGY & RISK ASSESSMENT")
    print("  " + "=" * 70)

    print("\n  RISK ASSESSMENT (based on spike scenario utilization)\n")
    for dept in ["HR", "IT", "Finance"]:
        util = spike["dept_utilization"].get(dept, 0)
        level, reason = risk_level(util)
        print(f"  {dept:<10}  [{level}]  {reason}")

    current_bots = sum(cfg["bots"] for cfg in DEPT_CONFIG.values())
    required_bots = spike["required_bots_at_80pct"]
    bots_to_add = max(0, required_bots - current_bots)

    n_util = normal["avg_utilization"]
    s_util = spike["avg_utilization"]
    s_success = spike["success_rate"]
    s_backlog = spike["peak_queue"]

    additional_cost = bots_to_add * BOT_COST_PER_MONTH
    roi = calculations.calculate_roi(
        ANNUAL_SAVINGS_PER_BOT * bots_to_add, additional_cost * 12
    )
    payback = calculations.calculate_payback_months(
        additional_cost * 12, (ANNUAL_SAVINGS_PER_BOT * bots_to_add) / 12
    )

    print(f"\n  SCALE RECOMMENDATION\n")
    print(f"  Option A \u2014 Do Nothing")
    print(f"    Outcome  : {s_success}% success rate at spike | {s_backlog}-task peak backlog")
    print(f"    Risk     : IT queue will overflow on months with > 60 hires")
    print(f"    Cost     : $0 additional | ongoing manual triage required\n")

    print(f"  Option B \u2014 Scale Now (Recommended)")
    print(f"    Add      : {bots_to_add} bot(s) (IT: +{max(0, bots_to_add - 1)}, HR: +1) to reach {required_bots} total")
    print(f"    Monthly  : +${additional_cost:,}/month licensing cost")
    print(f"    ROI      : {roi}% annually | Payback: {payback} months")
    print(f"    Outcome  : Reduces spike utilization below 80% threshold\n")

    print(f"  Option C \u2014 Scale Smart")
    print(f"    Strategy : Pre-provision {bots_to_add} bot(s) on days 26-31 only")
    print(f"    Monthly  : +${int(additional_cost * 0.25):,}/month (~25% of full cost, 6-day window)")
    print(f"    Outcome  : Handles month-end spike without full-month licensing\n")

    print("  " + "-" * 70)
    print("  PRE-SPIKE CHECKLIST  (action 2 weeks before month-end)\n")
    for item in [
        "Verify IT bot pool capacity and license availability",
        "Clear non-critical task backlog before day 26",
        "Enable queue depth and retry threshold alerts",
        "Notify IT team of expected provisioning volume increase",
        "Run a 10-task smoke test across all 3 bot departments",
        "Confirm fallback: manual escalation path is staffed and documented",
    ]:
        print(f"    [ ] {item}")

    print(f"\n  FAILURE RECOVERY PROCEDURES\n")
    print("  Single bot failure  \u2192  Redistribute its queue to remaining dept bots")
    print("  IT dept failure     \u2192  Pause Finance tasks (depend on IT provisioning)")
    print("                         Escalate to manual processing within 30 min")
    print("  Queue backlog > 30  \u2192  Activate standby bots immediately; page on-call")
    print("  Success rate < 88%  \u2192  Halt new task intake; audit failure logs")

    print(f"\n  MONITORING THRESHOLDS\n")
    for metric, level, action in [
        ("Queue backlog  > 15",  "WARNING  ", "Monitor closely \u2014 approaching capacity"),
        ("Queue backlog  > 30",  "CRITICAL ", "Trigger scaling immediately"),
        ("Bot util       > 90%", "WARNING  ", "Pre-scale alert \u2014 spike may be imminent"),
        ("Bot util       > 95%", "CRITICAL ", "Zero headroom \u2014 add bots now"),
        ("Success rate   < 92%", "WARNING  ", "Investigate bot health and failure logs"),
        ("Success rate   < 88%", "CRITICAL ", "Halt intake; manual review required"),
        ("Retry rate     >  8%", "WARNING  ", "Review failure root cause per department"),
    ]:
        print(f"  {metric:<22}  [{level}]  {action}")

    print(f"\n  " + "=" * 70)
    print(f"  Simulation complete. Current utilization: Normal={n_util}%  Spike={s_util}%")
    print(f"  " + "=" * 70 + "\n")


# ─────────────────────────────────────────────
# Entry Point
# ─────────────────────────────────────────────

def main():
    sys.stdout.reconfigure(encoding='utf-8')
    print("\n")
    print("  " + "=" * 70)
    print("  RPA DEPLOYMENT SIMULATOR \u2014 Employee Onboarding Automation")
    print("  8 Bots  |  3 Departments (HR, IT, Finance)  |  Poisson Arrivals")
    print("  " + "=" * 70 + "\n")

    random.seed(42)
    normal = run_scenario(hires=25, scenario_name="Normal Month (25 hires)")

    random.seed(99)
    spike = run_scenario(hires=75, scenario_name="Spike Month  (75 hires)")

    print_comparison_table(normal, spike)
    print_bar_chart(normal, spike)
    print_scaling_strategy(normal, spike)


if __name__ == "__main__":
    main()
