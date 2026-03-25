import pygame
from constants import font_chat, BLACK, WHITE

messages = [("Вы подключились к чату", BLACK), ("Игра началась", BLACK)]


def add_chat_message(text, color=BLACK):
    messages.append((text, color))
    if len(messages) > 22:
        messages.pop(0)


def draw_chat(screen, msgs):
    y_pos = 520
    pygame.draw.rect(screen, WHITE, (1675, 500, 235, 570))
    for msg, color in msgs[-22:]:
        text_surf = font_chat.render(msg, True, color)
        screen.blit(text_surf, (1420, y_pos))
        y_pos += 25
    pygame.draw.line(screen, BLACK, (1400,500), (1910,500), 5)
    pygame.draw.line(screen, BLACK, (1910,500), (1910,1070), 5)
    pygame.draw.line(screen, BLACK, (1910,1070), (1400,1070), 5)
    pygame.draw.line(screen, BLACK, (1400,1070), (1400,500), 5)