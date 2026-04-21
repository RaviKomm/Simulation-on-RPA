import sys, random
sys.stdout.reconfigure(encoding='utf-8')
import simulator

random.seed(42)
normal = simulator.run_scenario(hires=25, scenario_name="Normal Month (25 hires)")
random.seed(99)
spike = simulator.run_scenario(hires=75, scenario_name="Spike Month  (75 hires)")

simulator.print_comparison_table(normal, spike)
simulator.print_bar_chart(normal, spike)
simulator.print_scaling_strategy(normal, spike)
