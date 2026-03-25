import pygame
from constants import BUTTON_RECT, BUTTON_ACTIVE_COLOR, BUTTON_INACTIVE_COLOR, font_button, BLACK


def draw_button(screen, is_active, text="Бросить кубики"):
    if is_active:
        button_color = BUTTON_ACTIVE_COLOR
    else:
        button_color = BUTTON_INACTIVE_COLOR
    pygame.draw.rect(screen, button_color, BUTTON_RECT)
    pygame.draw.rect(screen, BLACK, BUTTON_RECT, 2)
    text_surf = font_button.render(text, True, BLACK)
    text_rect = text_surf.get_rect(center=BUTTON_RECT.center)
    screen.blit(text_surf, text_rect)


BUILD_BUTTON_RECT = pygame.Rect(1100, 460, 180, 40)


def draw_build_button(screen, is_active, can_build=False):
    if can_build:
        button_color = BUTTON_ACTIVE_COLOR
    else:
        button_color = BUTTON_INACTIVE_COLOR
    pygame.draw.rect(screen, button_color, BUILD_BUTTON_RECT)
    pygame.draw.rect(screen, BLACK, BUILD_BUTTON_RECT, 2)
    text_surf = font_button.render("Построить дома", True, BLACK)
    text_rect = text_surf.get_rect(center=BUILD_BUTTON_RECT.center)
    screen.blit(text_surf, text_rect)


TRADE_BUTTON_RECT = pygame.Rect(1290, 400, 180, 40)


def draw_trade_button(screen, is_active):
    if is_active:
        button_color = BUTTON_ACTIVE_COLOR
    else:
        button_color = BUTTON_INACTIVE_COLOR
    pygame.draw.rect(screen, button_color, TRADE_BUTTON_RECT)
    pygame.draw.rect(screen, BLACK, TRADE_BUTTON_RECT, 2)
    text_surf = font_button.render("Торговать", True, BLACK)
    text_rect = text_surf.get_rect(center=TRADE_BUTTON_RECT.center)
    screen.blit(text_surf, text_rect)


MORTGAGE_BUTTON_RECT = pygame.Rect(1100, 510, 180, 40)


def draw_mortgage_button(screen, has_properties):
    if has_properties:
        button_color = BUTTON_ACTIVE_COLOR
    else:
        button_color = BUTTON_INACTIVE_COLOR
    pygame.draw.rect(screen, button_color, MORTGAGE_BUTTON_RECT)
    pygame.draw.rect(screen, BLACK, MORTGAGE_BUTTON_RECT, 2)
    text_surf = font_button.render("Заложить", True, BLACK)
    text_rect = text_surf.get_rect(center=MORTGAGE_BUTTON_RECT.center)
    screen.blit(text_surf, text_rect)


SELL_HOUSE_BUTTON_RECT = pygame.Rect(1100, 560, 180, 40)


def draw_sell_house_button(screen, can_sell):
    if can_sell:
        button_color = BUTTON_ACTIVE_COLOR
    else:
        button_color = BUTTON_INACTIVE_COLOR
    pygame.draw.rect(screen, button_color, SELL_HOUSE_BUTTON_RECT)
    pygame.draw.rect(screen, BLACK, SELL_HOUSE_BUTTON_RECT, 2)
    text_surf = font_button.render("Продать дом", True, BLACK)
    text_rect = text_surf.get_rect(center=SELL_HOUSE_BUTTON_RECT.center)
    screen.blit(text_surf, text_rect)