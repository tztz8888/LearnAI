"""
Flow Field Particle Visualization
A mesmerizing particle system following a dynamic noise field.
Click to add particles, press SPACE to clear, R to randomize colors.
"""

import pygame
import math
import random
from collections import deque

# Initialize Pygame
pygame.init()

# Screen settings
WIDTH, HEIGHT = 1200, 800
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Flow Field Particle Art")
clock = pygame.time.Clock()

# Color palettes
PALETTES = [
    [(255, 107, 107), (255, 159, 67), (254, 202, 87), (29, 209, 161), (72, 219, 251)],  # Sunset
    [(118, 120, 237), (185, 107, 242), (247, 93, 163), (255, 154, 139), (255, 206, 146)],  # Aurora
    [(0, 242, 254), (79, 172, 254), (0, 247, 213), (0, 230, 180), (255, 255, 255)],  # Ocean
    [(255, 0, 128), (255, 128, 0), (255, 255, 0), (0, 255, 128), (0, 128, 255)],  # Neon
    [(238, 156, 167), (199, 244, 100), (105, 234, 203), (92, 164, 169), (255, 234, 167)],  # Pastel
]

class Particle:
    def __init__(self, x=None, y=None):
        self.x = x if x else random.uniform(0, WIDTH)
        self.y = y if y else random.uniform(0, HEIGHT)
        self.prev_x = self.x
        self.prev_y = self.y
        self.speed = random.uniform(2, 5)
        self.history = deque(maxlen=15)
        self.history.append((self.x, self.y))
        self.life = random.randint(300, 600)
        self.max_life = self.life
        self.color_idx = random.randint(0, len(PALETTES[0]) - 1)

    def update(self, flow_field, time):
        # Simplex-like noise approximation
        angle = flow_field.get_angle(self.x, self.y, time)

        self.prev_x = self.x
        self.prev_y = self.y

        self.x += math.cos(angle) * self.speed
        self.y += math.sin(angle) * self.speed

        self.history.append((self.x, self.y))
        self.life -= 1

        # Wrap around edges
        if self.x < 0:
            self.x = WIDTH
            self.prev_x = WIDTH
        elif self.x > WIDTH:
            self.x = 0
            self.prev_x = 0
        if self.y < 0:
            self.y = HEIGHT
            self.prev_y = HEIGHT
        elif self.y > HEIGHT:
            self.y = 0
            self.prev_y = 0

    def is_alive(self):
        return self.life > 0

    def draw(self, surface, palette, time):
        alpha = min(1.0, self.life / 100)
        color = palette[self.color_idx]

        # Draw trail
        if len(self.history) > 1:
            points = list(self.history)
            for i in range(1, len(points)):
                progress = i / len(points)
                thickness = max(1, int(3 * progress * alpha))
                trail_alpha = progress * alpha

                # Blend with background
                draw_color = tuple(int(c * trail_alpha) for c in color)
                pygame.draw.line(surface, draw_color,
                               (int(points[i-1][0]), int(points[i-1][1])),
                               (int(points[i][0]), int(points[i][1])),
                               thickness)


class FlowField:
    def __init__(self, scale=0.005):
        self.scale = scale
        self.z_offset = 0

    def noise2D(self, x, y, z=0):
        """Simple noise approximation using sin waves"""
        return (math.sin(x * self.scale + z) *
                math.cos(y * self.scale + z * 0.5) +
                math.sin((x + y) * self.scale * 0.5 + z * 0.3)) * 0.5 + 0.5

    def get_angle(self, x, y, time):
        """Get flow angle at position"""
        n1 = self.noise2D(x, y, time * 0.01)
        n2 = self.noise2D(x + 100, y + 100, time * 0.01 + 100)
        return (n1 + n2) * math.pi * 4


class ParticleSystem:
    def __init__(self, max_particles=2000):
        self.particles = []
        self.max_particles = max_particles
        self.flow_field = FlowField()
        self.time = 0
        self.palette_idx = 0

        # Initialize with some particles
        for _ in range(500):
            self.particles.append(Particle())

    def update(self):
        self.time += 1

        # Update existing particles
        for particle in self.particles:
            particle.update(self.flow_field, self.time)

        # Remove dead particles
        self.particles = [p for p in self.particles if p.is_alive()]

        # Add new particles to maintain minimum count
        while len(self.particles) < 300:
            self.particles.append(Particle())

    def draw(self, surface):
        palette = PALETTES[self.palette_idx]
        for particle in self.particles:
            particle.draw(surface, palette, self.time)

    def add_particles(self, x, y, count=20):
        """Add particles at a specific location"""
        for _ in range(min(count, self.max_particles - len(self.particles))):
            angle = random.uniform(0, math.pi * 2)
            dist = random.uniform(0, 30)
            px = x + math.cos(angle) * dist
            py = y + math.sin(angle) * dist
            self.particles.append(Particle(px, py))

    def clear(self):
        self.particles = []

    def next_palette(self):
        self.palette_idx = (self.palette_idx + 1) % len(PALETTES)


def main():
    running = True
    system = ParticleSystem()

    # Create a surface for trails with alpha
    trail_surface = pygame.Surface((WIDTH, HEIGHT))
    trail_surface.fill((10, 10, 20))  # Dark background

    # Fade overlay
    fade_surface = pygame.Surface((WIDTH, HEIGHT))
    fade_surface.set_alpha(15)
    fade_surface.fill((10, 10, 20))

    font = pygame.font.Font(None, 24)

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN:
                system.add_particles(*event.pos, 30)
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    trail_surface.fill((10, 10, 20))
                    system.clear()
                elif event.key == pygame.K_r:
                    system.next_palette()
                elif event.key == pygame.K_ESCAPE:
                    running = False

        # Add particles at mouse position if held
        mouse_buttons = pygame.mouse.get_pressed()
        if mouse_buttons[0]:
            pos = pygame.mouse.get_pos()
            system.add_particles(*pos, 5)

        # Update
        system.update()

        # Draw fade effect (creates trails)
        trail_surface.blit(fade_surface, (0, 0))

        # Draw particles
        system.draw(trail_surface)

        # Blit to screen
        screen.blit(trail_surface, (0, 0))

        # Draw UI
        fps = clock.get_fps()
        info_text = f"Particles: {len(system.particles)} | FPS: {fps:.0f}"
        info_surface = font.render(info_text, True, (200, 200, 200))
        screen.blit(info_surface, (10, 10))

        controls_text = "Click: Add particles | SPACE: Clear | R: Change colors | ESC: Quit"
        controls_surface = font.render(controls_text, True, (150, 150, 150))
        screen.blit(controls_surface, (10, HEIGHT - 30))

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()


if __name__ == "__main__":
    main()