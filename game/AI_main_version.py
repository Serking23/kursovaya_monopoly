import pygame
import random
import pygame_gui as pgui
import datetime
from pygame.locals import *

pygame.init()

# Шрифты
font_player_1 = pygame.font.SysFont("Arial", 32)
font_player_2 = pygame.font.SysFont("Arial", 32)
font_player_3 = pygame.font.SysFont("Arial", 32)
font_player_4 = pygame.font.SysFont("Arial", 32)
font_chat = pygame.font.SysFont("Arial", 16)
font_button = pygame.font.SysFont("Arial", 24)

# Константы
WIN_WIDTH = 1920
WIN_HEIGHT = 1080
BACKGROUND_COLOR = (255, 255, 255)
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GREEN = (0, 200, 0)
GRAY = (200, 200, 200)

# Цвета игроков (для чата и подсветки)
PLAYER_COLORS = [
    (171, 165, 0),   # жёлтый (игрок)
    (171, 0, 0),     # красный (бот1)
    (5, 150, 0),     # зелёный (бот2)
    (0, 4, 71)       # синий (бот3)
]

# Задержки (в миллисекундах)
STEP_DELAY = 200          # задержка между шагами (для плавного движения)
ACTION_DELAY = 700        # пауза после обработки клетки перед сменой хода
BOT_THINK_DELAY = 1000    # задержка перед броском бота

NAMES = ["Александр", "Алексей", "Андрей", "Антон", "Артём", "Борис", "Вадим",
         "Валентин", "Валерий", "Василий", "Виктор", "Виталий", "Владимир",
         "Владислав", "Вячеслав", "Геннадий", "Георгий", "Григорий", "Даниил",
         "Денис", "Дмитрий", "Евгений", "Егор", "Иван", "Игорь", "Анна",
         "Анастасия", "Елена", "Ольга", "Татьяна", "Ирина", "Наталья", "Светлана",
         "Екатерина", "Мария", "Юлия", "Ксения", "Дарья", "Виктория", "Полина",
         "Алина", "Валерия", "Вероника", "Алиса", "София", "Арина", "Александра",
         "Елизавета", "Марина", "Людмила"]

# Сообщения чата теперь хранятся как кортежи (текст, цвет)
messages = [("Вы подключились к чату", BLACK), ("Игра началась", BLACK)]

# Настройки окна
window_size = (WIN_WIDTH, WIN_HEIGHT)
screen = pygame.display.set_mode(window_size)
pygame.display.set_caption("Монополия (Издание 'Кузбасс')")
monopoly_pole = pygame.image.load('images/monopoly_playground_v2 (2).png')
monopoly_pole_rect = monopoly_pole.get_rect(left=0)

# Изображения фишек
image_yellow = pygame.image.load('images/fishka1.png').convert_alpha()
image_red = pygame.image.load('images/fishka2.png').convert_alpha()
image_green = pygame.image.load('images/fishka3.png').convert_alpha()
image_blue = pygame.image.load('images/fishka4.png').convert_alpha()
image_yellow.set_colorkey(WHITE)
image_red.set_colorkey(WHITE)
image_green.set_colorkey(WHITE)
image_blue.set_colorkey(WHITE)

# Класс для диалоговых окон (pygame_gui)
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

# Класс клетки
class Cell:
    def __init__(self, name, cell_type, price=0, rent=0, color=None):
        self.name = name
        self.type = cell_type
        self.price = price
        self.rent = rent
        self.color = color
        self.owner = None

# Создание клеток (40 клеток) – без изменений
cells = [
    Cell("Старт", "start"),
    Cell("Прокопьевск", "property", 60, 2, "darkpurple"),
    Cell("Общественная казна", "community"),
    Cell("Юрга", "property", 60, 4, "darkpurple"),
    Cell("Налог", "tax", 200),
    Cell("Ж/д вокзал", "railroad", 200, 25),
    Cell("Кемерово", "property", 100, 6, "lightblue"),
    Cell("Шанс", "chance"),
    Cell("Белово", "property", 100, 6, "lightblue"),
    Cell("Новокузнецк", "property", 120, 8, "lightblue"),
    Cell("Тюрьма", "jail"),
    Cell("Мундыбаш", "property", 140, 10, "pink"),
    Cell("Энергетическая компания", "utility", 150),
    Cell("Шерегеш", "property", 140, 10, "pink"),
    Cell("Берёзовский", "property", 160, 12, "pink"),
    Cell("Ж/д вокзал", "railroad", 200, 25),
    Cell("Таштагол", "property", 180, 14, "orange"),
    Cell("Общественная казна", "community"),
    Cell("Гурьевск", "property", 180, 14, "orange"),
    Cell("Тайга", "property", 200, 16, "orange"),
    Cell("Бесплатная парковка", "parking"),
    Cell("Полысаево", "property", 220, 18, "red"),
    Cell("Шанс", "chance"),
    Cell("Топки", "property", 220, 18, "red"),
    Cell("Мариинск", "property", 240, 20, "red"),
    Cell("Ж/д вокзал", "railroad", 200, 25),
    Cell("Салаим", "property", 260, 22, "yellow"),
    Cell("Мыски", "property", 260, 22, "yellow"),
    Cell("Водопровод", "utility", 150),
    Cell("Осинники", "property", 280, 24, "yellow"),
    Cell("В тюрьму", "go_to_jail"),
    Cell("Калтан", "property", 300, 26, "green"),
    Cell("Анжеро-Судженск", "property", 300, 26, "green"),
    Cell("Общественная казна", "community"),
    Cell("Киселевск", "property", 320, 28, "green"),
    Cell("Ж/д вокзал", "railroad", 200, 25),
    Cell("Шанс", "chance"),
    Cell("Ленинск-Кузнецкий", "property", 350, 35, "blue"),
    Cell("Налог", "tax", 100),
    Cell("Междуреченск", "property", 400, 50, "blue")
]

# Класс игровой доски (координаты) – без изменений
class Playground:
    def __init__(self):
        self.cells = cells
        self.kletki_coors_for_player = [
            (1000,1000),(890,1000),(800,1000),(720,1000),(630,1000),(545,1000),
            (455,1000),(365,1000),(280,1000),(190,1000), (50,990),(80,870),
            (80,780),(80,690),(80,600),(80,530),(80,440),(80,350),(80,260),
            (80,190),(80,70),(240,75),(320,75),(410,75),(495,75),(585,75),
            (675,75),(755,75),(845,75), (930,75),(1000,75),(1000,200),
            (1000,270),(1000,360),(1000,460),(1000,540),(1000,620),(1000,710),
            (1000,800),(1000,880)
        ]
        self.kletki_coors_for_bot1 = [
            (1050,1000),(930,1000),(840,1000),(760,1000),(670,1000),(585,1000),
            (495,1000),(405,1000),(320,1000),(230,1000), (50,1050),(120,870),
            (120,780),(120,690),(120,600),(120,530),(120,440),(120,350),(120,260),
            (120,190),(120,70),(200,75),(280,75),(370,75),(460,75),(550,75),
            (635,75),(720,75),(810,75), (890,75),(1050,75),(1050,200),
            (1050,270),(1050,360),(1050,460),(1050,540),(1050,620),(1050,710),
            (1050,800),(1050,880)
        ]
        self.kletki_coors_for_bot2 = [
            (1000,1060),(890,1060),(800,1060),(720,1060),(630,1060),(545,1060),
            (455,1060),(365,1060),(280,1060),(190,1060), (90,1070),(80,910),
            (80,820),(80,730),(80,640),(80,570),(80,480),(80,390),(80,300),
            (80,230),(80,110),(240,110),(320,110),(410,110),(495,110),(585,110),
            (675,110),(755,110),(845,110), (890,110),(1000,110),(1000,230),
            (1000,310),(1000,400),(1000,490),(1000,580),(1000,660),(1000,750),
            (1000,840),(1000,920)
        ]
        self.kletki_coors_for_bot3 = [
            (1050,1060),(930,1060),(840,1060),(760,1060),(670,1060),(585,1060),
            (495,1060),(405,1060),(320,1060),(230,1060), (140,1070),(120,910),
            (120,820),(120,730),(120,640),(120,570),(120,480),(120,390),(120,300),
            (120,230),(120,110),(200,110),(280,110),(370,110),(460,110),(550,110),
            (635,110),(720,110),(810,110), (930,110),(1050,110),(1050,230),
            (1050,310),(1050,400),(1050,490),(1050,540),(1050,620),(1050,710),
            (1050,800),(1050,880)
        ]

    def get_cell(self, position):
        return self.cells[position]

# Класс игрока
class Player:
    def __init__(self, money, position, image, name, index):
        self.money = money
        self.position = position
        self.image = image
        self.name = name
        self.index = index
        self.in_jail = False
        self.jail_turns = 0

# Функция добавления цветного сообщения в чат
def add_chat_message(text, color=BLACK):
    messages.append((text, color))
    if len(messages) > 10:
        messages.pop(0)

# Отрисовка чата с учётом цветов
def draw_chat(msgs):
    y_pos = 500
    pygame.draw.rect(screen, WHITE, (1075, 500, 325, 200))
    for msg, color in msgs[-7:]:
        text_surf = font_chat.render(msg, True, color)
        screen.blit(text_surf, (1080, y_pos))
        y_pos += 25
    pygame.draw.line(screen, BLACK, (1075,500), (1400,500), 5)
    pygame.draw.line(screen, BLACK, (1400,500), (1400,700), 5)
    pygame.draw.line(screen, BLACK, (1400,700), (1075,700), 5)

# Создание игроков
playground = Playground()
player = Player(1500, 0, image_yellow, "Игрок", 0)
name1 = random.choice(NAMES); NAMES.remove(name1)
name2 = random.choice(NAMES); NAMES.remove(name2)
name3 = random.choice(NAMES); NAMES.remove(name3)
bot1 = Player(1500, 0, image_red, name1, 1)
bot2 = Player(1500, 0, image_green, name2, 2)
bot3 = Player(1500, 0, image_blue, name3, 3)
players = [player, bot1, bot2, bot3]

# Переменные состояния игры
turn_index = 0
step_phase = "waiting"          # waiting, moving, processing, dialog, action_delay
dice_value = 0
dice1 = dice2 = 0
steps_remaining = 0              # сколько шагов осталось сделать
last_step_time = 0               # время последнего шага (для пошагового движения)
action_end_time = 0              # для задержки после обработки клетки

# Кнопка "Бросить кубики" (pygame)
button_rect = pygame.Rect(1100, 400, 180, 50)
button_active_color = GREEN
button_inactive_color = GRAY
button_text = "Бросить кубики"

# Менеджер pygame_gui (только для диалогов)
manager = pgui.UIManager((WIN_WIDTH, WIN_HEIGHT))
buy_dialog = None

clock = pygame.time.Clock()
last_move_time = pygame.time.get_ticks()  # для задержки бота

# Основной цикл
while True:
    time_delta = clock.tick(60) / 1000.0
    manager.update(time_delta)

    mouse_pos = pygame.mouse.get_pos()
    current_time = pygame.time.get_ticks()

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            exit()
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            pygame.quit()
            exit()

        # Нажатие на кнопку "Бросить кубики" (только если активна фаза и ход игрока)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if button_rect.collidepoint(mouse_pos) and step_phase == "waiting" and turn_index == 0:
                dice1 = random.randint(1, 6)
                dice2 = random.randint(1, 6)
                dice_value = dice1 + dice2
                add_chat_message(f"{players[turn_index].name} бросил {dice1}+{dice2}={dice_value}",
                                 PLAYER_COLORS[turn_index])
                step_phase = "moving"
                steps_remaining = dice_value
                last_step_time = current_time   # запоминаем время для первого шага

        manager.process_events(event)

        # Обработка кнопок в диалоге покупки
        if event.type == pgui.UI_BUTTON_PRESSED:
            if buy_dialog and event.ui_element in buy_dialog.buttons.values():
                cell = playground.get_cell(players[turn_index].position)
                if event.ui_element == buy_dialog.buttons.get("Купить"):
                    if players[turn_index].money >= cell.price:
                        players[turn_index].money -= cell.price
                        cell.owner = turn_index
                        add_chat_message(f"{players[turn_index].name} купил {cell.name}",
                                         PLAYER_COLORS[turn_index])
                    else:
                        add_chat_message(f"Недостаточно средств для покупки {cell.name}",
                                         PLAYER_COLORS[turn_index])
                elif event.ui_element == buy_dialog.buttons.get("Пропустить"):
                    add_chat_message(f"{players[turn_index].name} пропустил покупку {cell.name}",
                                     PLAYER_COLORS[turn_index])
                buy_dialog.kill()
                buy_dialog = None
                # После закрытия диалога сразу переходим к задержке перед сменой хода
                step_phase = "action_delay"
                action_end_time = current_time + ACTION_DELAY

    # Логика хода ботов (только если фаза waiting и ход не человека)
    if turn_index != 0 and step_phase == "waiting":
        if current_time - last_move_time > BOT_THINK_DELAY:
            dice1 = random.randint(1, 6)
            dice2 = random.randint(1, 6)
            dice_value = dice1 + dice2
            add_chat_message(f"{players[turn_index].name} бросил {dice1}+{dice2}={dice_value}",
                             PLAYER_COLORS[turn_index])
            step_phase = "moving"
            steps_remaining = dice_value
            last_step_time = current_time
            last_move_time = current_time   # обновим, чтобы следующий бот ждал

    # --- Пошаговое движение ---
    if step_phase == "moving":
        # Проверяем, пора ли делать следующий шаг
        if current_time - last_step_time >= STEP_DELAY:
            # Делаем один шаг
            old_pos = players[turn_index].position
            new_pos = (old_pos + 1) % 40
            players[turn_index].position = new_pos

            # Проверяем проход через старт (если перешли с 39 на 0)
            if new_pos == 0:
                players[turn_index].money += 200
                add_chat_message(f"{players[turn_index].name} прошёл Старт и получил 200",
                                 PLAYER_COLORS[turn_index])

            steps_remaining -= 1
            last_step_time = current_time

            # Если шаги закончились, переходим к обработке клетки
            if steps_remaining == 0:
                step_phase = "processing"

    # Обработка события клетки
    if step_phase == "processing":
        cell = playground.get_cell(players[turn_index].position)
        if cell.type in ("property", "railroad", "utility"):
            if cell.owner is None:
                if turn_index == 0:  # игрок
                    if players[turn_index].money >= cell.price:
                        buy_dialog = DialogWindow(
                            position=(300, 200),
                            manager=manager,
                            title="Покупка",
                            message=f"Купить {cell.name} за {cell.price}?",
                            buttons=["Купить", "Пропустить"]
                        )
                        step_phase = "dialog"
                    else:
                        add_chat_message(f"У вас недостаточно денег для покупки {cell.name}",
                                         PLAYER_COLORS[turn_index])
                        step_phase = "action_delay"
                        action_end_time = current_time + ACTION_DELAY
                else:  # бот
                    if players[turn_index].money >= cell.price:
                        players[turn_index].money -= cell.price
                        cell.owner = turn_index
                        add_chat_message(f"{players[turn_index].name} купил {cell.name}",
                                         PLAYER_COLORS[turn_index])
                    else:
                        add_chat_message(f"{players[turn_index].name} не смог купить {cell.name}",
                                         PLAYER_COLORS[turn_index])
                    step_phase = "action_delay"
                    action_end_time = current_time + ACTION_DELAY
            elif cell.owner != turn_index:
                owner = players[cell.owner]
                rent = cell.rent
                players[turn_index].money -= rent
                owner.money += rent
                add_chat_message(f"{players[turn_index].name} заплатил аренду {rent} игроку {owner.name}",
                                 PLAYER_COLORS[turn_index])
                step_phase = "action_delay"
                action_end_time = current_time + ACTION_DELAY
            else:
                # Своя клетка – ничего не делаем, просто пауза
                step_phase = "action_delay"
                action_end_time = current_time + ACTION_DELAY
        elif cell.type == "tax":
            tax = cell.price
            players[turn_index].money -= tax
            add_chat_message(f"{players[turn_index].name} заплатил налог {tax}",
                             PLAYER_COLORS[turn_index])
            step_phase = "action_delay"
            action_end_time = current_time + ACTION_DELAY
        elif cell.type in ("chance", "community"):
            bonus = random.choice([-50, -20, 0, 20, 50, 100])
            players[turn_index].money += bonus
            if bonus > 0:
                add_chat_message(f"{players[turn_index].name} получил {bonus} из {cell.type}",
                                 PLAYER_COLORS[turn_index])
            elif bonus < 0:
                add_chat_message(f"{players[turn_index].name} потерял {-bonus} из {cell.type}",
                                 PLAYER_COLORS[turn_index])
            else:
                add_chat_message(f"{players[turn_index].name} ничего не получил из {cell.type}",
                                 PLAYER_COLORS[turn_index])
            step_phase = "action_delay"
            action_end_time = current_time + ACTION_DELAY
        elif cell.type == "go_to_jail":
            players[turn_index].position = 10
            players[turn_index].in_jail = True
            add_chat_message(f"{players[turn_index].name} отправлен в тюрьму",
                             PLAYER_COLORS[turn_index])
            step_phase = "action_delay"
            action_end_time = current_time + ACTION_DELAY
        elif cell.type in ("jail", "parking", "start"):
            step_phase = "action_delay"
            action_end_time = current_time + ACTION_DELAY
        else:
            step_phase = "action_delay"
            action_end_time = current_time + ACTION_DELAY

    # Задержка после действия (action_delay) – переключаем ход
    if step_phase == "action_delay" and current_time >= action_end_time:
        turn_index = (turn_index + 1) % 4
        step_phase = "waiting"
        # Если следующий игрок бот, запоминаем время для его задержки
        if turn_index != 0:
            last_move_time = current_time

    # Отрисовка
    screen.fill(BACKGROUND_COLOR)
    screen.blit(monopoly_pole, monopoly_pole_rect)

    # Информация о игроках с подсветкой текущего
    player_text = f"{'▶ ' if turn_index == 0 else '  '}{player.name}: {player.money}"
    bot1_text = f"{'▶ ' if turn_index == 1 else '  '}{bot1.name}: {bot1.money}"
    bot2_text = f"{'▶ ' if turn_index == 2 else '  '}{bot2.name}: {bot2.money}"
    bot3_text = f"{'▶ ' if turn_index == 3 else '  '}{bot3.name}: {bot3.money}"

    player_score_text = font_player_1.render(player_text, True, PLAYER_COLORS[0])
    bot1_score_text = font_player_2.render(bot1_text, True, PLAYER_COLORS[1])
    bot2_score_text = font_player_3.render(bot2_text, True, PLAYER_COLORS[2])
    bot3_score_text = font_player_4.render(bot3_text, True, PLAYER_COLORS[3])
    time_text = font_player_4.render(datetime.datetime.now().strftime("%H:%M:%S"), True, BLACK)

    screen.blit(player_score_text, (1100, 50))
    screen.blit(bot1_score_text, (1100, 150))
    screen.blit(bot2_score_text, (1100, 250))
    screen.blit(bot3_score_text, (1100, 350))
    screen.blit(time_text, (1800, 10))

    # Информация о кубиках
    if dice_value > 0:
        dice_text = font_chat.render(f"Кубики: {dice1} {dice2}", True, BLACK)
        screen.blit(dice_text, (1100, 475))

    # Отрисовка фишек
    player_rect = player.image.get_rect()
    player_rect.bottomright = playground.kletki_coors_for_player[player.position]
    screen.blit(player.image, player_rect)

    bot1_rect = bot1.image.get_rect()
    bot1_rect.bottomright = playground.kletki_coors_for_bot1[bot1.position]
    screen.blit(bot1.image, bot1_rect)

    bot2_rect = bot2.image.get_rect()
    bot2_rect.bottomright = playground.kletki_coors_for_bot2[bot2.position]
    screen.blit(bot2.image, bot2_rect)

    bot3_rect = bot3.image.get_rect()
    bot3_rect.bottomright = playground.kletki_coors_for_bot3[bot3.position]
    screen.blit(bot3.image, bot3_rect)


    pygame.draw.circle(screen,(0,0,0),(700,500),10,10,True,True,True,True)

    # Отрисовка кнопки (активна только если фаза waiting и ход игрока)
    if step_phase == "waiting" and turn_index == 0:
        button_color = button_active_color
    else:
        button_color = button_inactive_color
    pygame.draw.rect(screen, button_color, button_rect)
    pygame.draw.rect(screen, BLACK, button_rect, 2)
    text_surf = font_button.render(button_text, True, BLACK)
    text_rect = text_surf.get_rect(center=button_rect.center)
    screen.blit(text_surf, text_rect)

    # Чат и gui
    draw_chat(messages)
    manager.draw_ui(screen)

    pygame.display.update()


