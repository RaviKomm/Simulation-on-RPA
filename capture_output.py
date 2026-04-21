import sys, random, io

# Capture all output
buf = io.StringIO()
sys.stdout = buf

import simulator

random.seed(42)
normal = simulator.run_scenario(hires=25, scenario_name="Normal Month (25 hires)")
random.seed(99)
spike = simulator.run_scenario(hires=75, scenario_name="Spike Month  (75 hires)")

simulator.print_comparison_table(normal, spike)
simulator.print_bar_chart(normal, spike)
simulator.print_scaling_strategy(normal, spike)

# Get output, filter progress bar lines, write to file
output = buf.getvalue()
sys.stdout = sys.__stdout__
lines = [l for l in output.split('\n') if 'Simulating' not in l]
clean = '\n'.join(lines)

with open('C:/dev/RPA/week 5/sim_result.txt', 'w', encoding='utf-8') as f:
    f.write(clean)

print("Done. Output written to sim_result.txt")
