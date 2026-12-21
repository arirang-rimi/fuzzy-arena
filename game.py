"""
Fuzzy Arena - CSE440 project prototype.

Enemies decide how to behave using a Mamdani fuzzy controller (see fuzzy.py).
Inputs : own health, distance to player, player health
Output : aggression (0-100) ->  FLEE (<35) | KITE (35-65) | CHARGE (>65)

Controls:  WASD move
           ARROW KEYS shoot in that direction (diagonals work)
           SPACE or hold mouse click: shoot toward the cursor
           TAB toggle fuzzy debug panel (inspects the enemy nearest your cursor)
           C  switch FUZZY <-> CRISP (if-else baseline) and restart
           R  restart          ESC quit
Each finished run is appended to results.csv so you can compare both modes.
"""
import csv
import math
import os
import random
import sys

import pygame

from fuzzy import build_enemy_brain

W, H = 960, 640
FLEE, KITE, CHARGE = "FLEE", "KITE", "CHARGE"
STATE_COLOR = {FLEE: (80, 150, 255), KITE: (240, 200, 60), CHARGE: (235, 70, 70)}
SHORT = {"health": "hp", "distance": "dist", "player_health": "p_hp"}
RESULTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.csv")


def clamp(v, a, b):
    return max(a, min(b, v))


def unit(dx, dy):
    d = math.hypot(dx, dy)
    return (dx / d, dy / d, d) if d > 1e-6 else (0.0, 0.0, 0.0)


def state_from(aggr):
    return FLEE if aggr < 35 else KITE if aggr < 65 else CHARGE


def crisp_brain(hp, dist, php):
    """Baseline hand-written if-else controller, used for comparison in the report."""
    if hp < 35:
        return 15.0 if dist < 300 else 50.0
    if php < 35 or dist > 400:
        return 85.0
    return 50.0


class Bullet:
    def __init__(self, x, y, vx, vy, dmg, friendly):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.dmg, self.friendly, self.alive = dmg, friendly, True


class Player:
    R = 14

    def __init__(self):
        self.x, self.y, self.hp, self.cd = W / 2, H / 2, 100.0, 0.0


class Enemy:
    R = 13

    def __init__(self, x, y):
        self.x, self.y, self.hp = x, y, 100.0
        self.aggr, self.state, self.info = 50.0, KITE, None
        self.think_cd = random.uniform(0, 0.2)
        self.fire_cd = random.uniform(1.5, 2.5)
        self.orbit = random.choice((-1, 1))


class Game:
    def __init__(self, mode="fuzzy"):
        self.brain = build_enemy_brain()
        self.mode = mode
        self.reset()

    def reset(self):
        self.player = Player()
        self.enemies, self.bullets = [], []
        self.wave = self.kills = 0
        self.t = 0.0
        self.over = False
        self.state_time = {FLEE: 0.0, KITE: 0.0, CHARGE: 0.0}
        self.next_wave()

    def next_wave(self):
        self.wave += 1
        p = self.player
        for _ in range(1 + self.wave):
            while True:
                x, y = random.uniform(30, W - 30), random.uniform(30, H - 30)
                if math.hypot(x - p.x, y - p.y) > 320:
                    break
            self.enemies.append(Enemy(x, y))

    # ------------------------------------------------------------ AI decision
    def think(self, e, dist):
        p = self.player
        if self.mode == "fuzzy":
            e.aggr, e.info = self.brain.infer(health=e.hp, distance=dist, player_health=p.hp)
        else:
            e.aggr, e.info = crisp_brain(e.hp, dist, p.hp), None
        e.state = state_from(e.aggr)

    # ------------------------------------------------------------ simulation step
    def update(self, dt, move, aim, shooting):
        if self.over:
            return
        self.t += dt
        p = self.player

        # player
        mx, my, m = unit(*move)
        p.x = clamp(p.x + mx * 260 * dt, p.R, W - p.R)
        p.y = clamp(p.y + my * 260 * dt, p.R, H - p.R)
        p.cd -= dt
        if shooting and p.cd <= 0:
            ux, uy, _ = unit(aim[0] - p.x, aim[1] - p.y)
            if ux or uy:
                self.bullets.append(Bullet(p.x, p.y, ux * 600, uy * 600, 25, True))
                p.cd = 0.17

        # enemies
        for e in self.enemies:
            ux, uy, dist = unit(p.x - e.x, p.y - e.y)
            e.think_cd -= dt
            if e.think_cd <= 0:
                self.think(e, dist)
                e.think_cd = 0.2
            self.state_time[e.state] += dt

            if e.state == CHARGE:
                vx, vy, speed, interval = ux, uy, 135, 1.3
            elif e.state == KITE:
                radial = clamp((dist - 260) / 120, -1, 1)
                tx, ty = -uy * e.orbit, ux * e.orbit
                vx, vy, _ = unit(ux * radial + tx * 0.8, uy * radial + ty * 0.8)
                speed, interval = 105, 1.9
            else:  # FLEE: run away and regenerate
                vx, vy, speed, interval = -ux, -uy, 145, None
                e.hp = min(100.0, e.hp + 5 * dt)

            nx, ny = e.x + vx * speed * dt, e.y + vy * speed * dt
            if not (e.R <= nx <= W - e.R and e.R <= ny <= H - e.R):
                e.orbit *= -1  # bounce the strafe direction off walls
            e.x, e.y = clamp(nx, e.R, W - e.R), clamp(ny, e.R, H - e.R)

            if dist < e.R + p.R + 2:
                p.hp -= 18 * dt  # melee contact damage

            e.fire_cd -= dt
            if interval and e.fire_cd <= 0 and dist < 550:
                ang = math.atan2(uy, ux) + random.uniform(-0.12, 0.12)
                self.bullets.append(Bullet(e.x, e.y, math.cos(ang) * 260, math.sin(ang) * 260, 4, False))
                e.fire_cd = interval

        # bullets
        for b in self.bullets:
            b.x += b.vx * dt
            b.y += b.vy * dt
            if not (0 <= b.x <= W and 0 <= b.y <= H):
                b.alive = False
                continue
            if b.friendly:
                for e in self.enemies:
                    if math.hypot(b.x - e.x, b.y - e.y) < e.R + 3:
                        e.hp -= b.dmg
                        b.alive = False
                        break
            elif math.hypot(b.x - p.x, b.y - p.y) < p.R + 3:
                p.hp -= b.dmg
                b.alive = False
        self.bullets = [b for b in self.bullets if b.alive]

        alive = [e for e in self.enemies if e.hp > 0]
        self.kills += len(self.enemies) - len(alive)
        self.enemies = alive
        if not self.enemies:
            self.next_wave()

        if p.hp <= 0:
            p.hp = 0
            self.over = True
            self.log_result()

    def log_result(self):
        new = not os.path.exists(RESULTS)
        total = sum(self.state_time.values()) or 1
        with open(RESULTS, "a", newline="") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["mode", "wave", "kills", "survived_s", "flee_pct", "kite_pct", "charge_pct"])
            w.writerow([self.mode, self.wave, self.kills, round(self.t, 1),
                        *(round(100 * self.state_time[s] / total, 1) for s in (FLEE, KITE, CHARGE))])


# ------------------------------------------------------------------ rendering
def draw(screen, game, font, small, debug, mouse):
    screen.fill((18, 20, 28))
    for x in range(0, W, 40):
        pygame.draw.line(screen, (26, 29, 40), (x, 0), (x, H))
    for y in range(0, H, 40):
        pygame.draw.line(screen, (26, 29, 40), (0, y), (W, y))

    p = game.player
    for b in game.bullets:
        pygame.draw.circle(screen, (180, 255, 180) if b.friendly else (255, 140, 120), (int(b.x), int(b.y)), 3)

    target = min(game.enemies, key=lambda e: math.hypot(e.x - mouse[0], e.y - mouse[1]), default=None)
    for e in game.enemies:
        c = STATE_COLOR[e.state]
        pygame.draw.circle(screen, c, (int(e.x), int(e.y)), e.R)
        if debug and e is target:
            pygame.draw.circle(screen, (255, 255, 255), (int(e.x), int(e.y)), e.R + 5, 1)
        bx, by = int(e.x - 16), int(e.y - e.R - 9)
        pygame.draw.rect(screen, (60, 60, 60), (bx, by, 32, 4))
        pygame.draw.rect(screen, (90, 220, 110), (bx, by, int(32 * e.hp / 100), 4))
        screen.blit(small.render(f"{e.aggr:.0f}", True, c), (e.x - 8, e.y + e.R + 2))

    ux, uy, _ = unit(mouse[0] - p.x, mouse[1] - p.y)
    pygame.draw.line(screen, (200, 255, 200), (p.x, p.y), (p.x + ux * 22, p.y + uy * 22), 3)
    pygame.draw.circle(screen, (120, 230, 140), (int(p.x), int(p.y)), p.R)

    # HUD
    hud = f"Mode: {game.mode.upper()}   Wave {game.wave}   Kills {game.kills}   Time {game.t:.0f}s"
    screen.blit(font.render(hud, True, (230, 230, 230)), (12, 10))
    pygame.draw.rect(screen, (70, 30, 30), (12, 34, 200, 10))
    pygame.draw.rect(screen, (90, 220, 110), (12, 34, int(2 * p.hp), 10))
    screen.blit(small.render("WASD move   ARROWS shoot   TAB debug   C mode   R restart", True, (130, 130, 150)), (12, 50))
    lx = 12
    for s in (FLEE, KITE, CHARGE):
        pygame.draw.circle(screen, STATE_COLOR[s], (lx + 5, H - 16), 5)
        screen.blit(small.render(s, True, (200, 200, 200)), (lx + 14, H - 23))
        lx += 80

    if debug and target:
        draw_debug(screen, game, target, font, small)

    if game.over:
        ov = pygame.Surface((W, H), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 170))
        screen.blit(ov, (0, 0))
        for i, line in enumerate([f"GAME OVER  ({game.mode.upper()} enemies)",
                                  f"Wave {game.wave}   Kills {game.kills}   Survived {game.t:.1f}s",
                                  "Result saved to results.csv",
                                  "R: restart    C: switch mode"]):
            surf = font.render(line, True, (240, 240, 240))
            screen.blit(surf, (W / 2 - surf.get_width() / 2, H / 2 - 50 + i * 28))


def draw_debug(screen, game, e, font, small):
    px, pw = W - 372, 362
    panel = pygame.Surface((pw, 318), pygame.SRCALPHA)
    panel.fill((10, 12, 20, 185))
    screen.blit(panel, (px, 10))
    x, y = px + 10, 18

    def line(text, color=(220, 220, 220), f=small, dy=17):
        nonlocal y
        screen.blit(f.render(text, True, color), (x, y))
        y += dy

    line("FUZZY INSPECTOR", (255, 255, 255), font, 24)
    if e.info is None:
        line("Crisp mode: plain if-else rules,", (200, 200, 200))
        line("no degrees of membership.", (200, 200, 200))
        line(f"aggression = {e.aggr:.0f}  ->  {e.state}", STATE_COLOR[e.state])
        return

    line("1. Fuzzification", (150, 200, 255))
    for var, degrees in e.info["fuzzified"].items():
        parts = "  ".join(f"{t}:{d:.2f}" for t, d in degrees.items())
        line(f"  {var}: {parts}", (200, 200, 200))
    y += 4
    line("2. Fired rules (strength = min)", (150, 200, 255))
    fired = sorted((a for a in e.info["activations"] if a[1] > 0), key=lambda a: -a[1])[:7]
    for r, s in fired:
        cond = " & ".join(f"{SHORT[v]}={t}" for v, t in r.conditions)
        line(f"  {s:.2f}  {cond} -> {r.output_term}", (200, 200, 200))
    if not fired:
        line("  (none)")
    y += 4
    line("3. Aggregation (max per term)", (150, 200, 255))
    line("  " + "  ".join(f"{t}:{v:.2f}" for t, v in e.info["clip"].items()), (200, 200, 200))
    y += 4
    line("4. Centroid defuzzification", (150, 200, 255))
    line(f"  aggression = {e.aggr:.1f}  ->  {e.state}", STATE_COLOR[e.state], font, 22)


def main():
    pygame.init()
    screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption("Fuzzy Arena - CSE440")
    clock = pygame.time.Clock()
    font, small = pygame.font.Font(None, 24), pygame.font.Font(None, 18)
    game, debug = Game("fuzzy"), True

    while True:
        dt = min(clock.tick(60) / 1000, 0.05)
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT or (ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE):
                pygame.quit()
                sys.exit()
            if ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_TAB:
                    debug = not debug
                elif ev.key == pygame.K_r:
                    game.reset()
                elif ev.key == pygame.K_c:
                    game = Game("crisp" if game.mode == "fuzzy" else "fuzzy")

        k = pygame.key.get_pressed()
        move = (k[pygame.K_d] - k[pygame.K_a], k[pygame.K_s] - k[pygame.K_w])
        mouse = pygame.mouse.get_pos()
        # arrow keys shoot in that direction; SPACE / mouse click shoot at the cursor
        sx = k[pygame.K_RIGHT] - k[pygame.K_LEFT]
        sy = k[pygame.K_DOWN] - k[pygame.K_UP]
        if sx or sy:
            aim, shooting = (game.player.x + sx * 100, game.player.y + sy * 100), True
        else:
            aim, shooting = mouse, pygame.mouse.get_pressed()[0] or k[pygame.K_SPACE]
        game.update(dt, move, aim, shooting)
        draw(screen, game, font, small, debug, mouse)
        pygame.display.flip()


if __name__ == "__main__":
    main()
