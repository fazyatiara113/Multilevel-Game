import pygame
from pygame.locals import *
from pygame import mixer
import pickle
from os import path

pygame.mixer.pre_init(44100, -16, 2, 512)
mixer.init()
pygame.init()

clock = pygame.time.Clock()
fps = 60

screen_width = 500
screen_height = 500

screen = pygame.display.set_mode((screen_width, screen_height))
pygame.display.set_caption('Platformer')


# FONTS & COLORS
font = pygame.font.SysFont('Bauhaus 93', 40)
font_score = pygame.font.SysFont('Bauhaus 93', 30)
custom_font = pygame.font.SysFont('Comic Sans MS', 30)
small_font = pygame.font.SysFont('Bauhaus 93', 25)
white = (255, 255, 255)
blue = (0, 0, 255)
yellow = (255, 255, 0)


#define game variables
tile_size = 25
game_over = 0
main_menu = True
select_level_menu = False
level = 1
max_levels = 3
score = 0
show_win_screen = False
win_message = ''
paused = False


#load images
sun_img = pygame.image.load('img/sun.png')
bg_img = pygame.image.load('img/sky.png')
restart_img = pygame.transform.scale(pygame.image.load('img/restart_btn.png'), (100, 40))
start_img = pygame.transform.scale(pygame.image.load('img/start_btn.png'), (100, 40))
exit_img = pygame.transform.scale(pygame.image.load('img/exit_btn.png'), (100, 40))
next_img = pygame.transform.scale(pygame.image.load('img/next_btn.png'), (100, 40))
pause_img = pygame.transform.scale(pygame.image.load('img/pause_btn.png'), (40, 40))
replay_img = pygame.transform.scale(pygame.image.load('img/replay_btn.png'), (40, 40))


#load sounds
pygame.mixer.music.load('img/music.wav')
pygame.mixer.music.play(-1, 0.0, 5000)
coin_fx = pygame.mixer.Sound('img/coin.wav')
coin_fx.set_volume(0.5)
jump_fx = pygame.mixer.Sound('img/jump.wav')
jump_fx.set_volume(0.5)
game_over_fx = pygame.mixer.Sound('img/game_over.wav')
game_over_fx.set_volume(0.5)

#Utility
def draw_text(text, font, text_col, x, y, shadow=True, shadow_col=(0, 0, 0), offset=2):
    if shadow:
        # Gambar bayangan terlebih dahulu (di belakang teks utama)
        shadow_img = font.render(text, True, shadow_col)
        screen.blit(shadow_img, (x + offset, y + offset))
    # Gambar teks utama
    img = font.render(text, True, text_col)
    screen.blit(img, (x, y))


#EASY LEVEL GENERATOR
def generate_easy_level(cols: int = 20, rows: int = 20):
    data = [[0 for _ in range(cols)] for _ in range(rows)]

    # ground layer
    for c in range(cols):
        data[rows - 2][c] = 2  # grass
        data[rows - 1][c] = 1  # dirt

    # coins every ~3 tiles
    for c in range(2, cols - 2, 3):
        data[rows - 4][c] = 7

    # exit one tile above the grass
    data[rows - 3][cols - 2] = 8

    return data

#Button Class
class Button():
	def __init__(self, x, y, image):
		self.image = image
		self.rect = self.image.get_rect(topleft=(x, y))
		self.clicked = False

	def draw(self):
		action = False

		#get mouse position
		pos = pygame.mouse.get_pos()

		#check mouseover and clicked conditions
		if self.rect.collidepoint(pos):
			if pygame.mouse.get_pressed()[0] and not self.clicked:
				self.clicked = True
				action = True

		if not pygame.mouse.get_pressed()[0]:
			self.clicked = False


		#draw button
		screen.blit(self.image, self.rect)

		return action


class Player():
	def __init__(self, x, y):
		self.reset(x, y)

	def update(self, game_over):
		dx = 0
		dy = 0
		walk_cooldown = 5
		col_thresh = 20

		if game_over == 0:
			#get keypresses
			key = pygame.key.get_pressed()
			if key[pygame.K_SPACE] and not self.jumped and not self.in_air:
				jump_fx.play()
				self.vel_y = -15
				self.jumped = True
			if not key[pygame.K_SPACE]:
				self.jumped = False
			if key[pygame.K_LEFT]:
				dx -= 2
				self.counter += 1
				self.direction = -1
			if key[pygame.K_RIGHT]:
				dx += 2
				self.counter += 1
				self.direction = 1
			if not key[pygame.K_LEFT] and not key[pygame.K_RIGHT]:
				self.counter = 0
				self.index = 0
				if self.direction == 1:
					self.image = self.images_right[self.index]
				if self.direction == -1:
					self.image = self.images_left[self.index]


			#handle animation
			if self.counter > walk_cooldown:
				self.counter = 0	
				self.index += 1
				if self.index >= len(self.images_right):
					self.index = 0
				if self.direction == 1:
					self.image = self.images_right[self.index]
				if self.direction == -1:
					self.image = self.images_left[self.index]


			#add gravity
			self.vel_y += 1
			if self.vel_y > 10:
				self.vel_y = 10
			dy += self.vel_y

			#check for collision
			self.in_air = True
			for tile in world.tile_list:
				#check for collision in x direction
				if tile[1].colliderect(self.rect.x + dx, self.rect.y, self.width, self.height):
					dx = 0
				#check for collision in y direction
				if tile[1].colliderect(self.rect.x, self.rect.y + dy, self.width, self.height):
					#check if below the ground i.e. jumping
					if self.vel_y < 0:
						dy = tile[1].bottom - self.rect.top
						self.vel_y = 0
					#check if above the ground i.e. falling
					elif self.vel_y >= 0:
						dy = tile[1].top - self.rect.bottom
						self.vel_y = 0
						self.in_air = False


			#check for collision with enemies
			if pygame.sprite.spritecollide(self, blob_group, False):
				game_over = -1
				game_over_fx.play()

			#check for collision with lava
			if pygame.sprite.spritecollide(self, lava_group, False):
				game_over = -1
				game_over_fx.play()

			#check for collision with exit
			if pygame.sprite.spritecollide(self, exit_group, False):
				game_over = 1


			#check for collision with platforms
			for platform in platform_group:
				#collision in the x direction
				if platform.rect.colliderect(self.rect.x + dx, self.rect.y, self.width, self.height):
					dx = 0
				#collision in the y direction
				if platform.rect.colliderect(self.rect.x, self.rect.y + dy, self.width, self.height):
					#check if below platform
					if abs((self.rect.top + dy) - platform.rect.bottom) < col_thresh:
						self.vel_y = 0
						dy = platform.rect.bottom - self.rect.top
					#check if above platform
					elif abs((self.rect.bottom + dy) - platform.rect.top) < col_thresh:
						self.rect.bottom = platform.rect.top - 1
						self.in_air = False
						dy = 0
					#move sideways with the platform
					if platform.move_x != 0:
						self.rect.x += platform.move_direction


			#update player coordinates
			self.rect.x += dx
			self.rect.y += dy


		elif game_over == -1:
			self.image = self.dead_image
			draw_text('GAME OVER!', font, blue, (screen_width // 2) - 200, screen_height // 2)
			if self.rect.y > 200:
				self.rect.y -= 5

		#draw player onto screen
		screen.blit(self.image, self.rect)

		return game_over


	def reset(self, x, y):
		self.images_right = []
		self.images_left = []
		self.index = 0
		self.counter = 0
		for num in range(1, 5):
			img_right = pygame.image.load(f'img/guy{num}.png')
			img_right = pygame.transform.scale(img_right, (tile_size, tile_size))
			img_left = pygame.transform.flip(img_right, True, False)
			self.images_right.append(img_right)
			self.images_left.append(img_left)
		ghost = pygame.image.load('img/ghost.png')
		self.dead_image = pygame.transform.scale(ghost, (tile_size, tile_size))
		self.image = self.images_right[self.index]
		self.rect = self.image.get_rect()
		self.rect.x = x
		self.rect.y = y
		self.width = self.image.get_width()
		self.height = self.image.get_height()
		self.vel_y = 0
		self.jumped = False
		self.direction = 0
		self.in_air = True



class World():
	def __init__(self, data):
		self.tile_list = []

		#load images
		dirt_img = pygame.image.load('img/dirt.png')
		grass_img = pygame.image.load('img/grass.png')

		row_count = 0
		for row in data:
			col_count = 0
			for tile in row:
				if tile == 1:
					img = pygame.transform.scale(dirt_img, (tile_size, tile_size))
					img_rect = img.get_rect()
					img_rect.x = col_count * tile_size
					img_rect.y = row_count * tile_size
					tile = (img, img_rect)
					self.tile_list.append(tile)
				if tile == 2:
					img = pygame.transform.scale(grass_img, (tile_size, tile_size))
					img_rect = img.get_rect()
					img_rect.x = col_count * tile_size
					img_rect.y = row_count * tile_size
					tile = (img, img_rect)
					self.tile_list.append(tile)
				if tile == 3:
					blob = Enemy(col_count * tile_size, row_count * tile_size + 15)
					blob_group.add(blob)
				if tile == 4:
					platform = Platform(col_count * tile_size, row_count * tile_size, 1, 0)
					platform_group.add(platform)
				if tile == 5:
					platform = Platform(col_count * tile_size, row_count * tile_size, 0, 1)
					platform_group.add(platform)
				if tile == 6:
					lava = Lava(col_count * tile_size, row_count * tile_size + (tile_size // 2))
					lava_group.add(lava)
				if tile == 7:
					coin = Coin(col_count * tile_size + (tile_size // 2), row_count * tile_size + (tile_size // 2))
					coin_group.add(coin)
				if tile == 8:
					exit = Exit(col_count * tile_size, row_count * tile_size - (tile_size // 2))
					exit_group.add(exit)
				col_count += 1
			row_count += 1


	def draw(self):
		for tile in self.tile_list:
			screen.blit(tile[0], tile[1])



class Enemy(pygame.sprite.Sprite):
	def __init__(self, x, y):
		pygame.sprite.Sprite.__init__(self)
		self.image = pygame.image.load('img/blob.png')
		self.rect = self.image.get_rect()
		self.rect.x = x
		self.rect.y = y
		self.move_direction = 1
		self.move_counter = 0

	def update(self):
		self.rect.x += self.move_direction
		self.move_counter += 1
		if abs(self.move_counter) > 50:
			self.move_direction *= -1
			self.move_counter *= -1


class Platform(pygame.sprite.Sprite):
	def __init__(self, x, y, move_x, move_y):
		pygame.sprite.Sprite.__init__(self)
		img = pygame.image.load('img/platform.png')
		self.image = pygame.transform.scale(img, (tile_size, tile_size // 2))
		self.rect = self.image.get_rect()
		self.rect.x = x
		self.rect.y = y
		self.move_counter = 0
		self.move_direction = 1
		self.move_x = move_x
		self.move_y = move_y


	def update(self):
		self.rect.x += self.move_direction * self.move_x
		self.rect.y += self.move_direction * self.move_y
		self.move_counter += 1
		if abs(self.move_counter) > 50:
			self.move_direction *= -1
			self.move_counter *= -1


class Lava(pygame.sprite.Sprite):
	def __init__(self, x, y):
		pygame.sprite.Sprite.__init__(self)
		img = pygame.image.load('img/lava.png')
		self.image = pygame.transform.scale(img, (tile_size, tile_size // 2))
		self.rect = self.image.get_rect()
		self.rect.x = x
		self.rect.y = y


class Coin(pygame.sprite.Sprite):
	def __init__(self, x, y):
		pygame.sprite.Sprite.__init__(self)
		img = pygame.image.load('img/coin.png')
		self.image = pygame.transform.scale(img, (tile_size // 2, tile_size // 2))
		self.rect = self.image.get_rect()
		self.rect.center = (x, y)


class Exit(pygame.sprite.Sprite):
	def __init__(self, x, y):
		pygame.sprite.Sprite.__init__(self)
		img = pygame.image.load('img/exit.png')
		self.image = pygame.transform.scale(img, (tile_size, int(tile_size * 1.5)))
		self.rect = self.image.get_rect()
		self.rect.x = x
		self.rect.y = y


#SETUP GAME OBJECTS
player = None
blob_group = pygame.sprite.Group()
platform_group = pygame.sprite.Group()
lava_group = pygame.sprite.Group()
coin_group = pygame.sprite.Group()
exit_group = pygame.sprite.Group()

#create dummy coin for showing the score
score_coin = Coin(tile_size // 2, tile_size // 2)
level_buttons = [Button(130 + (i % 4) * 80, 280 if i < 4 else 330,
                        font_score.render(str(i + 1), True, (255, 0, 0))) for i in range(max_levels)]


#load in level data and create world
if path.exists(f'level{level}_data'):
    with open(f'level{level}_data', 'rb') as f:
        world_data = pickle.load(f)
else:
    world_data = generate_easy_level()
world = World(world_data)


#create buttons
restart_button = Button(screen_width // 2 - 60, screen_height // 2 + 110, restart_img)
start_button = Button(screen_width // 2 - 60, screen_height // 2 - 50, start_img)
exit_button = Button(screen_width // 2 - 60, screen_height // 2 + 10, exit_img)
exit_button_select = Button(20, 440, exit_img)
next_button = Button(screen_width // 2 - 60, screen_height // 2 + 60, next_img)
pause_button = Button(screen_width - 70, 30, pause_img)
replay_button = Button(screen_width - 60, 10, replay_img)

# GAME WIN SCREEN FUNCTION
def game_win_screen():
    screen.blit(bg_img, (0, 0))
    draw_text(win_message, font, blue, screen_width // 2 - 160, screen_height // 2 - 120)
    draw_text(f'Total Score: {score}', font_score, yellow, screen_width // 2 - 80, screen_height // 2 - 60)
    if next_button.draw():      # <‑‑ Next
        return 'next'
    if restart_button.draw():   # <‑‑ Restart ke level 1
        return 'restart'
    if exit_button.draw():      # <‑‑ Keluar game
        return 'exit'
    return None


# RESET LEVEL HELPER
def reset_level(idx):
    global player
    player = Player(100, screen_height - 130)
    blob_group.empty(); platform_group.empty(); coin_group.empty(); lava_group.empty(); exit_group.empty()
    file = f'level{idx}_data'
    if path.exists(file):
        with open(file, 'rb') as f:
            data = pickle.load(f)
    else:
        data = generate_easy_level()
    new_world = World(data)
    return new_world


#MAIN GAME LOOP
run = True
while run:
    clock.tick(fps)

    # ---- 1) HANDLE EVENTS (always pump events to avoid OS freeze) ----
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            run = False

    # ---- 2) WIN SCREEN ----
    if show_win_screen:
       screen.blit(bg_img, (0, 0))
       text_width = font.size(win_message)[0]
       draw_text(win_message, font, blue, (screen_width - text_width) // 2, screen_height // 2 - 120)
       draw_text(f'Total Score: {score}', font_score, yellow, screen_width // 2 - 80, screen_height // 2 - 60)
       if next_button.draw():
          level += 1
          if level <= max_levels:
             show_win_screen = False
             world = reset_level(level)
             game_over = 0
          else:
             win_message = 'ALL LEVELS COMPLETED!' # tetap di win‑screen, tapi tanpa Next (atau matikan Next button)

       elif restart_button.draw():
           level, score = 1, 0
           world = reset_level(level)
           show_win_screen = False
           game_over = 0

       elif exit_button.draw():
           run = False

       pygame.display.update()
       continue

    screen.blit(bg_img, (0, 0))
    screen.blit(sun_img, (100, 100))

    # ---- 3) NORMAL RENDERING ----
    if main_menu:
       draw_text('PLATFORMER', font, blue, screen_width // 2 - 100, 30)
       if not select_level_menu:
           if exit_button.draw(): break
           if start_button.draw():
              select_level_menu = True
       else:
            draw_text('SELECT LEVEL', custom_font, (255, 0, 0), screen_width // 2 - 130, 230)
            for i, btn in enumerate(level_buttons):
                if btn.draw():
                    level = i + 1
                    world = reset_level(level)
                    main_menu = False
                    select_level_menu = False
                    game_over = 0
                    score = 0
            if exit_button_select.draw():
                select_level_menu = False
    else:
       if not paused:
         if pause_button.draw(): paused = True
       else:
         if replay_button.draw(): paused = False
         draw_text('PAUSED', font, blue, screen_width // 2 - 60, screen_height // 2)
         pygame.display.update()
         continue  # Lewati rendering game saat pause

       world.draw()
       if game_over == 0:
            blob_group.update(); platform_group.update()
            if pygame.sprite.spritecollide(player, coin_group, True):
                score += 1; coin_fx.play()
            screen.blit(score_coin.image, (10, 10))
            draw_text('X ' + str(score), font_score, white, tile_size - 10, 10)

       blob_group.draw(screen); platform_group.draw(screen)
       lava_group.draw(screen); coin_group.draw(screen); exit_group.draw(screen)

       game_over = player.update(game_over)

        # player died
       if game_over == -1 and restart_button.draw():
            world = reset_level(level)
            game_over = 0; score = 0

		# level complete
       if game_over == 1:
           # set pesan sesuai level yang BARU saja diselesaikan
           win_message = f'LEVEL {level} COMPLETED!'
           show_win_screen = True     # tampilkan layar kemenangan

    pygame.display.update()

pygame.quit()