import pygame
import random
import sys
import math
import json
import os
from dataclasses import dataclass

# ====================== SES AYARLARI (MP3 İÇİN UYUMLU) ======================
pygame.mixer.pre_init(44100, -16, 2, 512)
pygame.init()
pygame.mixer.init()

# ====================== EKRAN ======================
WIDTH, HEIGHT = 800, 600
GRID_SIZE = 20
GRID_WIDTH = WIDTH // GRID_SIZE
GRID_HEIGHT = HEIGHT // GRID_SIZE
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("🐍 MÜKEMMEL SNAKE | Gözler Düzeldi | MP3 Çalışıyor")
clock = pygame.time.Clock()

# ====================== ZORLUK (ZOR DAHA HIZLI) ======================
@dataclass
class Difficulty:
    name: str
    interval: int
    inc: int
    music_rate: float
    color: tuple

DIFFICULTIES = {
    "easy": Difficulty("KOLAY", 220, 12, 1.00, (100, 200, 255)),
    "normal": Difficulty("NORMAL", 140, 11, 1.00, (100, 255, 200)),
    "hard": Difficulty("ZOR", 85, 10, 1.20, (255, 150, 100))  # Daha hızlı başlangıç
}

# ====================== RENKLER ======================
BG_START = (3, 3, 20)
BG_END = (18, 13, 50)
HEAD_COLOR = (0, 255, 120)
BODY_START = (20, 220, 80)
BODY_END = (120, 255, 140)
FOOD_COLOR = (255, 120, 40)
FOOD_GLOW = (255, 220, 120)
GOLD = (255, 230, 100)
WHITE = (255, 255, 255)

# ====================== FONTLAR ======================
font_title = pygame.font.Font(None, 100)
font_score = pygame.font.Font(None, 42)
font_btn = pygame.font.Font(None, 42)
font_small = pygame.font.Font(None, 32)

# ====================== DURUMLAR ======================
MENU, PLAYING, PAUSED, GAME_OVER = 0, 1, 2, 3
state = MENU

# ====================== MÜZİK YÖNETİCİSİ ======================
class MusicManager:
    def __init__(self):
        self.current = None

    def play_menu(self):
        pygame.mixer.music.stop()
        for file in ['menu_music.mp3', 'menu_music.wav']:
            if os.path.exists(file):
                try:
                    pygame.mixer.music.load(file)
                    pygame.mixer.music.set_volume(0.6)
                    pygame.mixer.music.play(-1)
                    self.current = 'menu'
                    print(f"✅ Menü müziği çalıyor: {file}")
                    return
                except Exception as e:
                    print(f"Menü müziği hatası: {e}")
        print("Menü müziği bulunamadı.")

    def play_game(self):
        pygame.mixer.music.stop()
        for file in ['bg_music.mp3', 'bg_music.wav']:
            if os.path.exists(file):
                try:
                    pygame.mixer.music.load(file)
                    pygame.mixer.music.set_volume(0.5)
                    pygame.mixer.music.play(-1)
                    self.current = 'game'
                    print(f"✅ Oyun müziği çalıyor: {file}")
                    return
                except Exception as e:
                    print(f"Oyun müziği hatası ({file}): {e}")
        print("⚠️ bg_music.mp3 veya .wav bulunamadı → Sessiz oynanacak.")

    def pause(self):
        pygame.mixer.music.pause()

    def unpause(self):
        pygame.mixer.music.unpause()

    def stop(self):
        pygame.mixer.music.stop()

music = MusicManager()

# ====================== SES EFEKTLERİ ======================
sounds = {}
for name in ['eat', 'crash', 'pause']:
    for ext in ['.mp3', '.wav']:
        file = f'{name}{ext}'
        if os.path.exists(file):
            try:
                sounds[name] = pygame.mixer.Sound(file)
                sounds[name].set_volume(0.8)
                break
            except:
                pass
    else:
        sounds[name] = None

# ====================== DEĞİŞKENLER ======================
current_difficulty = DIFFICULTIES["normal"]
snake = [(GRID_WIDTH // 2, GRID_HEIGHT // 2)]
direction = (1, 0)
food = (random.randint(0, GRID_WIDTH - 1), random.randint(0, GRID_HEIGHT - 1))
score = 0
high_score = 0
last_move = pygame.time.get_ticks()
particles = []

# ====================== HIGH SCORE ======================
if os.path.exists('snake_highscore.json'):
    try:
        with open('snake_highscore.json', 'r') as f:
            high_score = int(json.load(f).get('score', 0))
    except:
        pass

def save_highscore():
    try:
        with open('snake_highscore.json', 'w') as f:
            json.dump({'score': high_score}, f)
    except:
        pass

# ====================== BUTONLAR ======================
btn_w, btn_h = 160, 70
spacing = 40
start_x = (WIDTH - (3 * btn_w + 2 * spacing)) // 2
buttons = {
    "easy": pygame.Rect(start_x, HEIGHT // 2 + 40, btn_w, btn_h),
    "normal": pygame.Rect(start_x + btn_w + spacing, HEIGHT // 2 + 40, btn_w, btn_h),
    "hard": pygame.Rect(start_x + 2 * (btn_w + spacing), HEIGHT // 2 + 40, btn_w, btn_h)
}
restart_btn = pygame.Rect(WIDTH // 2 - 140, HEIGHT // 2 + 140, 280, 65)

# ====================== ÇİZİM FONKSİYONLARI ======================
def draw_background():
    for y in range(HEIGHT):
        ratio = y / HEIGHT
        color = (int(BG_START[0] + ratio * (BG_END[0] - BG_START[0])),
                 int(BG_START[1] + ratio * (BG_END[1] - BG_START[1])),
                 int(BG_START[2] + ratio * (BG_END[2] - BG_START[2])))
        pygame.draw.line(screen, color, (0, y), (WIDTH, y))

def draw_snake():
    for i, (x, y) in enumerate(snake):
        rect = pygame.Rect(x * GRID_SIZE + 2, y * GRID_SIZE + 2, GRID_SIZE - 4, GRID_SIZE - 4)
        if i == 0:  # BAŞ - GÖZLER DÜZELDİ!
            pygame.draw.rect(screen, HEAD_COLOR, rect, border_radius=6)
            dx, dy = direction
            eye_size = GRID_SIZE // 6
            # Göz 1
            ex1 = rect.centerx + dx * 5
            ey1 = rect.centery + dy * 5
            # Göz 2 (yönüne göre yan tarafa kayar)
            ex2 = rect.centerx + dx * 5 + (dy * 8 if dx == 0 else -dy * 8)
            ey2 = rect.centery + dy * 5 + (dx * 8 if dy == 0 else -dx * 8)
            pygame.draw.circle(screen, WHITE, (int(ex1), int(ey1)), eye_size)
            pygame.draw.circle(screen, WHITE, (int(ex2), int(ey2)), eye_size)
            pygame.draw.circle(screen, (0,0,0), (int(ex1), int(ey1)), eye_size//2)
            pygame.draw.circle(screen, (0,0,0), (int(ex2), int(ey2)), eye_size//2)
        else:
            ratio = i / len(snake)
            color = tuple(int(a + ratio * (b - a)) for a, b in zip(BODY_START, BODY_END))
            pygame.draw.rect(screen, color, rect, border_radius=4)

def draw_food():
    t = pygame.time.get_ticks() * 0.004
    pulse = 1.0 + 0.12 * math.sin(t * 7)
    rotation = t * 90
    cx = food[0] * GRID_SIZE + GRID_SIZE // 2
    cy = food[1] * GRID_SIZE + GRID_SIZE // 2
    size = int(GRID_SIZE * 0.6 * pulse)
    for i in range(2):
        gsize = size + i * 10
        alpha = 80 - i * 30
        s = pygame.Surface((gsize*2, gsize*2), pygame.SRCALPHA)
        pygame.draw.circle(s, (*FOOD_GLOW, alpha), (gsize, gsize), gsize)
        screen.blit(s, (cx - gsize, cy - gsize))
    points = []
    for i in range(8):
        angle = math.radians(rotation + i * 45)
        r = size if i % 2 == 0 else size * 0.6
        points.append((cx + r * math.cos(angle), cy + r * math.sin(angle)))
    pygame.draw.polygon(screen, FOOD_COLOR, points)
    pygame.draw.polygon(screen, (255, 200, 80), points, 3)

def update_particles():
    for p in particles[:]:
        p['x'] += p['vx']
        p['y'] += p['vy']
        p['vy'] += 0.15
        p['life'] -= 1
        if p['life'] <= 0:
            particles.remove(p)

def draw_particles():
    for p in particles:
        alpha = int(255 * (p['life'] / 30))
        size = int(4 * (p['life'] / 30))
        if size > 0:
            pygame.draw.circle(screen, (*GOLD, alpha), (int(p['x']), int(p['y'])), size)

def draw_text(text, pos, font, color=WHITE):
    shadow = font.render(text, True, (0,0,0))
    main = font.render(text, True, color)
    screen.blit(shadow, (pos[0]+3, pos[1]+3))
    screen.blit(main, pos)

def draw_menu(mouse_pos):
    draw_background()
    draw_text("🐍 SNAKE", (WIDTH//2 - 170, HEIGHT//2 - 220), font_title, HEAD_COLOR)
    draw_text(f"En Yüksek: {high_score}", (WIDTH//2 - 140, HEIGHT//2 - 80), font_score, GOLD)
    for key, rect in buttons.items():
        hover = rect.collidepoint(mouse_pos)
        pygame.draw.rect(screen, (100,180,255) if hover else (60,120,220), rect, border_radius=20)
        pygame.draw.rect(screen, WHITE, rect, 4, border_radius=20)
        diff = DIFFICULTIES[key]
        tw = font_btn.size(diff.name)[0]
        draw_text(diff.name, (rect.centerx - tw//2, rect.centery - 18), font_btn, GOLD if diff == current_difficulty else WHITE)
    draw_text("Tıkla/ENTER • P:Pause • ESC:Menü", (WIDTH//2 - 220, HEIGHT - 60), font_small, (180,180,200))

def draw_hud():
    draw_text(f"Skor: {score}", (20, 15), font_score)
    draw_text(f"En Yüksek: {high_score}", (WIDTH - 280, 15), font_score, GOLD)
    draw_text(current_difficulty.name, (20, HEIGHT - 40), font_small, current_difficulty.color)

def draw_pause():
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 140))
    screen.blit(overlay, (0, 0))
    draw_text("⏸️ PAUSE", (WIDTH//2 - 100, HEIGHT//2 - 40), font_title, WHITE)

def draw_game_over(mouse_pos):
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 20, 200))
    screen.blit(overlay, (0, 0))
    draw_text("💀 GAME OVER", (WIDTH//2 - 200, HEIGHT//2 - 120), font_title, (255,80,80))
    draw_text(f"Skor: {score}", (WIDTH//2 - 80, HEIGHT//2 + 10), font_score, GOLD)
    draw_text(f"En Yüksek: {high_score}", (WIDTH//2 - 120, HEIGHT//2 + 70), font_score, GOLD)
    hover = restart_btn.collidepoint(mouse_pos)
    pygame.draw.rect(screen, (100,180,255) if hover else (60,120,220), restart_btn, border_radius=20)
    pygame.draw.rect(screen, WHITE, restart_btn, 4, border_radius=20)
    draw_text("🔄 YENİ OYUN", (restart_btn.centerx - 90, restart_btn.centery - 18), font_btn)

def reset_game():
    global snake, direction, food, score, last_move, particles
    snake = [(GRID_WIDTH // 2, GRID_HEIGHT // 2)]
    direction = (1, 0)
    food = (random.randint(0, GRID_WIDTH - 1), random.randint(0, GRID_HEIGHT - 1))
    score = 0
    last_move = pygame.time.get_ticks()
    particles.clear()

# ====================== BAŞLANGIÇ ======================
music.play_menu()
reset_game()

# ====================== ANA DÖNGÜ ======================
running = True
while running:
    now = pygame.time.get_ticks()
    mouse_pos = pygame.mouse.get_pos()

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        elif event.type == pygame.KEYDOWN:
            if state == MENU:
                if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    state = PLAYING
                    music.play_game()
                    reset_game()

            elif state == PLAYING:
                if event.key == pygame.K_p:
                    state = PAUSED
                    music.pause()
                    if sounds['pause']:
                        sounds['pause'].play()
                elif event.key == pygame.K_ESCAPE:
                    state = MENU
                    music.play_menu()

                # Yön tuşları
                if event.key == pygame.K_UP and direction != (0, 1):
                    direction = (0, -1)
                elif event.key == pygame.K_DOWN and direction != (0, -1):
                    direction = (0, 1)
                elif event.key == pygame.K_LEFT and direction != (1, 0):
                    direction = (-1, 0)
                elif event.key == pygame.K_RIGHT and direction != (-1, 0):
                    direction = (1, 0)

            elif state == PAUSED:
                if event.key == pygame.K_p:
                    state = PLAYING
                    music.unpause()

            elif state == GAME_OVER:
                if event.key == pygame.K_ESCAPE:
                    state = MENU
                    music.play_menu()
                elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    state = PLAYING
                    music.play_game()
                    reset_game()

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if state == MENU:
                for key, rect in buttons.items():
                    if rect.collidepoint(event.pos):
                        current_difficulty = DIFFICULTIES[key]
                        state = PLAYING
                        music.play_game()
                        reset_game()
                        break
            elif state == GAME_OVER and restart_btn.collidepoint(event.pos):
                state = PLAYING
                music.play_game()
                reset_game()

    if state == PLAYING:
        interval = max(50, current_difficulty.interval - (score // 15) * current_difficulty.inc)

        if now - last_move >= interval:
            last_move = now
            new_head = ((snake[0][0] + direction[0]) % GRID_WIDTH,
                        (snake[0][1] + direction[1]) % GRID_HEIGHT)

            if new_head in snake[1:]:
                if sounds['crash']:
                    sounds['crash'].play()
                if score > high_score:
                    high_score = score
                    save_highscore()
                state = GAME_OVER
            else:
                snake.insert(0, new_head)
                if new_head == food:
                    score += 10
                    if sounds['eat']:
                        sounds['eat'].play()
                    cx = food[0] * GRID_SIZE + GRID_SIZE // 2
                    cy = food[1] * GRID_SIZE + GRID_SIZE // 2
                    for _ in range(8):
                        particles.append({'x': cx, 'y': cy, 'vx': random.uniform(-3,3), 'vy': random.uniform(-5,-1), 'life': 30})
                    food = (random.randint(0, GRID_WIDTH-1), random.randint(0, GRID_HEIGHT-1))
                    while food in snake:
                        food = (random.randint(0, GRID_WIDTH-1), random.randint(0, GRID_HEIGHT-1))
                else:
                    snake.pop()

            update_particles()

    # ÇİZİM
    if state == MENU:
        draw_menu(mouse_pos)
    else:
        draw_background()
        draw_snake()
        draw_food()
        draw_particles()
        draw_hud()
        if state == PAUSED:
            draw_pause()
        elif state == GAME_OVER:
            draw_game_over(mouse_pos)

    pygame.display.flip()
    clock.tick(60)

music.stop()
save_highscore()
pygame.quit()
sys.exit()