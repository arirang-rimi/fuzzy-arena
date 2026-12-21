"""Plot every membership function to membership_functions.png (for the report)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from fuzzy import build_enemy_brain

brain = build_enemy_brain()
variables = list(brain.inputs.values()) + [brain.output]
fig, axes = plt.subplots(len(variables), 1, figsize=(7, 2.3 * len(variables)))
for ax, var in zip(axes, variables):
    xs = [var.lo + (var.hi - var.lo) * i / 400 for i in range(401)]
    for term, mu in var.terms.items():
        ax.plot(xs, [mu(x) for x in xs], label=term, linewidth=2)
    ax.set_title(var.name + (" (output)" if var is brain.output else " (input)"))
    ax.set_ylim(-0.05, 1.1)
    ax.set_ylabel("membership")
    ax.legend(loc="center right", fontsize=8)
plt.tight_layout()
plt.savefig("membership_functions.png", dpi=150)
print("saved membership_functions.png")
