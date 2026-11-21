
import math
import random
import sys
import pygame

pygame.init()

# Безопасная инициализация звука (чтобы игра не вылетала, если на ПК нет звука)
SOUND_ENABLED = True
try:
    pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
except pygame.error:
    SOUND_ENABLED = False

WIDTH, HEIGHT = 800, 600
FPS = 60
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Neon Cyber Dodge")
clock = pygame.time.Clock()

COLOR_BG = (10, 10, 20)
COLOR_PLAYER = (0, 255, 204)
COLOR_BULLET = (255, 255, 0)
COLOR_ENEMY_BASIC = (255, 50, 80)
COLOR_ENEMY_FAST = (180, 50, 255)
COLOR_ENEMY_HEAVY = (255, 150, 0)
COLOR_TEXT = (240, 240, 240)

FONT_LARGE = pygame.font.SysFont("consolas", 48, bold=True)
FONT_MEDIUM = pygame.font.SysFont("consolas", 24, bold=True)
FONT_SMALL = pygame.font.SysFont("consolas", 16)


def create_sound(type_name):
    if not SOUND_ENABLED:
        return None
    sample_rate = 22050
    duration = 0.1 if type_name == "shoot" else 0.3
    n_samples = int(sample_rate * duration)
    buf = bytearray()
    for i in range(n_samples):
        t = i / sample_rate
        if type_name == "shoot":
            freq = 800 * (1 - t / duration)
            val = int(127 * math.sin(2 * math.pi * freq * t))
        elif type_name == "explosion":
            val = int((random.random() * 2 - 1) * 127 * (1 - t / duration))
        elif type_name == "powerup":
            freq = 400 + 600 * (t / duration)
            val = int(127 * math.sin(2 * math.pi * freq * t))
        else:
            val = 0
        buf.extend(int(val).to_bytes(2, byteorder="little", signed=True))
        buf.extend(int(val).to_bytes(2, byteorder="little", signed=True))
    return pygame.mixer.Sound(buffer=bytes(buf))


def play_sound(snd):
    if snd is not None:
        snd.play()


SOUND_SHOOT = create_sound("shoot")
SOUND_EXPLODE = create_sound("explosion")
SOUND_POWERUP = create_sound("powerup")


class Player(pygame.sprite.Sprite):

    def __init__(self):
        super().__init__()
        self.image = pygame.Surface((40, 40), pygame.SRCALPHA)
        pygame.draw.polygon(
            self.image, COLOR_PLAYER, [(20, 0), (0, 40), (20, 30), (40, 40)]
        )
        pygame.draw.polygon(
            self.image, (255, 255, 255), [(20, 5), (8, 35), (20, 28), (32, 35)]
        )
        self.rect = self.image.get_rect(center=(WIDTH // 2, HEIGHT - 80))
        self.speed = 6
        self.hp = 100
        self.max_hp = 100
        self.shield = False
        self.shield_timer = 0
        self.rapid_fire = False
        self.rapid_fire_timer = 0
        self.last_shot = 0
        self.shoot_delay = 200

    def update(self):
        keys = pygame.key.get_pressed()
        dx = int(keys[pygame.K_RIGHT] or keys[pygame.K_d]) - int(
            keys[pygame.K_LEFT] or keys[pygame.K_a]
        )
        dy = int(keys[pygame.K_DOWN] or keys[pygame.K_s]) - int(
            keys[pygame.K_UP] or keys[pygame.K_w]
        )
        self.rect.x += dx * self.speed
        self.rect.y += dy * self.speed
        self.rect.clamp_ip(pygame.Rect(0, 0, WIDTH, HEIGHT))

        now = pygame.time.get_ticks()
        if self.shield and now > self.shield_timer:
            self.shield = False
        if self.rapid_fire and now > self.rapid_fire_timer:
            self.rapid_fire = False
            self.shoot_delay = 200

    def draw(self, surface):
        surface.blit(self.image, self.rect)
        if self.shield:
            pygame.draw.circle(
                surface, (0, 150, 255), self.rect.center, 30, width=2
            )

    def shoot(self, all_sprites, bullets):
        now = pygame.time.get_ticks()
        if now - self.last_shot > self.shoot_delay:
            self.last_shot = now
            bullet = Bullet(self.rect.centerx, self.rect.top)
            all_sprites.add(bullet)
            bullets.add(bullet)
            play_sound(SOUND_SHOOT)


class Bullet(pygame.sprite.Sprite):

    def __init__(self, x, y, speed=-12, color=COLOR_BULLET):
        super().__init__()
        self.image = pygame.Surface((6, 16), pygame.SRCALPHA)
        pygame.draw.rect(
            self.image, color, (0, 0, 6, 16), border_radius=3
        )
        self.rect = self.image.get_rect(center=(x, y))
        self.speed = speed

    def update(self):
        self.rect.y += self.speed
        if self.rect.bottom < 0 or self.rect.top > HEIGHT:
            self.kill()


class Enemy(pygame.sprite.Sprite):

    def __init__(self, enemy_type="basic"):
        super().__init__()
        self.type = enemy_type
        self.image = pygame.Surface((40, 40), pygame.SRCALPHA)
        if self.type == "basic":
            self.hp = 1
            self.speed = random.randint(3, 5)
            pygame.draw.circle(
                self.image, COLOR_ENEMY_BASIC, (20, 20), 18
            )
        elif self.type == "fast":
            self.hp = 1
            self.speed = random.randint(7, 10)
            pygame.draw.polygon(
                self.image, COLOR_ENEMY_FAST, [(20, 40), (0, 0), (40, 0)]
            )
        elif self.type == "heavy":
            self.hp = 4
            self.speed = random.randint(1, 2)
            pygame.draw.rect(
                self.image,
                COLOR_ENEMY_HEAVY,
                (0, 0, 40, 40),
                border_radius=6,
            )
            self.last_shot = pygame.time.get_ticks()
        self.rect = self.image.get_rect(
            x=random.randint(0, WIDTH - 40), y=random.randint(-100, -40)
        )

    def update(self, all_sprites, enemy_bullets):
        self.rect.y += self.speed
        if self.type == "heavy":
            now = pygame.time.get_ticks()
            if now - self.last_shot > 1800:
                self.last_shot = now
                eb = Bullet(
                    self.rect.centerx,
                    self.rect.bottom,
                    speed=6,
                    color=(255, 0, 100),
                )
                all_sprites.add(eb)
                enemy_bullets.add(eb)
        if self.rect.top > HEIGHT:
            self.kill()


class PowerUp(pygame.sprite.Sprite):

    def __init__(self, x, y):
        super().__init__()
        self.kind = random.choice(["heal", "shield", "rapid", "bomb"])
        self.image = pygame.Surface((24, 24), pygame.SRCALPHA)
        colors = {
            "heal": (50, 255, 50),
            "shield": (0, 150, 255),
            "rapid": (255, 255, 0),
            "bomb": (255, 50, 50),
        }
        pygame.draw.circle(self.image, colors[self.kind], (12, 12), 12)
        pygame.draw.circle(self.image, (255, 255, 255), (12, 12), 12, width=2)
        self.rect = self.image.get_rect(center=(x, y))
        self.speed = 2

    def update(self):
        self.rect.y += self.speed
        if self.rect.top > HEIGHT:
            self.kill()


class Particle(pygame.sprite.Sprite):

    def __init__(self, x, y, color):
        super().__init__()
        self.x, self.y, self.color = x, y, color
        self.vx, self.vy = random.uniform(-4, 4), random.uniform(-4, 4)
        self.radius = random.randint(2, 5)
        self.life = 25

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.life -= 1
        if self.life <= 0:
            self.kill()

    def draw(self, surface):
        if self.life > 0:
            pygame.draw.circle(
                surface, self.color, (int(self.x), int(self.y)), self.radius
            )


def main():
    score = 0
    stars = [
        [random.randint(0, WIDTH), random.randint(0, HEIGHT), random.randint(1, 3)]
        for _ in range(70)
    ]
    all_sprites = pygame.sprite.Group()
    bullets = pygame.sprite.Group()
    enemies = pygame.sprite.Group()
    enemy_bullets = pygame.sprite.Group()
    powerups = pygame.sprite.Group()
    particles = pygame.sprite.Group()

    player = Player()
    all_sprites.add(player)
    enemy_spawn_timer = 0
    game_over = False

    def create_explosion(x, y, color=(255, 150, 0), count=15):
        play_sound(SOUND_EXPLODE)
        for _ in range(count):
            particles.add(Particle(x, y, color))

    while True:
        clock.tick(FPS)
        for event in pygame.event.get():
            if event.type == pygame.QUIT or (
                event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
            ):
                pygame.quit()
                sys.exit()
            if (
                game_over
                and event.type == pygame.KEYDOWN
                and event.key == pygame.K_r
            ):
                main()

        if not game_over:
            keys = pygame.key.get_pressed()
            if keys[pygame.K_SPACE]:
                player.shoot(all_sprites, bullets)

            enemy_spawn_timer += 1
            if enemy_spawn_timer > 35:
                enemy_spawn_timer = 0
                etype = random.choices(
                    ["basic", "fast", "heavy"], weights=[60, 25, 15]
                )[0]
                e = Enemy(etype)
                all_sprites.add(e)
                enemies.add(e)

            for star in stars:
                star[1] += star[2]
                if star[1] > HEIGHT:
                    star[1] = 0
                    star[0] = random.randint(0, WIDTH)

            player.update()
            bullets.update()
            enemies.update(all_sprites, enemy_bullets)
            enemy_bullets.update()
            powerups.update()
            particles.update()

            hits = pygame.sprite.groupcollide(
                enemies, bullets, False, True
            )
            for enemy, hit_bullets in hits.items():
                enemy.hp -= len(hit_bullets)
                if enemy.hp <= 0:
                    create_explosion(
                        enemy.rect.centerx, enemy.rect.centery
                    )
                    score += 100 if enemy.type == "basic" else 150
                    if random.random() < 0.15:
                        p = PowerUp(enemy.rect.centerx, enemy.rect.centery)
                        all_sprites.add(p)
                        powerups.add(p)
                    enemy.kill()

            if pygame.sprite.spritecollide(player, enemies, True):
                create_explosion(player.rect.centerx, player.rect.centery)
                if not player.shield:
                    player.hp -= 20
                if player.hp <= 0:
                    game_over = True

            if pygame.sprite.spritecollide(player, enemy_bullets, True):
                if not player.shield:
                    player.hp -= 10
                if player.hp <= 0:
                    game_over = True

            powerup_hits = pygame.sprite.spritecollide(
                player, powerups, True
            )
            for p in powerup_hits:
                play_sound(SOUND_POWERUP)
                now = pygame.time.get_ticks()
                if p.kind == "heal":
                    player.hp = min(player.max_hp, player.hp + 30)
                elif p.kind == "shield":
                    player.shield = True
                    player.shield_timer = now + 6000
                elif p.kind == "rapid":
                    player.rapid_fire = True
                    player.shoot_delay = 80
                    player.rapid_fire_timer = now + 5000
                elif p.kind == "bomb":
                    for e in list(enemies):
                        create_explosion(e.rect.centerx, e.rect.centery)
                        e.kill()
                    score += 500

        screen.fill(COLOR_BG)
        for star in stars:
            c = min(255, star[2] * 85)
            pygame.draw.circle(
                screen, (c, c, c), (star[0], star[1]), star[2] // 2 + 1
            )

        all_sprites.draw(screen)
        player.draw(screen)
        for p in particles:
            p.draw(screen)

        pygame.draw.rect(
            screen, (100, 100, 100), (10, 10, 200, 20), border_radius=4
        )
        hp_w = int((max(0, player.hp) / player.max_hp) * 200)
        hp_c = (50, 255, 50) if player.hp > 30 else (255, 50, 50)
        pygame.draw.rect(
            screen, hp_c, (10, 10, hp_w, 20), border_radius=4
        )
        pygame.draw.rect(
            screen, (255, 255, 255), (10, 10, 200, 20), width=2, border_radius=4
        )

        score_surf = FONT_MEDIUM.render(
            f"SCORE: {score}", True, COLOR_TEXT
        )
        screen.blit(score_surf, (WIDTH - score_surf.get_width() - 15, 10))

        buff_y = 40
        if player.shield:
            screen.blit(
                FONT_SMALL.render("[SHIELD ACTIVE]", True, (0, 150, 255)),
                (10, buff_y),
            )
            buff_y += 18
        if player.rapid_fire:
            screen.blit(
                FONT_SMALL.render("[RAPID FIRE ACTIVE]", True, (255, 255, 0)),
                (10, buff_y),
            )

        if game_over:
            over = FONT_LARGE.render("GAME OVER", True, (255, 50, 50))
            restart = FONT_MEDIUM.render(
                "Press 'R' to Restart", True, COLOR_TEXT
            )
            screen.blit(
                over, (WIDTH // 2 - over.get_width() // 2, HEIGHT // 2 - 40)
            )
            screen.blit(
                restart,
                (WIDTH // 2 - restart.get_width() // 2, HEIGHT // 2 + 20),
            )
        pygame.display.flip()


if __name__ == "__main__":
    main()
