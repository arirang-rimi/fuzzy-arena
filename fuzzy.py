"""
fuzzy.py - A small Mamdani fuzzy inference engine written from scratch.

Pipeline:  crisp inputs -> FUZZIFY -> RULE EVALUATION (AND = min)
           -> AGGREGATION (max) -> DEFUZZIFY (centroid) -> crisp output
"""


# ---------------------------------------------------------------- membership functions
def trimf(a, b, c):
    """Triangular membership function with feet a, c and peak b."""
    def mu(x):
        if x == b:
            return 1.0
        if a < x < b:
            return (x - a) / (b - a)
        if b < x < c:
            return (c - x) / (c - b)
        return 0.0
    return mu


def trapmf(a, b, c, d):
    """Trapezoidal membership function: rises a->b, flat b..c, falls c->d.
    Use a == b for a left shoulder and c == d for a right shoulder."""
    def mu(x):
        if b <= x <= c:
            return 1.0
        if a < x < b:
            return (x - a) / (b - a)
        if c < x < d:
            return (d - x) / (d - c)
        return 0.0
    return mu


# ---------------------------------------------------------------- linguistic variables
class FuzzyVariable:
    def __init__(self, name, lo, hi):
        self.name, self.lo, self.hi = name, lo, hi
        self.terms = {}          # term name -> membership function
        self.params = {}         # term name -> (kind, numbers) for plotting / report

    def tri(self, term, a, b, c):
        self.terms[term] = trimf(a, b, c)
        self.params[term] = ("tri", (a, b, c))
        return self

    def trap(self, term, a, b, c, d):
        self.terms[term] = trapmf(a, b, c, d)
        self.params[term] = ("trap", (a, b, c, d))
        return self

    def fuzzify(self, x):
        x = max(self.lo, min(self.hi, x))
        return {t: mu(x) for t, mu in self.terms.items()}


class Rule:
    def __init__(self, conditions, output_term):
        self.conditions = conditions          # list of (variable name, term)
        self.output_term = output_term

    def __str__(self):
        cond = " AND ".join(f"{v} is {t}" for v, t in self.conditions)
        return f"IF {cond} THEN aggression is {self.output_term}"


# ---------------------------------------------------------------- inference system
class MamdaniSystem:
    def __init__(self, inputs, output, rules, resolution=201):
        self.inputs = {v.name: v for v in inputs}
        self.output = output
        self.rules = rules
        self.resolution = resolution

    def infer(self, **values):
        # 1. Fuzzification
        fuzz = {name: var.fuzzify(values[name]) for name, var in self.inputs.items()}

        # 2. Rule evaluation: firing strength = min of antecedent degrees (fuzzy AND)
        activations = [(r, min(fuzz[v][t] for v, t in r.conditions)) for r in self.rules]

        # 3. Aggregation: each output term is clipped at the strongest rule pointing to it
        clip = {t: 0.0 for t in self.output.terms}
        for r, s in activations:
            clip[r.output_term] = max(clip[r.output_term], s)

        # 4. Defuzzification: centroid of the aggregated output shape
        lo, hi, n = self.output.lo, self.output.hi, self.resolution
        num = den = 0.0
        for i in range(n):
            x = lo + (hi - lo) * i / (n - 1)
            mu = max(min(clip[t], f(x)) for t, f in self.output.terms.items())
            num += x * mu
            den += mu
        crisp = num / den if den > 0 else (lo + hi) / 2

        return crisp, {"fuzzified": fuzz, "activations": activations, "clip": clip}


# ---------------------------------------------------------------- the enemy "brain"
def build_enemy_brain():
    health = (FuzzyVariable("health", 0, 100)
              .trap("low", 0, 0, 20, 45)
              .tri("medium", 25, 50, 75)
              .trap("high", 55, 80, 100, 100))

    distance = (FuzzyVariable("distance", 0, 700)
                .trap("near", 0, 0, 100, 220)
                .tri("medium", 150, 300, 450)
                .trap("far", 380, 520, 700, 700))

    player_health = (FuzzyVariable("player_health", 0, 100)
                     .trap("weak", 0, 0, 20, 45)
                     .tri("medium", 25, 50, 75)
                     .trap("strong", 55, 80, 100, 100))

    aggression = (FuzzyVariable("aggression", 0, 100)
                  .trap("flee", 0, 0, 15, 40)
                  .tri("cautious", 30, 50, 70)
                  .trap("aggressive", 60, 85, 100, 100))

    R = Rule
    rules = [
        R([("health", "low"), ("distance", "near")], "flee"),
        R([("health", "low"), ("distance", "medium")], "flee"),
        R([("health", "low"), ("distance", "far")], "cautious"),
        R([("health", "low"), ("player_health", "strong")], "flee"),
        R([("health", "low"), ("player_health", "weak")], "aggressive"),
        R([("health", "medium"), ("distance", "medium")], "cautious"),
        R([("health", "medium"), ("player_health", "strong")], "cautious"),
        R([("health", "medium"), ("player_health", "weak")], "aggressive"),
        R([("health", "medium"), ("distance", "far")], "aggressive"),
        R([("health", "high"), ("distance", "near")], "aggressive"),
        R([("health", "high"), ("distance", "far")], "aggressive"),
        R([("health", "high"), ("player_health", "weak")], "aggressive"),
        R([("health", "high"), ("player_health", "strong"), ("distance", "medium")], "cautious"),
    ]
    return MamdaniSystem([health, distance, player_health], aggression, rules)


if __name__ == "__main__":
    brain = build_enemy_brain()
    for case in [(90, 100, 90), (15, 80, 90), (15, 600, 90), (50, 300, 80), (20, 150, 10), (60, 500, 50)]:
        out, _ = brain.infer(health=case[0], distance=case[1], player_health=case[2])
        print(f"health={case[0]:>3} distance={case[1]:>3} player_health={case[2]:>3} -> aggression={out:5.1f}")
