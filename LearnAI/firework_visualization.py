"""
Firework Visualization
A stunning firework display with colorful explosions and particle physics.
Click to launch fireworks, press SPACE for auto-launch toggle.
"""

import pygame
import math
import random
import numpy as np

# Initialize Pygame with audio
pygame.init()
pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)

# Screen settings
WIDTH, HEIGHT = 1200, 800
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Firework Display")
clock = pygame.time.Clock()

# Colors
COLORS = [
    (255, 99, 71),    # Tomato
    (255, 165, 0),    # Orange
    (255, 215, 0),    # Gold
    (50, 205, 50),    # Lime Green
    (0, 191, 255),    # Deep Sky Blue
    (138, 43, 226),   # Blue Violet
    (255, 20, 147),   # Deep Pink
    (0, 255, 255),    # Cyan
    (255, 105, 180),  # Hot Pink
    (255, 255, 255),  # White
]


class SoundGenerator:
    """Generates synthesized firework sounds"""

    def __init__(self):
        self.sample_rate = 44100

    def generate_launch_sound(self):
        """Generate a whoosh/launch sound"""
        duration = 0.5
        samples = int(self.sample_rate * duration)
        t = np.linspace(0, duration, samples, dtype=np.float32)

        # Rising frequency sweep
        freq_start = 200
        freq_end = 800
        freq = freq_start + (freq_end - freq_start) * (t / duration) ** 0.5

        # Amplitude envelope
        envelope = np.exp(-t * 3) * 0.3

        # Generate sound with some noise
        sound = np.sin(2 * np.pi * freq * t) * envelope
        noise = np.random.uniform(-1, 1, samples) * envelope * 0.3
        sound = sound + noise

        # Convert to 16-bit stereo
        sound = np.clip(sound * 32767, -32768, 32767).astype(np.int16)
        stereo = np.column_stack((sound, sound))

        return pygame.sndarray.make_sound(stereo)

    def generate_explosion_sound(self):
        """Generate an explosion/boom sound"""
        duration = 0.8
        samples = int(self.sample_rate * duration)
        t = np.linspace(0, duration, samples, dtype=np.float32)

        # Low frequency rumble with decay
        freq = 80
        envelope = np.exp(-t * 4) * 0.5

        # Bass thump
        bass = np.sin(2 * np.pi * freq * t) * envelope

        # Add noise for crackle
        noise = np.random.uniform(-1, 1, samples) * envelope * 0.4

        # High frequency crackle (decays faster)
        crackle_env = np.exp(-t * 8)
        crackle = np.random.uniform(-1, 1, samples) * crackle_env * 0.2

        sound = bass + noise + crackle
        sound = np.clip(sound * 32767, -32768, 32767).astype(np.int16)
        stereo = np.column_stack((sound, sound))

        return pygame.sndarray.make_sound(stereo)

    def generate_crackle_sound(self):
        """Generate a crackling sound for sparkle effects"""
        duration = 0.3
        samples = int(self.sample_rate * duration)
        t = np.linspace(0, duration, samples, dtype=np.float32)

        envelope = np.exp(-t * 10)
        sound = np.random.uniform(-1, 1, samples) * envelope * 0.15
        sound = np.clip(sound * 32767, -32768, 32767).astype(np.int16)
        stereo = np.column_stack((sound, sound))

        return pygame.sndarray.make_sound(stereo)


# Initialize sounds
sound_gen = SoundGenerator()
try:
    launch_sound = sound_gen.generate_launch_sound()
    explosion_sound = sound_gen.generate_explosion_sound()
    crackle_sound = sound_gen.generate_crackle_sound()
    audio_enabled = True
except Exception as e:
    print(f"Audio initialization failed: {e}")
    audio_enabled = False


class Particle:
    def __init__(self, x, y, color, velocity, size=3, life=100, gravity=0.15, trail=True):
        self.x = x
        self.y = y
        self.color = color
        self.vx, self.vy = velocity
        self.size = size
        self.life = life
        self.max_life = life
        self.gravity = gravity
        self.trail = trail
        self.history = []
        self.alpha = 255

    def update(self):
        # Store position for trail
        if self.trail and len(self.history) < 10:
            self.history.append((self.x, self.y, self.alpha))

        # Apply physics
        self.x += self.vx
        self.y += self.vy
        self.vy += self.gravity  # Gravity
        self.vx *= 0.99  # Air resistance
        self.life -= 1

        # Fade out
        self.alpha = int(255 * (self.life / self.max_life))

        return self.life > 0

    def draw(self, surface):
        # Draw trail
        if self.trail:
            for i, (hx, hy, ha) in enumerate(self.history):
                trail_alpha = ha * (i / len(self.history)) * 0.5
                trail_color = (*self.color[:3], int(trail_alpha))
                trail_size = max(1, int(self.size * (i / len(self.history))))
                s = pygame.Surface((trail_size * 2, trail_size * 2), pygame.SRCALPHA)
                pygame.draw.circle(s, trail_color, (trail_size, trail_size), trail_size)
                surface.blit(s, (int(hx - trail_size), int(hy - trail_size)))

        # Draw particle
        s = pygame.Surface((self.size * 2, self.size * 2), pygame.SRCALPHA)
        color_with_alpha = (*self.color[:3], self.alpha)
        pygame.draw.circle(s, color_with_alpha, (self.size, self.size), self.size)
        surface.blit(s, (int(self.x - self.size), int(self.y - self.size)))


class Firework:
    def __init__(self, x=None, y=None):
        self.x = x if x else random.randint(100, WIDTH - 100)
        self.y = HEIGHT
        self.target_y = y if y else random.randint(100, HEIGHT // 2)
        self.color = random.choice(COLORS)
        self.speed = random.uniform(12, 18)
        self.exploded = False
        self.particles = []
        self.rocket = Particle(
            self.x, self.y,
            self.color,
            (0, -self.speed),
            size=4,
            life=int((HEIGHT - self.target_y) / self.speed) + 10,
            gravity=0.05,
            trail=True
        )
        # Play launch sound
        if audio_enabled:
            launch_sound.play()

    def update(self):
        if not self.exploded:
            self.rocket.update()
            self.x = self.rocket.x
            self.y = self.rocket.y

            # Check if reached target or started falling
            if self.rocket.y <= self.target_y or self.rocket.vy > 0:
                self.explode()
        else:
            # Update explosion particles
            self.particles = [p for p in self.particles if p.update()]

    def explode(self):
        self.exploded = True
        # Play explosion sound
        if audio_enabled:
            explosion_sound.play()
            # Randomly play crackle
            if random.random() < 0.3:
                crackle_sound.play()
        num_particles = random.randint(80, 150)
        explosion_type = random.choice(['circle', 'star', 'double', 'willow'])

        if explosion_type == 'circle':
            # Circular explosion
            for _ in range(num_particles):
                angle = random.uniform(0, math.pi * 2)
                speed = random.uniform(2, 8)
                vx = math.cos(angle) * speed
                vy = math.sin(angle) * speed
                self.particles.append(Particle(
                    self.x, self.y,
                    self.color,
                    (vx, vy),
                    size=random.randint(2, 4),
                    life=random.randint(60, 100),
                    gravity=0.1
                ))

        elif explosion_type == 'star':
            # Star pattern
            points = random.randint(5, 8)
            for i in range(num_particles):
                base_angle = (i % points) * (math.pi * 2 / points)
                angle = base_angle + random.uniform(-0.2, 0.2)
                speed = random.uniform(4, 10)
                vx = math.cos(angle) * speed
                vy = math.sin(angle) * speed
                self.particles.append(Particle(
                    self.x, self.y,
                    self.color,
                    (vx, vy),
                    size=random.randint(2, 5),
                    life=random.randint(70, 120),
                    gravity=0.08
                ))

        elif explosion_type == 'double':
            # Double ring
            for ring in range(2):
                ring_color = random.choice(COLORS) if ring == 1 else self.color
                for _ in range(num_particles // 2):
                    angle = random.uniform(0, math.pi * 2)
                    speed = 4 + ring * 3 + random.uniform(-1, 1)
                    vx = math.cos(angle) * speed
                    vy = math.sin(angle) * speed
                    self.particles.append(Particle(
                        self.x, self.y,
                        ring_color,
                        (vx, vy),
                        size=random.randint(2, 4),
                        life=random.randint(60, 90),
                        gravity=0.12
                    ))

        elif explosion_type == 'willow':
            # Willow (drooping sparks)
            for _ in range(num_particles):
                angle = random.uniform(0, math.pi * 2)
                speed = random.uniform(1, 5)
                vx = math.cos(angle) * speed
                vy = math.sin(angle) * speed - 2
                self.particles.append(Particle(
                    self.x, self.y,
                    (255, 215, 0),  # Gold
                    (vx, vy),
                    size=random.randint(1, 3),
                    life=random.randint(80, 150),
                    gravity=0.2,
                    trail=True
                ))

        # Add sparkles
        for _ in range(20):
            angle = random.uniform(0, math.pi * 2)
            speed = random.uniform(1, 3)
            self.particles.append(Particle(
                self.x, self.y,
                (255, 255, 255),
                (math.cos(angle) * speed, math.sin(angle) * speed),
                size=2,
                life=random.randint(30, 50),
                gravity=0.05,
                trail=False
            ))

    def draw(self, surface):
        if not self.exploded:
            self.rocket.draw(surface)
        else:
            for particle in self.particles:
                particle.draw(surface)

    def is_alive(self):
        return not self.exploded or len(self.particles) > 0


class FireworkShow:
    def __init__(self):
        self.fireworks = []
        self.auto_launch = True
        self.auto_timer = 0
        self.background = pygame.Surface((WIDTH, HEIGHT))
        self.background.fill((5, 5, 15))

    def update(self):
        # Auto launch fireworks
        if self.auto_launch:
            self.auto_timer += 1
            if self.auto_timer >= random.randint(20, 60):
                self.fireworks.append(Firework())
                self.auto_timer = 0

        # Update all fireworks
        for firework in self.fireworks:
            firework.update()

        # Remove dead fireworks
        self.fireworks = [f for f in self.fireworks if f.is_alive()]

    def draw(self, surface):
        # Fade effect for trails
        fade = pygame.Surface((WIDTH, HEIGHT))
        fade.set_alpha(25)
        fade.fill((5, 5, 15))
        surface.blit(fade, (0, 0))

        # Draw fireworks
        for firework in self.fireworks:
            firework.draw(surface)

    def launch_at(self, x, y):
        """Launch a firework at specific position"""
        self.fireworks.append(Firework(x, y))

    def toggle_auto(self):
        self.auto_launch = not self.auto_launch


def main():
    running = True
    show = FireworkShow()

    # Create initial surface with dark background
    screen.fill((5, 5, 15))

    font = pygame.font.Font(None, 24)

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN:
                show.launch_at(event.pos[0], event.pos[1])
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    show.toggle_auto()
                elif event.key == pygame.K_ESCAPE:
                    running = False

        # Update
        show.update()

        # Draw
        show.draw(screen)

        # Draw UI
        status = "Auto: ON" if show.auto_launch else "Auto: OFF"
        info_text = f"Fireworks: {len(show.fireworks)} | {status}"
        info_surface = font.render(info_text, True, (200, 200, 200))
        screen.blit(info_surface, (10, 10))

        controls_text = "Click: Launch | SPACE: Toggle auto | ESC: Quit"
        controls_surface = font.render(controls_text, True, (150, 150, 150))
        screen.blit(controls_surface, (10, HEIGHT - 30))

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()


if __name__ == "__main__":
    main()