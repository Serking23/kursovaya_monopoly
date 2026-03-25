import pygame
from dataclasses import dataclass
from typing import List, Tuple

pygame.init()

WIN_WIDTH = 1920
WIN_HEIGHT = 1080
BACKGROUND_COLOR = (255, 255, 255)
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GREEN = (0, 200, 0)
GRAY = (200, 200, 200)
RED = (200, 0, 0)

PLAYER_COLORS: List[Tuple[int, int, int]] = [
    (171, 165, 0),
    (171, 0, 0),
    (5, 150, 0),
    (0, 4, 71)
]

STEP_DELAY = 200
ACTION_DELAY = 700
BOT_THINK_DELAY = 1000

STARTING_MONEY = 1500
PASSING_START_BONUS = 200
JAIL_PAYMENT = 50
JAIL_MAX_TURNS = 3
DOUBLES_LIMIT = 3
MAX_HOUSES = 5
HOTEL_THRESHOLD = 5

PROPERTY_TAX = 200
LUXURY_TAX = 100

HOUSE_SCALE = 0.3
PLAYER_ICON_SIZE = 12
HOUSE_OFFSET = 20
HOUSE_BUILD_COST_MULTIPLIER = 0.5

BID_INCREASE_MULTIPLIER = 1.2
MAX_BID_MULTIPLIER = 1.5

VERTICAL_CELLS = {11, 13, 14, 16, 18, 19, 31, 32, 34, 37, 39}

NAMES = ["Александр", "Алексей", "Андрей", "Антон", "Артём", "Борис", "Вадим",
         "Валентин", "Валерий", "Василий", "Виктор", "Виталий", "Владимир",
         "Владислав", "Вячеслав", "Геннадий", "Георгий", "Григорий", "Даниил",
         "Денис", "Дмитрий", "Евгений", "Егор", "Иван", "Игорь", "Анна",
         "Анастасия", "Елена", "Ольга", "Татьяна", "Ирина", "Наталья", "Светлана",
         "Екатерина", "Мария", "Юлия", "Ксения", "Дарья", "Виктория", "Полина",
         "Алина", "Валерия", "Вероника", "Алиса", "София", "Арина", "Александра",
         "Елизавета", "Марина", "Людмила"]

font_player_1 = pygame.font.SysFont("Arial", 32)
font_player_2 = pygame.font.SysFont("Arial", 32)
font_player_3 = pygame.font.SysFont("Arial", 32)
font_player_4 = pygame.font.SysFont("Arial", 32)
font_chat = pygame.font.SysFont("Arial", 16)
font_button = pygame.font.SysFont("Arial", 24)

window_size = (WIN_WIDTH, WIN_HEIGHT)

BUTTON_RECT = pygame.Rect(1100, 400, 180, 50)
BUILD_BUTTON_RECT = pygame.Rect(1100, 460, 180, 50)
TRADE_BUTTON_RECT = pygame.Rect(1100, 520, 180, 50)
BUTTON_ACTIVE_COLOR = GREEN
BUTTON_INACTIVE_COLOR = GRAY
BUTTON_TEXT = "Бросить кубики"