# calculations.py — RPA Simulator Math Engine
# Pure functions only. No I/O, no randomness, no side effects.
# Every metric the simulator outputs is computed here.

import statistics as _stats
import math as _math
import random as _random


def calculate_success_rate(successes: int, total: int) -> float:
    """Returns success percentage rounded to 2dp."""
    if total == 0:
        return 0.0
    return round((successes / total) * 100, 2)


def calculate_failure_rate(failures: int, total: int) -> float:
    """Returns failure percentage rounded to 2dp."""
    if total == 0:
        return 0.0
    return round((failures / total) * 100, 2)


def calculate_avg_processing_time(times_list: list) -> float:
    """Returns mean of processing times in seconds."""
    if not times_list:
        return 0.0
    return round(sum(times_list) / len(times_list), 2)


def calculate_std_deviation(times_list: list) -> float:
    """Returns sample standard deviation of processing times."""
    if len(times_list) < 2:
        return 0.0
    return round(_stats.stdev(times_list), 2)


def calculate_throughput(tasks_completed: int, duration_seconds: float) -> float:
    """Returns tasks completed per hour."""
    if duration_seconds == 0:
        return 0.0
    return round((tasks_completed / duration_seconds) * 3600, 2)


def calculate_queue_backlog(total_tasks: int, processed_tasks: int) -> int:
    """Returns number of tasks still waiting or in progress."""
    return max(0, total_tasks - processed_tasks)


def calculate_peak_queue_depth(queue_snapshots: list) -> int:
    """Returns the maximum queue length observed across all snapshots."""
    if not queue_snapshots:
        return 0
    return max(queue_snapshots)


def calculate_estimated_completion_time(remaining_tasks: int, throughput: float) -> float:
    """Returns estimated seconds to process remaining tasks at current throughput."""
    if throughput == 0:
        return float('inf')
    return round((remaining_tasks / throughput) * 3600, 2)


def calculate_bot_utilization(active_time: float, total_time: float) -> float:
    """Returns percentage of time a bot spent actively processing tasks."""
    if total_time == 0:
        return 0.0
    return round((active_time / total_time) * 100, 2)


def calculate_bot_idle_time(idle_time: float, total_time: float) -> float:
    """Returns percentage of time a bot was idle (waiting for tasks)."""
    if total_time == 0:
        return 0.0
    return round((idle_time / total_time) * 100, 2)


def calculate_avg_bot_utilization(utilization_list: list) -> float:
    """Returns fleet-wide average bot utilization across all bots."""
    if not utilization_list:
        return 0.0
    return round(sum(utilization_list) / len(utilization_list), 2)


def calculate_retry_rate(retried_tasks: int, total_tasks: int) -> float:
    """Returns percentage of tasks that required at least one retry."""
    if total_tasks == 0:
        return 0.0
    return round((retried_tasks / total_tasks) * 100, 2)


def calculate_retry_success_rate(retry_successes: int, total_retries: int) -> float:
    """Returns percentage of retried tasks that eventually succeeded."""
    if total_retries == 0:
        return 0.0
    return round((retry_successes / total_retries) * 100, 2)


def calculate_dept_workload_share(dept_tasks: int, total_tasks: int) -> float:
    """Returns this department's share of total task volume as a percentage."""
    if total_tasks == 0:
        return 0.0
    return round((dept_tasks / total_tasks) * 100, 2)


def calculate_dept_success_rate(dept_successes: int, dept_total: int) -> float:
    """Returns success rate for a specific department."""
    if dept_total == 0:
        return 0.0
    return round((dept_successes / dept_total) * 100, 2)


def calculate_required_bots(
    total_tasks: int,
    avg_task_time: float,
    available_seconds: float,
    target_utilization: float = 0.80
) -> int:
    """Returns minimum bots needed to complete all tasks within available time at target utilization."""
    if available_seconds == 0 or target_utilization == 0:
        return 0
    total_work_seconds = total_tasks * avg_task_time
    capacity_per_bot = available_seconds * target_utilization
    return _math.ceil(total_work_seconds / capacity_per_bot)


def calculate_utilization_gap(current_util: float, target_util: float) -> float:
    """Returns how far current utilization is above (positive) or below (negative) target."""
    return round(current_util - target_util, 2)


def calculate_cost_per_task(total_cost: float, tasks_completed: int) -> float:
    """Returns the unit cost per successfully completed task."""
    if tasks_completed == 0:
        return 0.0
    return round(total_cost / tasks_completed, 4)


def calculate_roi(annual_savings: float, implementation_cost: float) -> float:
    """Returns return on investment as a percentage."""
    if implementation_cost == 0:
        return 0.0
    return round(((annual_savings - implementation_cost) / implementation_cost) * 100, 2)


def calculate_payback_months(implementation_cost: float, monthly_savings: float) -> float:
    """Returns how many months until the implementation cost is recovered."""
    if monthly_savings == 0:
        return float('inf')
    return round(implementation_cost / monthly_savings, 1)


def poisson_arrivals(avg_rate: float, time_window: float) -> int:
    """
    Generates a Poisson-distributed random task count.
    avg_rate: average tasks per unit time
    time_window: duration in same unit as avg_rate
    Uses Knuth's algorithm for Poisson sampling.
    """
    lam = avg_rate * time_window
    if lam <= 0:
        return 0
    L = _math.exp(-lam)
    k = 0
    p = 1.0
    while p > L:
        k += 1
        p *= _random.random()
    return k - 1
