from __future__ import annotations

import math
import random
import sys
from array import array
from collections import deque
from pathlib import Path

import pygame

WINDOW_WIDTH = 800
WINDOW_HEIGHT = 640
CELL_SIZE = 28
GRID_WIDTH = 26
GRID_HEIGHT = 18
BOARD_WIDTH = GRID_WIDTH * CELL_SIZE
BOARD_HEIGHT = GRID_HEIGHT * CELL_SIZE
BOARD_X = (WINDOW_WIDTH - BOARD_WIDTH) // 2
BOARD_Y = 96
BOARD_RECT = pygame.Rect(BOARD_X, BOARD_Y, BOARD_WIDTH, BOARD_HEIGHT)

SPEED = 8.0

HIGH_SCORE_FILE = Path(__file__).resolve().parent / "highscore.txt"

UP = (0, -1)
DOWN = (0, 1)
LEFT = (-1, 0)
RIGHT = (1, 0)
OPPOSITE = {UP: DOWN, DOWN: UP, LEFT: RIGHT, RIGHT: LEFT}

KEY_DIRECTIONS = {
    pygame.K_UP: UP,
    pygame.K_w: UP,
    pygame.K_DOWN: DOWN,
    pygame.K_s: DOWN,
    pygame.K_LEFT: LEFT,
    pygame.K_a: LEFT,
    pygame.K_RIGHT: RIGHT,
    pygame.K_d: RIGHT,
}

BG_TOP = (20, 31, 24)
BG_BOTTOM = (7, 12, 9)
FRAME_DARK = (61, 41, 24)
FRAME_MID = (108, 74, 42)
FRAME_LIGHT = (142, 102, 60)
TEXT_MAIN = (245, 248, 235)
TEXT_MUTED = (152, 181, 150)
TEXT_GOLD = (255, 214, 96)
SNAKE_HEAD = (104, 208, 94)
SNAKE_TAIL = (40, 124, 54)
SNAKE_OUTLINE = (19, 54, 27)
SNAKE_SHADOW = (15, 37, 20)
SNAKE_PATTERN = (40, 111, 47)
TONGUE_COLOR = (226, 72, 84)

RED_APPLE = ((122, 22, 26), (194, 38, 34), (255, 170, 140), (96, 62, 32), (42, 112, 48), (88, 164, 70))


def lerp_color(first, second, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(a + (b - a) * t) for a, b in zip(first, second))


def draw_text(surface, text, font, color, pos, anchor="topleft", shadow=True):
    image = font.render(text, True, color)
    rect = image.get_rect(**{anchor: pos})
    if shadow:
        shade = font.render(text, True, (0, 0, 0))
        surface.blit(shade, rect.move(2, 2))
    surface.blit(image, rect)
    return rect


def draw_apple(surface, cx, cy, radius, palette):
    dark, base, highlight, stem, leaf, leaf_light = palette
    r = radius

    pygame.draw.ellipse(surface, (15, 43, 22), (int(cx - r * 0.95), int(cy + r * 0.62), int(r * 1.9), int(r * 0.55)))

    pygame.draw.circle(surface, dark, (int(cx - r * 0.33), int(cy + r * 0.10)), max(1, int(r * 0.72)))
    pygame.draw.circle(surface, dark, (int(cx + r * 0.33), int(cy + r * 0.10)), max(1, int(r * 0.72)))
    pygame.draw.circle(surface, base, (int(cx - r * 0.28), int(cy + r * 0.02)), max(1, int(r * 0.67)))
    pygame.draw.circle(surface, base, (int(cx + r * 0.28), int(cy + r * 0.02)), max(1, int(r * 0.67)))
    pygame.draw.ellipse(surface, base, (int(cx - r * 0.78), int(cy - r * 0.55), max(2, int(r * 1.56)), max(2, int(r * 1.38))))
    pygame.draw.ellipse(surface, dark, (int(cx - r * 0.35), int(cy + r * 0.48), max(1, int(r * 0.82)), max(1, int(r * 0.30))))

    hl = pygame.Rect(0, 0, max(2, int(r * 0.52)), max(1, int(r * 0.32)))
    hl.center = (int(cx - r * 0.32), int(cy - r * 0.31))
    pygame.draw.ellipse(surface, highlight, hl)

    pygame.draw.line(
        surface,
        stem,
        (int(cx), int(cy - r * 0.78)),
        (int(cx + r * 0.10), int(cy - r * 1.10)),
        max(2, int(r * 0.16)),
    )

    leaf_points = [
        (int(cx + r * 0.10), int(cy - r * 0.88)),
        (int(cx + r * 0.50), int(cy - r * 1.20)),
        (int(cx + r * 0.92), int(cy - r * 0.96)),
        (int(cx + r * 0.52), int(cy - r * 0.68)),
    ]
    pygame.draw.polygon(surface, leaf, leaf_points)
    pygame.draw.line(surface, leaf_light, leaf_points[0], leaf_points[2], max(1, int(r * 0.12)))


class SoundManager:
    def __init__(self):
        self.enabled = False
        self.sounds = {}
        self.rate = 22050
        self.channels = 1

        try:
            info = pygame.mixer.get_init()
            if info is None:
                pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
                info = pygame.mixer.get_init()
            if not info or info[1] != -16:
                return

            self.rate, _, self.channels = info
            self.sounds = {
                "eat": self._make([(520, 780, 0.11, 0.34)]),
                "win": self._make([(620, 620, 0.07, 0.26), (830, 830, 0.07, 0.26), (1060, 1280, 0.18, 0.30)]),
                "game_over": self._make([(330, 105, 0.55, 0.34)]),
            }
            self.enabled = True
        except Exception:
            self.enabled = False

    def _make(self, notes):
        samples = array("h")
        rate = self.rate
        for start_freq, end_freq, duration, volume in notes:
            count = max(1, int(rate * duration))
            phase = 0.0
            attack_len = max(1, int(rate * 0.008))
            for i in range(count):
                t = i / count
                freq = start_freq + (end_freq - start_freq) * t
                phase += 2.0 * math.pi * freq / rate
                envelope = min(1.0, i / attack_len) * ((1.0 - t) ** 1.7)
                sample = int(32767 * volume * envelope * math.sin(phase))
                samples.append(sample)
                if self.channels == 2:
                    samples.append(sample)
        return pygame.mixer.Sound(buffer=samples.tobytes())

    def play(self, name):
        if not self.enabled:
            return
        sound = self.sounds.get(name)
        if sound is not None:
            sound.play()


class Particle:
    __slots__ = ("x", "y", "vx", "vy", "life", "max_life", "color", "size")

    def __init__(self, x, y, vx, vy, life, color, size):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.life = life
        self.max_life = life
        self.color = color
        self.size = size

    def update(self, dt):
        self.life -= dt
        if self.life <= 0:
            return False
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vy += 460.0 * dt
        return True


class Snake:
    def __init__(self):
        self.reset()

    def reset(self):
        start_x = GRID_WIDTH // 2
        start_y = GRID_HEIGHT // 2
        self.body = [
            (start_x, start_y),
            (start_x - 1, start_y),
            (start_x - 2, start_y),
        ]
        self.direction = RIGHT
        self.turn_queue = deque()
        self.grow_pending = 0

    def queue_direction(self, new_direction):
        if len(self.turn_queue) >= 2:
            return False
        reference = self.turn_queue[-1] if self.turn_queue else self.direction
        if new_direction == reference or new_direction == OPPOSITE.get(reference):
            return False
        self.turn_queue.append(new_direction)
        return True

    def step(self):
        if self.turn_queue:
            self.direction = self.turn_queue.popleft()

        head_x, head_y = self.body[0]
        dir_x, dir_y = self.direction
        next_x = (head_x + dir_x) % GRID_WIDTH
        next_y = (head_y + dir_y) % GRID_HEIGHT

        growing = self.grow_pending > 0
        occupied = self.body if growing else self.body[:-1]
        if (next_x, next_y) in occupied:
            return "self"

        self.body.insert(0, (next_x, next_y))
        if growing:
            self.grow_pending -= 1
        else:
            self.body.pop()
        return None


class Food:
    def __init__(self):
        self.position = None

    def spawn(self, snake_body):
        occupied = set(snake_body)
        free = [
            (x, y)
            for y in range(GRID_HEIGHT)
            for x in range(GRID_WIDTH)
            if (x, y) not in occupied
        ]
        if not free:
            self.position = None
            return False
        self.position = random.choice(free)
        return True


class SnakeGame:
    def __init__(self):
        pygame.mixer.pre_init(22050, -16, 1, 512)
        pygame.init()
        pygame.display.set_caption("Snake — Wrap-Around Classic Rules")
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        self.clock = pygame.time.Clock()

        self.font_label = pygame.font.SysFont("dejavusans", 13, bold=True)
        self.font_small = pygame.font.SysFont("dejavusans", 16, bold=True)
        self.font_value = pygame.font.SysFont("dejavusans", 28, bold=True)
        self.font_mid = pygame.font.SysFont("dejavusans", 24, bold=True)
        self.font_big = pygame.font.SysFont("dejavusans", 48, bold=True)

        self.background = self._build_background()
        self.effects = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
        self.snake_pad = CELL_SIZE * 2
        self.snake_layer = pygame.Surface(
            (BOARD_WIDTH + self.snake_pad * 2, BOARD_HEIGHT + self.snake_pad * 2),
            pygame.SRCALPHA,
        )
        self.high_score = self._load_high_score()
        self.sounds = SoundManager()
        self.anim_time = 0.0
        self.reset_game()

    def _load_high_score(self):
        try:
            return max(0, int(HIGH_SCORE_FILE.read_text(encoding="utf-8").strip() or "0"))
        except (OSError, ValueError):
            return 0

    def _save_high_score(self):
        try:
            HIGH_SCORE_FILE.write_text(str(self.high_score), encoding="utf-8")
        except OSError:
            pass

    def _build_background(self):
        rng = random.Random(11)
        surface = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT)).convert()

        for y in range(WINDOW_HEIGHT):
            t = y / (WINDOW_HEIGHT - 1)
            color = tuple(int(a + (b - a) * t) for a, b in zip(BG_TOP, BG_BOTTOM))
            pygame.draw.line(surface, color, (0, y), (WINDOW_WIDTH, y))

        shadow = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
        pygame.draw.rect(shadow, (0, 0, 0, 95), BOARD_RECT.inflate(34, 34).move(0, 9), border_radius=22)
        surface.blit(shadow, (0, 0))

        outer = BOARD_RECT.inflate(28, 28)
        pygame.draw.rect(surface, FRAME_DARK, outer, border_radius=20)
        pygame.draw.rect(surface, FRAME_MID, outer.inflate(-6, -6), 3, border_radius=16)
        pygame.draw.rect(surface, FRAME_LIGHT, outer.inflate(-14, -14), 1, border_radius=12)

        for gy in range(GRID_HEIGHT):
            for gx in range(GRID_WIDTH):
                rect = pygame.Rect(
                    BOARD_X + gx * CELL_SIZE,
                    BOARD_Y + gy * CELL_SIZE,
                    CELL_SIZE,
                    CELL_SIZE,
                )
                checker = 3 if (gx + gy) % 2 else 0
                r = 35 + rng.randint(-4, 4) + checker
                g = 94 + rng.randint(-6, 6) + checker
                b = 45 + rng.randint(-4, 4)
                pygame.draw.rect(surface, (r, g, b), rect)
                for _ in range(3):
                    px = rect.x + rng.randint(2, CELL_SIZE - 2)
                    py = rect.y + rng.randint(5, CELL_SIZE - 2)
                    length = rng.randint(3, 7)
                    if rng.random() < 0.6:
                        blade = (min(255, r + 16), min(255, g + 20), min(255, b + 8))
                    else:
                        blade = (max(0, r - 12), max(0, g - 16), max(0, b - 8))
                    pygame.draw.line(
                        surface,
                        blade,
                        (px, py),
                        (px + rng.randint(-2, 2), py - length),
                        1,
                    )

        grid = pygame.Surface((BOARD_WIDTH, BOARD_HEIGHT), pygame.SRCALPHA)
        for x in range(0, BOARD_WIDTH + 1, CELL_SIZE):
            pygame.draw.line(grid, (10, 26, 15, 38), (x, 0), (x, BOARD_HEIGHT))
        for y in range(0, BOARD_HEIGHT + 1, CELL_SIZE):
            pygame.draw.line(grid, (10, 26, 15, 38), (0, y), (BOARD_WIDTH, y))
        surface.blit(grid, BOARD_RECT.topleft)

        pygame.draw.rect(surface, (16, 35, 20), BOARD_RECT, 2)
        pygame.draw.line(surface, (12, 28, 16), (BOARD_X, BOARD_Y), (BOARD_X + BOARD_WIDTH, BOARD_Y), 3)
        pygame.draw.line(surface, (12, 28, 16), (BOARD_X, BOARD_Y), (BOARD_X, BOARD_Y + BOARD_HEIGHT), 3)
        return surface

    def reset_game(self):
        self.snake = Snake()
        self.food = Food()
        self.food.spawn(self.snake.body)
        self.score = 0
        self.apples_eaten = 0
        self.game_over = False
        self.won = False
        self.death_reason = None
        self.paused = False
        self.is_new_best = False
        self.accumulator = 0.0
        self.prev_body = list(self.snake.body)
        self.particles = []

    def current_speed(self):
        return SPEED

    def handle_events(self):
        focus_lost = getattr(pygame, "WINDOWFOCUSLOST", -1)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == focus_lost and not self.game_over:
                self.paused = True
                continue
            if event.type != pygame.KEYDOWN:
                continue

            if event.key in (pygame.K_q, pygame.K_ESCAPE):
                return False
            if event.key == pygame.K_r:
                self.reset_game()
                continue
            if self.game_over:
                continue
            if event.key == pygame.K_SPACE:
                self.paused = not self.paused
                continue
            if self.paused:
                continue

            direction = KEY_DIRECTIONS.get(event.key)
            if direction is not None:
                self.snake.queue_direction(direction)
        return True

    def advance(self, dt):
        if self.paused:
            return

        self.anim_time += dt
        if self.game_over:
            self.particles = [p for p in self.particles if p.update(dt)]
            return

        self.accumulator += dt
        interval = 1.0 / self.current_speed()
        steps = 0

        while self.accumulator >= interval and steps < 5:
            self.accumulator -= interval
            self.step_game()
            steps += 1
            if self.game_over:
                self.accumulator = 0.0
                break
            interval = 1.0 / self.current_speed()

        if steps == 5 and self.accumulator >= interval:
            self.accumulator = 0.0

        self.particles = [p for p in self.particles if p.update(dt)]

    def step_game(self):
        self.prev_body = list(self.snake.body)
        result = self.snake.step()
        if result is not None:
            self.game_over = True
            self.death_reason = result
            self.sounds.play("game_over")
            return

        head = self.snake.body[0]

        if self.food.position is not None and head == self.food.position:
            self._add_score(1)
            self.apples_eaten += 1
            self.snake.grow_pending += 1
            self._spawn_burst(head[0], head[1], RED_APPLE[1:3] + ((255, 214, 180),), 16)
            self.sounds.play("eat")

            if not self.food.spawn(self.snake.body):
                self.game_over = True
                self.won = True
                self.death_reason = "win"
                self.sounds.play("win")
                return

    def _add_score(self, points):
        self.score += points
        if self.score > self.high_score:
            self.high_score = self.score
            self.is_new_best = True
            self._save_high_score()

    def _spawn_burst(self, gx, gy, colors, count):
        cx = BOARD_X + (gx + 0.5) * CELL_SIZE
        cy = BOARD_Y + (gy + 0.5) * CELL_SIZE
        for _ in range(count):
            angle = random.uniform(0.0, math.tau)
            speed = random.uniform(45.0, 170.0)
            self.particles.append(
                Particle(
                    cx,
                    cy,
                    math.cos(angle) * speed,
                    math.sin(angle) * speed - 40.0,
                    random.uniform(0.35, 0.70),
                    random.choice(colors),
                    random.uniform(1.8, 3.8),
                )
            )

    def render_alpha(self):
        if self.game_over:
            return 1.0
        interval = 1.0 / self.current_speed()
        return max(0.0, min(1.0, self.accumulator / interval))

    @staticmethod
    def cell_center(gx, gy):
        return (
            BOARD_X + (gx + 0.5) * CELL_SIZE,
            BOARD_Y + (gy + 0.5) * CELL_SIZE,
        )

    def _snake_points(self, alpha):
        current = self.snake.body
        previous = self.prev_body
        points = []
        for index, (cx, cy) in enumerate(current):
            if previous:
                ox, oy = previous[index] if index < len(previous) else previous[-1]
            else:
                ox, oy = cx, cy
            dx = cx - ox
            dy = cy - oy
            if dx > GRID_WIDTH // 2:
                dx -= GRID_WIDTH
            elif dx < -(GRID_WIDTH // 2):
                dx += GRID_WIDTH
            if dy > GRID_HEIGHT // 2:
                dy -= GRID_HEIGHT
            elif dy < -(GRID_HEIGHT // 2):
                dy += GRID_HEIGHT
            gx = ox + dx * alpha
            gy = oy + dy * alpha
            points.append(
                (
                    (gx + 0.5) * CELL_SIZE + self.snake_pad,
                    (gy + 0.5) * CELL_SIZE + self.snake_pad,
                )
            )
        return points

    def draw_food(self):
        if self.food.position is None:
            return
        gx, gy = self.food.position
        cx, cy = self.cell_center(gx, gy)
        bob = math.sin(self.anim_time * 3.0 + gx * 0.7) * 1.3
        draw_apple(self.screen, cx, cy + bob, CELL_SIZE * 0.38, RED_APPLE)

    def draw_snake(self):
        points = self._snake_points(self.render_alpha())
        count = len(points)
        if count == 0:
            return
        surface = self.snake_layer
        surface.fill((0, 0, 0, 0))

        def radius_at(index):
            if index == 0:
                return CELL_SIZE * 0.50
            t = index / (count - 1) if count > 1 else 0.0
            return CELL_SIZE * (0.42 - 0.10 * t)

        def color_at(index):
            if count <= 1:
                return SNAKE_HEAD
            return lerp_color(SNAKE_HEAD, SNAKE_TAIL, index / (count - 1))

        def neighbor(origin, other):
            ox, oy = origin
            x, y = other
            span_x = BOARD_WIDTH
            span_y = BOARD_HEIGHT
            if x - ox > span_x / 2:
                x -= span_x
            elif x - ox < -span_x / 2:
                x += span_x
            if y - oy > span_y / 2:
                y -= span_y
            elif y - oy < -span_y / 2:
                y += span_y
            return x, y

        links = [None] * count
        for i in range(1, count):
            links[i] = neighbor(points[i], points[i - 1])

        order = range(count - 1, -1, -1)

        for i in order:
            x, y = points[i]
            r = radius_at(i)
            if i > 0:
                px, py = links[i]
                width = int((r + radius_at(i - 1)) * 0.5 * 1.86)
                pygame.draw.line(
                    surface,
                    SNAKE_SHADOW,
                    (int(x), int(y + 5)),
                    (int(px), int(py + 5)),
                    width,
                )
            pygame.draw.circle(surface, SNAKE_SHADOW, (int(x), int(y + 5)), int(r))

        for i in order:
            x, y = points[i]
            r = radius_at(i)
            if i > 0:
                px, py = links[i]
                width = int((r + radius_at(i - 1)) * 0.5 * 1.86) + 4
                pygame.draw.line(surface, SNAKE_OUTLINE, (int(x), int(y)), (int(px), int(py)), width)
            pygame.draw.circle(surface, SNAKE_OUTLINE, (int(x), int(y)), int(r) + 2)

        for i in order:
            x, y = points[i]
            r = radius_at(i)
            color = color_at(i)
            if i > 0:
                px, py = links[i]
                width = int((r + radius_at(i - 1)) * 0.5 * 1.86)
                pygame.draw.line(surface, color, (int(x), int(y)), (int(px), int(py)), width)
            pygame.draw.circle(surface, color, (int(x), int(y)), int(r))

        for i in order:
            if i == 0:
                continue
            x, y = points[i]
            r = radius_at(i)
            color = color_at(i)
            sheen = lerp_color(color, (230, 255, 220), 0.20)
            pygame.draw.circle(
                surface,
                sheen,
                (int(x - r * 0.26), int(y - r * 0.30)),
                max(1, int(r * 0.22)),
            )
            if i % 2 == 0:
                size = r * 0.38
                pattern = lerp_color(SNAKE_PATTERN, color, 0.25)
                diamond = [
                    (int(x), int(y - size)),
                    (int(x + size * 0.8), int(y)),
                    (int(x), int(y + size)),
                    (int(x - size * 0.8), int(y)),
                ]
                pygame.draw.polygon(surface, pattern, diamond)

        hx, hy = points[0]
        dx, dy = self.snake.direction
        side_x, side_y = -dy, dx
        head_radius = radius_at(0)

        sheen = lerp_color(SNAKE_HEAD, (235, 255, 225), 0.24)
        pygame.draw.circle(
            surface,
            sheen,
            (int(hx - head_radius * 0.24), int(hy - head_radius * 0.28)),
            max(1, int(head_radius * 0.22)),
        )

        if not self.game_over and (self.anim_time % 2.8) < 0.55:
            base_x = hx + dx * head_radius * 0.75
            base_y = hy + dy * head_radius * 0.75
            tip_x = hx + dx * head_radius * 1.65
            tip_y = hy + dy * head_radius * 1.65
            pygame.draw.line(
                surface,
                TONGUE_COLOR,
                (int(base_x), int(base_y)),
                (int(tip_x), int(tip_y)),
                3,
            )
            fork_x = tip_x + dx * head_radius * 0.32
            fork_y = tip_y + dy * head_radius * 0.32
            for side in (-1, 1):
                end_x = fork_x + side_x * side * head_radius * 0.28
                end_y = fork_y + side_y * side * head_radius * 0.28
                pygame.draw.line(
                    surface,
                    TONGUE_COLOR,
                    (int(tip_x), int(tip_y)),
                    (int(end_x), int(end_y)),
                    2,
                )

        for side in (-1, 1):
            ex = hx + dx * head_radius * 0.25 + side_x * side * head_radius * 0.42
            ey = hy + dy * head_radius * 0.25 + side_y * side * head_radius * 0.42
            pygame.draw.circle(
                surface,
                (245, 248, 225),
                (int(ex), int(ey)),
                max(2, int(head_radius * 0.23)),
            )
            pupil_x = ex + dx * head_radius * 0.08
            pupil_y = ey + dy * head_radius * 0.08
            pygame.draw.circle(
                surface,
                (12, 24, 14),
                (int(pupil_x), int(pupil_y)),
                max(1, int(head_radius * 0.11)),
            )
            pygame.draw.circle(
                surface,
                (255, 255, 255),
                (int(pupil_x - head_radius * 0.04), int(pupil_y - head_radius * 0.04)),
                1,
            )

        for side in (-1, 1):
            nx = hx + dx * head_radius * 0.62 + side_x * side * head_radius * 0.17
            ny = hy + dy * head_radius * 0.62 + side_y * side * head_radius * 0.17
            pygame.draw.circle(surface, (25, 68, 30), (int(nx), int(ny)), 1)

        base_x = BOARD_X - self.snake_pad
        base_y = BOARD_Y - self.snake_pad
        for shift_x in (-BOARD_WIDTH, 0, BOARD_WIDTH):
            for shift_y in (-BOARD_HEIGHT, 0, BOARD_HEIGHT):
                self.screen.blit(surface, (base_x + shift_x, base_y + shift_y))

    def draw_particles(self):
        if not self.particles:
            return
        self.effects.fill((0, 0, 0, 0))
        for particle in self.particles:
            fade = max(0.0, particle.life / particle.max_life)
            size = max(1, int(particle.size * (0.35 + 0.65 * fade)))
            color = (*particle.color, int(230 * fade))
            pygame.draw.circle(self.effects, color, (int(particle.x), int(particle.y)), size)
        self.screen.blit(self.effects, (0, 0))

    def draw_hud(self):
        items = [
            ("SCORE", str(self.score), TEXT_MAIN, 40),
            ("BEST", str(self.high_score), TEXT_GOLD, 140),
            ("LENGTH", str(len(self.snake.body) + self.snake.grow_pending), (197, 235, 170), 240),
        ]
        for label, value, color, x in items:
            draw_text(self.screen, label, self.font_label, TEXT_MUTED, (x, 18), shadow=False)
            draw_text(self.screen, value, self.font_value, color, (x, 34))

        draw_text(
            self.screen,
            "SPACE pause   R restart   Q quit",
            self.font_label,
            TEXT_MUTED,
            (WINDOW_WIDTH - 40, 22),
            anchor="topright",
        )
        draw_text(
            self.screen,
            "ARROWS / WASD to move",
            self.font_label,
            (110, 140, 112),
            (WINDOW_WIDTH - 40, 44),
            anchor="topright",
        )
        pygame.draw.line(self.screen, (38, 54, 39), (40, 80), (WINDOW_WIDTH - 40, 80), 1)

    def draw_card(self, rect):
        card = pygame.Surface(rect.size, pygame.SRCALPHA)
        bounds = card.get_rect()
        pygame.draw.rect(card, (18, 31, 22, 246), bounds, border_radius=20)
        pygame.draw.rect(card, (139, 104, 55), bounds, 2, border_radius=20)
        pygame.draw.rect(card, (255, 255, 255, 18), bounds.inflate(-10, -10), 1, border_radius=14)
        self.screen.blit(card, rect.topleft)

    def _dim(self, alpha):
        self.effects.fill((4, 10, 6, alpha))
        self.screen.blit(self.effects, (0, 0))

    def draw_game_over(self):
        self._dim(150)
        card = pygame.Rect(0, 0, 470, 318)
        card.center = (WINDOW_WIDTH // 2, BOARD_Y + BOARD_HEIGHT // 2)
        self.draw_card(card)
        cx = card.centerx
        top = card.top

        if self.won:
            title, title_color = "YOU WIN!", TEXT_GOLD
            subtitle = "The board is full. Every cell is yours."
        else:
            title, title_color = "GAME OVER", (255, 112, 92)
            subtitle = "You bit yourself."

        draw_text(self.screen, title, self.font_big, title_color, (cx, top + 54), anchor="center")
        draw_text(self.screen, subtitle, self.font_small, TEXT_MUTED, (cx, top + 98), anchor="center", shadow=False)
        draw_text(self.screen, f"Score  {self.score}", self.font_mid, TEXT_MAIN, (cx, top + 146), anchor="center")

        best_label = f"NEW BEST!  {self.high_score}" if self.is_new_best else f"Best  {self.high_score}"
        best_color = TEXT_GOLD if self.is_new_best else TEXT_MUTED
        draw_text(self.screen, best_label, self.font_small, best_color, (cx, top + 190), anchor="center", shadow=False)

        pygame.draw.line(self.screen, (48, 69, 49), (card.left + 60, top + 220), (card.right - 60, top + 220), 1)
        draw_text(self.screen, "R  Restart", self.font_small, TEXT_MAIN, (cx - 85, top + 254), anchor="center")
        draw_text(self.screen, "Q  Quit", self.font_small, TEXT_MAIN, (cx + 85, top + 254), anchor="center")
        draw_text(
            self.screen,
            f"Apples eaten: {self.apples_eaten}",
            self.font_label,
            (110, 140, 112),
            (cx, top + 290),
            anchor="center",
            shadow=False,
        )

    def draw_paused(self):
        self._dim(130)
        card = pygame.Rect(0, 0, 390, 180)
        card.center = (WINDOW_WIDTH // 2, BOARD_Y + BOARD_HEIGHT // 2)
        self.draw_card(card)
        draw_text(self.screen, "PAUSED", self.font_big, TEXT_MAIN, (card.centerx, card.top + 62), anchor="center")
        draw_text(
            self.screen,
            "SPACE to resume   |   R to restart",
            self.font_small,
            TEXT_MUTED,
            (card.centerx, card.top + 126),
            anchor="center",
            shadow=False,
        )

    def draw(self):
        self.screen.blit(self.background, (0, 0))
        self.screen.set_clip(BOARD_RECT)
        self.draw_food()
        self.draw_snake()
        self.draw_particles()
        self.screen.set_clip(None)
        self.draw_hud()

        if self.game_over:
            self.draw_game_over()
        elif self.paused:
            self.draw_paused()

        pygame.display.flip()

    def run(self):
        running = True
        while running:
            dt = min(self.clock.tick(60) / 1000.0, 0.10)
            if not self.handle_events():
                break
            self.advance(dt)
            self.draw()
        pygame.quit()


def main():
    try:
        game = SnakeGame()
        game.run()
    except Exception as exc:
        try:
            pygame.quit()
        except Exception:
            pass
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
