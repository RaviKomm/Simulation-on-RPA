import unittest
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import calculations


class TestCalculations(unittest.TestCase):
    # --- Success & Failure Rate ---
    def test_success_rate_normal(self):
        self.assertEqual(calculations.calculate_success_rate(95, 100), 95.0)

    def test_success_rate_zero_total(self):
        self.assertEqual(calculations.calculate_success_rate(0, 0), 0.0)

    def test_success_rate_perfect(self):
        self.assertEqual(calculations.calculate_success_rate(200, 200), 100.0)

    def test_failure_rate_normal(self):
        self.assertEqual(calculations.calculate_failure_rate(5, 100), 5.0)

    def test_failure_rate_zero_total(self):
        self.assertEqual(calculations.calculate_failure_rate(0, 0), 0.0)

    # --- Avg Processing Time ---
    def test_avg_processing_time_normal(self):
        self.assertEqual(calculations.calculate_avg_processing_time([30, 60, 90]), 60.0)

    def test_avg_processing_time_empty(self):
        self.assertEqual(calculations.calculate_avg_processing_time([]), 0.0)

    def test_avg_processing_time_single(self):
        self.assertEqual(calculations.calculate_avg_processing_time([45.0]), 45.0)

    # --- Std Deviation ---
    def test_std_deviation_normal(self):
        result = calculations.calculate_std_deviation([30, 60, 90])
        self.assertAlmostEqual(result, 30.0, places=1)

    def test_std_deviation_too_few(self):
        self.assertEqual(calculations.calculate_std_deviation([60]), 0.0)

    def test_std_deviation_empty(self):
        self.assertEqual(calculations.calculate_std_deviation([]), 0.0)

    # --- Throughput ---
    def test_throughput_normal(self):
        # 100 tasks in 3600s = 100 tasks/hour
        self.assertEqual(calculations.calculate_throughput(100, 3600), 100.0)

    def test_throughput_zero_duration(self):
        self.assertEqual(calculations.calculate_throughput(100, 0), 0.0)

    # --- Queue & Backlog ---
    def test_queue_backlog_normal(self):
        self.assertEqual(calculations.calculate_queue_backlog(200, 150), 50)

    def test_queue_backlog_zero(self):
        self.assertEqual(calculations.calculate_queue_backlog(200, 200), 0)

    def test_queue_backlog_no_negative(self):
        self.assertEqual(calculations.calculate_queue_backlog(100, 120), 0)

    def test_peak_queue_depth_normal(self):
        self.assertEqual(calculations.calculate_peak_queue_depth([2, 8, 31, 15, 4]), 31)

    def test_peak_queue_depth_empty(self):
        self.assertEqual(calculations.calculate_peak_queue_depth([]), 0)

    def test_estimated_completion_time_normal(self):
        self.assertEqual(calculations.calculate_estimated_completion_time(100, 50.0), 7200.0)

    def test_estimated_completion_time_zero_throughput(self):
        result = calculations.calculate_estimated_completion_time(100, 0)
        self.assertEqual(result, float('inf'))

    # --- Bot Health ---
    def test_bot_utilization_normal(self):
        self.assertEqual(calculations.calculate_bot_utilization(600, 1000), 60.0)

    def test_bot_utilization_zero_total(self):
        self.assertEqual(calculations.calculate_bot_utilization(0, 0), 0.0)

    def test_bot_utilization_full(self):
        self.assertEqual(calculations.calculate_bot_utilization(1000, 1000), 100.0)

    def test_bot_idle_time_normal(self):
        self.assertEqual(calculations.calculate_bot_idle_time(400, 1000), 40.0)

    def test_bot_idle_time_zero_total(self):
        self.assertEqual(calculations.calculate_bot_idle_time(0, 0), 0.0)

    def test_avg_bot_utilization_normal(self):
        self.assertEqual(calculations.calculate_avg_bot_utilization([60.0, 80.0, 100.0]), 80.0)

    def test_avg_bot_utilization_empty(self):
        self.assertEqual(calculations.calculate_avg_bot_utilization([]), 0.0)

    # --- Retry Analysis ---
    def test_retry_rate_normal(self):
        self.assertEqual(calculations.calculate_retry_rate(8, 200), 4.0)

    def test_retry_rate_zero(self):
        self.assertEqual(calculations.calculate_retry_rate(0, 200), 0.0)

    def test_retry_rate_zero_total(self):
        self.assertEqual(calculations.calculate_retry_rate(0, 0), 0.0)

    def test_retry_success_rate_normal(self):
        self.assertEqual(calculations.calculate_retry_success_rate(6, 8), 75.0)

    def test_retry_success_rate_zero_retries(self):
        self.assertEqual(calculations.calculate_retry_success_rate(0, 0), 0.0)

    # --- Department Breakdown ---
    def test_dept_workload_share_normal(self):
        self.assertEqual(calculations.calculate_dept_workload_share(75, 200), 37.5)

    def test_dept_workload_share_zero_total(self):
        self.assertEqual(calculations.calculate_dept_workload_share(0, 0), 0.0)

    def test_dept_success_rate_normal(self):
        self.assertEqual(calculations.calculate_dept_success_rate(97, 100), 97.0)

    def test_dept_success_rate_zero(self):
        self.assertEqual(calculations.calculate_dept_success_rate(0, 0), 0.0)

    # --- Scaling & ROI ---
    def test_required_bots_normal(self):
        result = calculations.calculate_required_bots(200, 60, 864000, 0.80)
        self.assertGreaterEqual(result, 1)

    def test_required_bots_spike(self):
        # Use 7200s window so ceil(200*60/5760)=3 vs ceil(600*60/5760)=7
        result_spike = calculations.calculate_required_bots(600, 60, 7200, 0.80)
        result_normal = calculations.calculate_required_bots(200, 60, 7200, 0.80)
        self.assertGreater(result_spike, result_normal)

    def test_required_bots_zero_available(self):
        self.assertEqual(calculations.calculate_required_bots(200, 60, 0, 0.80), 0)

    def test_utilization_gap_over(self):
        self.assertEqual(calculations.calculate_utilization_gap(95.0, 80.0), 15.0)

    def test_utilization_gap_under(self):
        self.assertEqual(calculations.calculate_utilization_gap(60.0, 80.0), -20.0)

    def test_cost_per_task_normal(self):
        self.assertEqual(calculations.calculate_cost_per_task(100.0, 200), 0.5)

    def test_cost_per_task_zero_tasks(self):
        self.assertEqual(calculations.calculate_cost_per_task(100.0, 0), 0.0)

    def test_roi_positive(self):
        self.assertEqual(calculations.calculate_roi(50000, 20000), 150.0)

    def test_roi_zero_cost(self):
        self.assertEqual(calculations.calculate_roi(50000, 0), 0.0)

    def test_payback_months_normal(self):
        self.assertEqual(calculations.calculate_payback_months(20000, 2500), 8.0)

    def test_payback_months_zero_savings(self):
        self.assertEqual(calculations.calculate_payback_months(20000, 0), float('inf'))

    # --- Poisson Arrivals ---
    def test_poisson_arrivals_returns_int(self):
        result = calculations.poisson_arrivals(5.0, 1.0)
        self.assertIsInstance(result, int)

    def test_poisson_arrivals_nonnegative(self):
        for _ in range(20):
            result = calculations.poisson_arrivals(3.0, 1.0)
            self.assertGreaterEqual(result, 0)


if __name__ == '__main__':
    unittest.main()
