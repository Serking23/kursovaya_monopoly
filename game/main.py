import pygame
import random
import pygame_gui as pgui
import os
import datetime
from pygame.locals import *


pygame.init()


manager = pgui.UIManager((1000,800))
font_player_1 = pygame.font.SysFont("Arial",32)
font_player_2 = pygame.font.SysFont("Arial",32)
font_player_3 = pygame.font.SysFont("Arial",32)
font_player_4 = pygame.font.SysFont("Arial",32)

font_chat = pygame.font.SysFont("Arial",16)

chat = pygame.font.SysFont("Times New Roman",14)
chat_box = pygame.Rect(1200,1200,200,200)


# Константы
WIN_WIDTH = 1920
WIN_HEIGHT = 1080

BACKGROUND_COLOR = (255,255,255)
BLACK = (0,0,0)
WHITE = (255,255,255)

NAMES = ["Александр", "Алексей", "Андрей",
         "Антон", "Артём", "Борис", "Вадим", "Валентин", "Валерий", "Василий", "Виктор",
         "Виталий", "Владимир", "Владислав", "Вячеслав", "Геннадий", "Георгий", "Григорий",
         "Даниил", "Денис", "Дмитрий", "Евгений", "Егор", "Иван", "Игорь", "Анна", "Анастасия",
         "Елена", "Ольга", "Татьяна", "Ирина", "Наталья", "Светлана", "Екатерина", "Мария", "Юлия",
         "Ксения", "Дарья", "Виктория", "Полина", "Алина", "Валерия",
         "Вероника", "Алиса", "София", "Арина", "Александра",
         "Елизавета", "Марина", "Людмила"]


messages = ["Вы подключились к чату","Игра началась"]



window_size = (WIN_WIDTH,WIN_HEIGHT)

screen = pygame.display.set_mode(window_size)

screen.fill(BACKGROUND_COLOR)


# Картинка с полем Монополии
pygame.display.set_caption("Монополия (Издание 'Кузбасс')")
monopoly_pole = pygame.image.load('monopoly_playground_v2 (2).png')
monopoly_pole_rect = monopoly_pole.get_rect(left = 0)
screen.blit(monopoly_pole,monopoly_pole_rect)

pygame.display.flip()

# Списки изображений и фигур
images = ['fishka1.png','fishka2.png','fishka3.png','fishka4.png']
figures = ["Автомобиль","Собака","Цилиндр","Корабль","Наперсток","Ботинок","Тачка"]

# Закидываем картинки в переменные
image_yellow = pygame.image.load('fishka1.png').convert_alpha()
image_red = pygame.image.load('fishka2.png').convert_alpha()
image_green = pygame.image.load('fishka3.png').convert_alpha()
image_blue = pygame.image.load('fishka4.png').convert_alpha()

image_yellow.set_colorkey(WHITE)
image_red.set_colorkey(WHITE)
image_green.set_colorkey(WHITE)
image_blue.set_colorkey(WHITE)

# создаем область для отображения картинки
image_rect_yellow = image_yellow.get_rect()
image_rect_yellow.bottomright = (735,740)

image_rect_red = image_red.get_rect()
image_rect_red.bottomright = (780,740)

image_rect_green = image_green.get_rect()
image_rect_green.bottomright = (735,790)

image_rect_blue = image_blue.get_rect()
image_rect_blue.bottomright = (780,790)

# Класс для создания диалоговых окон
class DialogWindow(pgui.elements.UIWindow):
    def __init__(self, position, manager, title, message, buttons):
        super().__init__(
            pygame.Rect(position, (550, 200)),
            manager,
            window_display_title=title,
            object_id='#dialog'
        )

        self.message = pgui.elements.UILabel(
            relative_rect=pygame.Rect(20, 20, 400, 50),
            text=message,
            manager=manager,
            container=self
        )

        self.buttons = {}
        x_pos = 50
        for btn_text in buttons:
            self.buttons[btn_text] = pgui.elements.UIButton(
                relative_rect=pygame.Rect(x_pos, 90, 80, 40),
                text=btn_text,
                manager=manager,
                container=self
            )
            x_pos += 120

# Класс действия на поле
class Playground:
    def __init__(self):
        self.kletki = list(range(40))
        self.kletki_coors_for_player = [(1000,1000),(890,1000),(800,1000),(720,1000),(630,1000),(545,1000),(455,1000),(365,1000),(280,1000),(190,1000)
                                        ,(50,990),(80,870),(80,780),(80,690),(80,600),(80,530),(80,440),(80,350),(80,260)
                                        ,(80,190),(80,70),(240,75),(320,75),(410,75),(495,75),(585,75),(675,75),(755,75),(845,75)
                                        ,(930,75),(1000,75),(1000,200),(1000,270),(1000,360),(1000,460),(1000,540),(1000,620),(1000,710),(1000,800),(1000,880)]
        
        self.kletki_coors_for_bot1   = [(1050, 1000),(930,1000),(840,1000),(760,1000),(670,1000),(585,1000),(495,1000),(405,1000),(320,1000),(230,1000)
                                        ,(50,1050),(120,870),(120,780),(120,690),(120,600),(120,530),(120,440),(120,350),(120,260)
                                        ,(120,190),(120,70),(200,75),(280,75),(370,75),(460,75),(550,75),(635,75),(720,75),(810,75)
                                        ,(890,75),(1050,75),(1050,200),(1050,270),(1050,360),(1050,460),(1050,540),(1050,620),(1050,710),(1050,800),(1050,880)]
        
        self.kletki_coors_for_bot2 = [(1000,1060),(890,1060),(800,1060),(720,1060),(630,1060),(545,1060),(455,1060),(365,1060),(280,1060),(190,1060)
                                        ,(90,1070),(80,910),(80,820),(80,730),(80,640),(80,570),(80,480),(80,390),(80,300)
                                        ,(80,230),(80,110),(240,110),(320,110),(410,110),(495,110),(585,110),(675,110),(755,110),(845,110)
                                        ,(890,110),(1000,110),(1000,230),(1000,310),(1000,400),(1000,490),(1000,580),(1000,660),(1000,750),(1000,840),(1000,920)]
        
        self.kletki_coors_for_bot3 = [(1050,1060),(930,1060),(840,1060),(760,1060),(670,1060),(585,1060),(495,1060),(405,1060),(320,1060),(230,1060)
                                        ,(140,1070),(120,910),(120,820),(120,730),(120,640),(120,570),(120,480),(120,390),(120,300)
                                        ,(120,230),(120,110),(200,110),(280,110),(370,110),(460,110),(550,110),(635,110),(720,110),(810,110)
                                        ,(930,110),(1050,110),(1050,230),(1050,310),(1050,400),(1050,490),(1050,580),(1050,660),(1050,750),(1050,840),(1050,920)]

        self.who_steping = ['player1','bot1','bot2','bot3']


    def player_move(self,steps,player):
         player.position = (player.position + steps) % 40

# Класс игрока
class Player:
    def __init__(self,money,position,image):
        self.money = money
        self.position = position
        self.image = pygame.image.load(image)
        self.image.set_colorkey(WHITE)


def draw_chat(msgs):
    y_pos = 500
    for msg in msgs[-5:]:
        text_surf = font_chat.render(msg + "...",True,(0,0,0))
        screen.blit(text_surf,(1080,y_pos))
        y_pos = y_pos + 25




pygame.display.update()
time_delta = 0

playground = Playground()
player = Player(1500, 0, images[0])
bot1 = Player(1500, 0, images[1])
bot2 = Player(1500, 0, images[2])
bot3 = Player(1500, 0, images[3])

clock = pygame.time.Clock()

# Выбор случайных имен для ботов из списка
name1 = random.choice(NAMES)
NAMES.remove(name1)
name2 = random.choice(NAMES)
NAMES.remove(name2)
name3 = random.choice(NAMES)
NAMES.append(name1)
NAMES.append(name2)

# Создание диалогового окна для броска костей


# время последнего перемещения
last_move_time = pygame.time.get_ticks()

# интервал в миллисекундах (1 секунда)
MOVE_INTERVAL = 1000  
counter = 0

dialog = DialogWindow(
    position=(300, 200),
    manager=manager,
    title='Подтверждение',
    message='Вы уверены?',
    buttons=['Да']
)


# Основной цикл
while True:
    time_delta = clock.tick(60) / 1000.0

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            exit()
        manager.process_events(event)
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            pygame.quit()
            exit()
        if event.type == pgui.UI_BUTTON_PRESSED:
            pass


    current_time = pygame.time.get_ticks()
    now = datetime.datetime.now()
    current_time_str = str(now.strftime("%H:%M:%S"))


    # Счет игроков в партии
    player_score_text = font_player_1.render(f"Ваш счет - {player.money}", True, (171, 165, 0))
    bot1_score_text = font_player_2.render(f"Счет игрока '{name1}' - {bot1.money}", True, (171, 0, 0))
    bot2_score_text = font_player_3.render(f"Счет игрока '{name2}' - {bot2.money}", True, (5, 150, 0))
    bot3_score_text = font_player_4.render(f"Счет игрока '{name3}' - {bot3.money}", True, (0, 4, 71))
    time_text = font_player_4.render(current_time_str,True,(0,0,0))



    screen.fill(BACKGROUND_COLOR)
    screen.blit(monopoly_pole, monopoly_pole_rect)
    screen.blit(player_score_text,(1100,50))
    screen.blit(bot1_score_text, (1100, 150))
    screen.blit(bot2_score_text, (1100, 250))
    screen.blit(bot3_score_text, (1100, 350))
    screen.blit(time_text, (1800, 10))



    # Отрисовка игроков
    player_rect = player.image.get_rect() 
    player_rect.bottomright = (playground.kletki_coors_for_player[player.position])

    bot1_rect = bot1.image.get_rect()
    bot1_rect.bottomright = (playground.kletki_coors_for_bot1[bot1.position])

    bot2_rect = bot1.image.get_rect()
    bot2_rect.bottomright = (playground.kletki_coors_for_bot2[bot2.position])

    bot3_rect = bot1.image.get_rect()
    bot3_rect.bottomright = (playground.kletki_coors_for_bot3[bot3.position])


    # Отображение на экране
    screen.blit(player.image,player_rect)
    screen.blit(bot1.image,bot1_rect)
    screen.blit(bot2.image,bot2_rect)
    screen.blit(bot3.image,bot3_rect)
    draw_chat(messages)
    manager.draw_ui(screen)



    # Линии вокруг чата
    pygame.draw.line(screen,BLACK,(1075,500),(1400,500),width=5)
    pygame.draw.line(screen,BLACK,(1400,500),(1400,700),width=5)
    pygame.draw.line(screen,BLACK,(1400,700),(1075,700),width=5)

    pygame.display.update()





