import pygame
import random
import pygame_gui as pgui
import datetime
from typing import List, Tuple, Optional

from constants import (
    WIN_WIDTH, WIN_HEIGHT, window_size, BACKGROUND_COLOR, BLACK, WHITE, GREEN, RED,
    PLAYER_COLORS, STEP_DELAY, ACTION_DELAY, BOT_THINK_DELAY, NAMES,
    font_player_1, font_player_2, font_player_3, font_player_4, font_chat,
    STARTING_MONEY, PASSING_START_BONUS, JAIL_PAYMENT, JAIL_MAX_TURNS,
    DOUBLES_LIMIT, MAX_HOUSES, VERTICAL_CELLS, HOUSE_SCALE, HOUSE_OFFSET,
    DICE_DISPLAY_TIME
)
from cell import cells, COLOR_GROUPS, HOUSE_RENTS, PRICE_TEXT_COORDS
from player import Player
from board import Playground
from dialogs import DialogWindow, TradeDialog
from utils import add_chat_message, draw_chat, messages
import game_state as gs
import ui_components
from game_logic import (
    get_owned_color_groups, get_buildable_properties, calculate_rent,
    get_player_properties, calculate_property_value,
    handle_bot_jail_turn, handle_bot_regular_turn,
    check_elimination, check_win_condition, next_turn,
    process_tax, process_chance_community, process_go_to_jail,
    process_free_parking, process_jail_visit, roll_dice
)

chance_cards_action   = ['Перейдите на поле "GO"','Отправляйтесь в Тюрьму','Вернитесь на три поля назад','Перейдите на Междуреченск','Перейдите на ближайшую железную дорогу','Перейдите на ближайшее Предприятие(если занято - бросьте кубики и заплатите в 10 раз больше выпавшего числа)','Перейдите на Таштагол','Перейдите на Мариинск','Перейдите на РЖД_1','Выход из тюрьмы бесплатно(можете использовать позже)','Штраф за превышение скорости(заплатите 15)','Налог на капитальный ремонт (платите 25 за каждый дом и 100 за каждый отель)','Банк выплачивает вам дивиденды (получите 50)','Ваша страховка по строительству закончена (получите 100)','Штраф за вождение в нетрезвом виде (заплатите 20)','Председатель правления выплачивает вам (заплатите по 50 каждому игроку)']
community_card_action = ['Банковская ошибка в вашу пользу(Получите 200)','Продажа акций (Получите 50)','Наследство(Получите 100)','Возврат подоходного налога(Получите 20)','Срок вклада в банке истек(Получите 100)','Выиграли в конкурсе красоты(Получите 10)','Страховой взнос возвращается(Получите 100)','Ежегодный взнос в фонд помощи(Получите по 10 с каждого игрока)','Оплата услуг и доктора(Заплатите 50)','Оплата обучения(Заплатите 50)','Больничный сбор(заплатите 100)','Уплата налогов(заплатите 25)','Перейдите на поле "GO"','Отправляйтесь в Тюрьму','Выход из тюрьмы бесплатно(можете использовать позже)','Областной ремонт(Платите 40 за каждый дом и 115 за каждый отель)']
player_is_have_free_jail_card = False

def get_owned_color_groups(player_index):
    owned_groups = []
    for color, positions in COLOR_GROUPS.items():
        owned_all = True
        for pos in positions:
            cell = cells[pos]
            if cell.owner != player_index:
                owned_all = False
                break
        if owned_all:
            owned_groups.append(color)
    return owned_groups


def get_buildable_properties(player_index):
    owned_groups = get_owned_color_groups(player_index)
    buildable = []
    for color in owned_groups:
        color_cells = [cells[pos] for pos in COLOR_GROUPS[color]]
        min_houses = min(c.houses for c in color_cells)
        max_houses = max(c.houses for c in color_cells)
        
        if max_houses >= 5:
            continue
        
        for cell in color_cells:
            if cell.houses == min_houses and cell.houses < 5:
                buildable.append(cell)
    return buildable


def get_sellable_properties(player_index):
    player_props = get_player_properties(player_index)
    sellable = []
    for cell in player_props:
        if cell.houses == 0 or cell.type != "property":
            continue
        if not cell.color:
            continue
        color_cells = [cells[pos] for pos in COLOR_GROUPS[cell.color] if cells[pos].owner == player_index]
        if len(color_cells) < 2:
            sellable.append(cell)
            continue
        min_houses = min(c.houses for c in color_cells)
        max_houses = max(c.houses for c in color_cells)
        
        if cell.houses == max_houses and max_houses - min_houses <= 1:
            sellable.append(cell)
    return sellable


def calculate_rent(cell, dice_value=0):
    if cell.type == "railroad":
        owner_railroads = sum(1 for c in cells if c.type == "railroad" and c.owner == cell.owner)
        railroad_rents = {1: 25, 2: 50, 3: 100, 4: 200}
        return railroad_rents.get(owner_railroads, 25)
    
    if cell.type == "utility":
        owner_utilities = sum(1 for c in cells if c.type == "utility" and c.owner == cell.owner)
        if owner_utilities == 2:
            return dice_value * 10
        return dice_value * 4
    
    if cell.type == "property":
        base_rent = cell.rent
        
        if cell.color:
            color_cells = COLOR_GROUPS.get(cell.color, [])
            owned_all = all(cells[pos].owner == cell.owner for pos in color_cells)
            if owned_all and len(color_cells) > 1:
                base_rent *= 2
        
        if cell.houses == 0:
            return base_rent
        
        if cell.houses == 5:
            return base_rent * 4
        return base_rent * cell.houses
    
    return cell.rent


def start_auction(cell):
    gs.auction_cell = cell
    gs.auction_current_bid = 0
    gs.auction_bidder = None
    gs.auction_active = True
    gs.auction_passed_bots = []
    
    bot_names = [p.name for p in players if p.index != 0 and not p.eliminated and p.money > 0]
    if not bot_names:
        add_chat_message(f"Аукцион {cell.name} закончился - никто не участвовал",
                         PLAYER_COLORS[gs.turn_index])
        gs.auction_active = False
        gs.step_phase = "action_delay"
        gs.action_end_time = current_time + ACTION_DELAY
        return
    
    random.shuffle(bot_names)
    gs.auction_bots_order = bot_names
    
    process_auction_bots()


def process_auction_bots():
    cell = gs.auction_cell
    max_bid_bot = cell.price * 3 // 2
    max_bid_player = cell.price * 3
    
    available_bots = [b for b in gs.auction_bots_order if b not in gs.auction_passed_bots]
    bots_count = len(available_bots)
    
    if bots_count == 0:
        winner = players[gs.auction_bidder] if gs.auction_bidder is not None else None
        if winner:
            winner.money -= gs.auction_current_bid
            cell.owner = gs.auction_bidder
            gs.auction_active = False
            add_chat_message(f"{winner.name} выиграл аукцион {cell.name} за {gs.auction_current_bid}₽",
                             PLAYER_COLORS[gs.auction_bidder])
        else:
            gs.auction_active = False
            add_chat_message(f"Аукцион {cell.name} завершён без победителя", BLACK)
        gs.step_phase = "action_delay"
        gs.action_end_time = 0
        return
    
    bots_in_round = min(3, bots_count)
    
    start_idx = 0
    
    for i in range(bots_in_round):
        if i >= bots_count:
            break
        bot_name = available_bots[(start_idx + i) % bots_count]
        
        if bot_name in gs.auction_passed_bots:
            continue
        
        bot = None
        for p in players:
            if p.name == bot_name:
                bot = p
                break
        
        if bot and bot.money > gs.auction_current_bid:
            if gs.auction_current_bid >= max_bid_bot:
                if bot_name not in gs.auction_passed_bots:
                    gs.auction_passed_bots.append(bot_name)
                    add_chat_message(f"{bot.name} пасс (достиг максимума)", PLAYER_COLORS[bot.index])
            else:
                bid_increase = random.randint(10, min(50, cell.price // 4))
                new_bid = min(gs.auction_current_bid + bid_increase, bot.money, max_bid)
                if new_bid > gs.auction_current_bid:
                    gs.auction_current_bid = new_bid
                    gs.auction_bidder = bot.index
                    add_chat_message(f"{bot.name} повышает до {new_bid}₽ за {cell.name}",
                                     PLAYER_COLORS[bot.index])
        
        if gs.auction_current_bid == highest_bid:
            break
    
    if gs.auction_bidder is not None:
        show_auction_dialog()
    else:
        add_chat_message(f"Аукцион {cell.name} закончился - никто не сделал ставку",
                         BLACK)
        gs.auction_active = False
        gs.step_phase = "action_delay"
        gs.action_end_time = 0


def show_auction_dialog():
    cell = gs.auction_cell
    bidder_name = players[gs.auction_bidder].name if gs.auction_bidder is not None else "Нет"
    current_bid = gs.auction_current_bid
    
    gs.buy_dialog = DialogWindow(
        position=(300, 200),
        manager=manager,
        title=f"Аукцион: {cell.name}",
        message=f"Текущая ставка: {current_bid}₽ (от {bidder_name})\nПовысить до 2x цены ({cell.price * 2}₽)?",
        buttons=["Повысить", "Отказаться"]
    )
    gs.step_phase = "auction"


def handle_auction_bid(action):
    cell = gs.auction_cell
    if action == "Повысить":
        if players[0].money >= gs.auction_current_bid:
            players[0].money -= gs.auction_current_bid
            cell.owner = 0
            gs.auction_active = False
            add_chat_message(f"{players[0].name} выиграл аукцион {cell.name} за {gs.auction_current_bid}₽",
                             PLAYER_COLORS[0])
            gs.step_phase = "action_delay"
            gs.action_end_time = 0
        else:
            add_chat_message(f"Недостаточно денег для повышения ставки!", PLAYER_COLORS[0])
            return
    else:
        add_chat_message(f"{players[0].name} отказался от аукциона {cell.name}", PLAYER_COLORS[0])
        winner = players[gs.auction_bidder] if gs.auction_bidder is not None else None
        if winner:
            winner.money -= gs.auction_current_bid
            cell.owner = gs.auction_bidder
            gs.auction_active = False
            add_chat_message(f"{winner.name} выиграл аукцион {cell.name} за {gs.auction_current_bid}₽",
                             PLAYER_COLORS[gs.auction_bidder])
        gs.step_phase = "action_delay"
        gs.action_end_time = 0
    
    if gs.buy_dialog:
        gs.buy_dialog.kill()
        gs.buy_dialog = None


def get_player_properties(player_index):
    return [c for c in cells if c.owner == player_index]


def can_trade_property(cell, player_index):
    if cell.houses > 0:
        return False
    if not cell.color:
        return True
    color_cells = [cells[pos] for pos in COLOR_GROUPS[cell.color] if cells[pos].owner == player_index]
    for c in color_cells:
        if c.houses > 0:
            return False
    return True


def calculate_property_value(cell):
    base_value = cell.price
    house_value = cell.houses * cell.house_price
    return base_value + house_value


def start_trade_with_partner(partner_index):
    if partner_index == gs.turn_index:
        return
    gs.trade_active = True
    gs.trade_partner_index = partner_index
    gs.trade_offer_properties = []
    gs.trade_offer_money = 0
    gs.trade_request_properties = []
    gs.trade_request_money = 0
    
    player_props = [c for c in get_player_properties(gs.turn_index) if can_trade_property(c, gs.turn_index)]
    partner_props = [c for c in get_player_properties(partner_index) if can_trade_property(c, partner_index)]
    partner_name = players[partner_index].name
    
    add_chat_message(f"{players[gs.turn_index].name} предлагает торговать игроку {partner_name}",
                     PLAYER_COLORS[gs.turn_index])
    
    player_money = players[gs.turn_index].money
    partner_money = players[partner_index].money
    
    gs.trade_dialog = TradeDialog(
        position=(350, 80),
        manager=manager,
        title=f"Торговля с {partner_name}",
        player_money=player_money,
        partner_money=partner_money,
        player_props=player_props,
        partner_props=partner_props,
        partner_name=partner_name
    )


def evaluate_bot_trade_offer():
    offer_value = sum(calculate_property_value(c) for c in gs.trade_offer_properties) + gs.trade_offer_money
    request_value = sum(calculate_property_value(c) for c in gs.trade_request_properties) + gs.trade_request_money
    
    bot_index = gs.trade_partner_index
    player_index = gs.turn_index
    
    will_lose_monopoly = False
    will_gain_monopoly = False
    
    for cell in gs.trade_request_properties:
        if cell.color:
            color_cells = COLOR_GROUPS.get(cell.color, [])
            owned_after = 0
            for pos in color_cells:
                if cells[pos].owner == bot_index and cell != cells[pos]:
                    owned_after += 1
                if cell == cells[pos]:
                    owned_after += 1
            if owned_after == len(color_cells):
                will_gain_monopoly = True
    
    for cell in gs.trade_offer_properties:
        if cell.color:
            color_cells = COLOR_GROUPS.get(cell.color, [])
            owned_after = 0
            for pos in color_cells:
                if cells[pos].owner == bot_index and cell != cells[pos]:
                    owned_after += 1
            if len(color_cells) - owned_after == 1 and owned_after > 0:
                will_lose_monopoly = True
    
    if will_lose_monopoly and not will_gain_monopoly:
        return False
    if will_gain_monopoly and offer_value <= request_value * 1.2:
        return True
    if offer_value >= request_value:
        return True
    
    return False


def execute_trade():
    can_trade = True
    for c in gs.trade_offer_properties:
        if not can_trade_property(c, gs.turn_index):
            can_trade = False
            break
    for c in gs.trade_request_properties:
        if not can_trade_property(c, gs.trade_partner_index):
            can_trade = False
            break
    
    if not can_trade:
        add_chat_message("Нельзя обменять поле с постройками!", PLAYER_COLORS[gs.turn_index])
        gs.trade_active = False
        gs.trade_dialog = None
        return
    
    if evaluate_bot_trade_offer():
        for cell in gs.trade_offer_properties:
            cell.owner = gs.trade_partner_index
        for cell in gs.trade_request_properties:
            cell.owner = gs.turn_index
        
        players[gs.turn_index].money -= gs.trade_offer_money
        players[gs.trade_partner_index].money += gs.trade_offer_money
        players[gs.trade_partner_index].money -= gs.trade_request_money
        players[gs.turn_index].money += gs.trade_request_money
        
        give = ", ".join([c.name for c in gs.trade_offer_properties]) if gs.trade_offer_properties else "ничего"
        get = ", ".join([c.name for c in gs.trade_request_properties]) if gs.trade_request_properties else "ничего"
        
        money_give = f" + {gs.trade_offer_money}₽" if gs.trade_offer_money else ""
        money_get = f" + {gs.trade_request_money}₽" if gs.trade_request_money else ""
        
        add_chat_message(f"ТРЕЙД: {players[gs.turn_index].name} → {give}{money_give} | ← {get}{money_get}",
                         PLAYER_COLORS[gs.turn_index])
    else:
        partner_name = players[gs.trade_partner_index].name
        add_chat_message(f"{partner_name} отклонил предложение (невыгодно)", PLAYER_COLORS[gs.trade_partner_index])
    
    gs.trade_active = False
    gs.trade_partner_index = None
    gs.trade_offer_properties = []
    gs.trade_offer_money = 0
    gs.trade_request_properties = []
    gs.trade_request_money = 0
    if gs.trade_dialog:
        gs.trade_dialog.kill()
        gs.trade_dialog = None


def roll_dice() -> Tuple[int, int]:
    dice1 = random.randint(1, 6)
    dice2 = random.randint(1, 6)
    return dice1, dice2


def handle_bot_jail_turn(bot: Player, current_time: int) -> bool:
    if bot.money >= JAIL_PAYMENT:
        bot.money -= JAIL_PAYMENT
        bot.in_jail = False
        bot.jail_turns = 0
        add_chat_message(f"{bot.name} заплатил {JAIL_PAYMENT} и вышел из тюрьмы",
                         PLAYER_COLORS[bot.index])
        gs.dice1, gs.dice2 = roll_dice()
        gs.dice_value = gs.dice1 + gs.dice2
        add_chat_message(f"{bot.name} бросил {gs.dice1}+{gs.dice2}={gs.dice_value}",
                         PLAYER_COLORS[bot.index])
        gs.step_phase = "moving"
        gs.steps_remaining = gs.dice_value
        return True
    
    gs.dice1, gs.dice2 = roll_dice()
    gs.dice_value = gs.dice1 + gs.dice2
    add_chat_message(f"{bot.name} бросил {gs.dice1}+{gs.dice2}={gs.dice_value} в тюрьме",
                     PLAYER_COLORS[bot.index])
    
    if gs.dice1 == gs.dice2:
        bot.in_jail = False
        bot.jail_turns = 0
        add_chat_message(f"{bot.name} выбросил дубль и вышел из тюрьмы!",
                         PLAYER_COLORS[bot.index])
        gs.step_phase = "moving"
        gs.steps_remaining = gs.dice_value
        return True
    
    bot.jail_turns += 1
    add_chat_message(f"{bot.name} провёл ход в тюрьме ({bot.jail_turns}/{JAIL_MAX_TURNS})",
                     PLAYER_COLORS[bot.index])
    
    if bot.jail_turns >= JAIL_MAX_TURNS:
        bot.money -= JAIL_PAYMENT
        bot.in_jail = False
        bot.jail_turns = 0
        add_chat_message(f"{bot.name} провёл {JAIL_MAX_TURNS} хода в тюрьме и заплатил {JAIL_PAYMENT}",
                         PLAYER_COLORS[bot.index])
        gs.step_phase = "moving"
        gs.steps_remaining = gs.dice_value
        return True
    
    gs.step_phase = "action_delay"
    gs.action_end_time = current_time + ACTION_DELAY
    return False


def handle_bot_regular_turn(bot: Player) -> None:
    gs.dice1, gs.dice2 = roll_dice()
    gs.dice_value = gs.dice1 + gs.dice2
    add_chat_message(f"{bot.name} бросил {gs.dice1}+{gs.dice2}={gs.dice_value}",
                     PLAYER_COLORS[bot.index])
    gs.step_phase = "moving"
    gs.steps_remaining = gs.dice_value


def check_elimination() -> bool:
    current_player = players[gs.turn_index]
    if current_player.money < 0:
        current_player.eliminated = True
        add_chat_message(f"{current_player.name} обанкротился и выбыл из игры!",
                         PLAYER_COLORS[gs.turn_index])
        return True
    return False


def check_win_condition() -> bool:
    active_players = [p for p in players if not p.eliminated]
    if len(active_players) == 1:
        gs.game_over = True
        gs.winner_index = active_players[0].index
        add_chat_message(f"ПОБЕДИТЕЛЬ: {active_players[0].name}! Поздравляем!",
                         PLAYER_COLORS[active_players[0].index])
        gs.step_phase = "game_over"
        return True
    return False


def next_turn(current_time: int) -> None:
    if gs.dice1 == gs.dice2 and not players[gs.turn_index].in_jail:
        gs.doubles_count += 1
        if gs.doubles_count >= DOUBLES_LIMIT:
            players[gs.turn_index].position = 10
            players[gs.turn_index].in_jail = True
            players[gs.turn_index].jail_turns = 0
            gs.doubles_count = 0
            add_chat_message(f"{players[gs.turn_index].name} выбросил три дубля подряд и отправлен в тюрьму!",
                             PLAYER_COLORS[gs.turn_index])
    else:
        if gs.dice1 == gs.dice2:
            add_chat_message(f"{players[gs.turn_index].name} выбросил дубль! Ещё один ход!",
                             PLAYER_COLORS[gs.turn_index])
        else:
            gs.doubles_count = 0
        
        while True:
            gs.turn_index = (gs.turn_index + 1) % len(players)
            if not players[gs.turn_index].eliminated:
                break
    
    gs.step_phase = "waiting"
    if gs.turn_index != 0:
        gs.last_move_time = current_time
 

pygame.init()

screen = pygame.display.set_mode(window_size)
pygame.display.set_caption("Монополия (Издание 'Кузбасс')")
monopoly_pole = pygame.image.load("game/images/monopoly_playground_v2 (2).png")
monopoly_pole_rect = monopoly_pole.get_rect(left=0)

image_yellow = pygame.image.load('game/images/fishka1.png').convert_alpha()
image_red = pygame.image.load('game/images/fishka2.png').convert_alpha()
image_green = pygame.image.load('game/images/fishka3.png').convert_alpha()
image_blue = pygame.image.load('game/images/fishka4.png').convert_alpha()
home_icon = pygame.image.load('game/images/home.png').convert_alpha()
home_icon.set_colorkey(WHITE)
hotel_icon = pygame.image.load('game/images/hotel.png').convert_alpha()
hotel_icon.set_colorkey(WHITE)
home_icon_small = pygame.transform.scale(home_icon, 
    (int(home_icon.get_width() * 0.3), int(home_icon.get_height() * 0.3)))
hotel_icon_small = pygame.transform.scale(hotel_icon, 
    (int(hotel_icon.get_width() * 0.3), int(hotel_icon.get_height() * 0.3)))
image_yellow.set_colorkey(WHITE)
image_red.set_colorkey(WHITE)
image_green.set_colorkey(WHITE)
image_blue.set_colorkey(WHITE)

playground = Playground()
player = Player(1500, 0, image_yellow, "Игрок", 0)
name1 = random.choice(NAMES); NAMES.remove(name1)
name2 = random.choice(NAMES); NAMES.remove(name2)
name3 = random.choice(NAMES); NAMES.remove(name3)
bot1 = Player(1500, 0, image_red, name1, 1)
bot2 = Player(1500, 0, image_green, name2, 2)
bot3 = Player(1500, 0, image_blue, name3, 3)
players = [player, bot1, bot2, bot3]

manager = pgui.UIManager((WIN_WIDTH, WIN_HEIGHT))

clock = pygame.time.Clock()

while True:
    time_delta = clock.tick(60) / 1000.0
    manager.update(time_delta)

    

    mouse_pos = pygame.mouse.get_pos()
    current_time = pygame.time.get_ticks()

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            exit()
        if event.type == pgui.UI_WINDOW_CLOSE:
            if event.ui_element == gs.jail_dialog:
                gs.jail_dialog = DialogWindow(
                            position=(300, 200),
                            manager=manager,
                            title="Тюрьма",
                            message="Что вы хотите сделать?",
                            buttons=["Бросить кубики", "Заплатить 50₽"]
                        )
                gs.step_phase = 'jail_dialog'
        if event.type == pgui.UI_WINDOW_CLOSE:
            if event.ui_element == gs.buy_dialog:
                gs.step_phase = 'waiting'
                next_turn(current_time)
        if event.type == pgui.UI_WINDOW_CLOSE:
            if event.ui_element == gs.trade_dialog:
                gs.trade_active = False
                gs.trade_partner_index = None
                gs.trade_offer_properties = []
                gs.trade_request_properties = []
                gs.trade_dialog.kill()
                gs.trade_dialog = None
        if event.type ==  pgui.UI_WINDOW_CLOSE:
            if event.ui_element == gs.build_dialog:
                gs.build_dialog.kill()
                gs.build_dialog = None
                if gs.step_phase == 'build_dialog' or gs.step_phase == 'mortgage_dialog' or gs.step_phase == 'sell_house_dialog':
                    gs.step_phase = 'waiting'
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            pygame.quit()
            exit()

        if gs.game_over:
            manager.process_events(event)
            continue

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if ui_components.BUTTON_RECT.collidepoint(mouse_pos) and gs.step_phase == "waiting" and gs.turn_index == 0 and not gs.auction_active:
                player_obj = players[gs.turn_index]
                
                if player_obj.in_jail:
                    if gs.jail_dialog is None:
                        jail_buttons = ["Бросить кубики", "Заплатить 50₽"]
                        if player_obj.jail_free_cards > 0:
                            jail_buttons.append(f"Использовать карту ({player_obj.jail_free_cards})")
                        gs.jail_dialog = DialogWindow(
                            position=(300, 200),
                            manager=manager,
                            title="Тюрьма",
                            message="Что вы хотите сделать?",
                            buttons=jail_buttons
                        )
                        gs.step_phase = "jail_dialog"
                else:
                    gs.dice1 = random.randint(1, 6)
                    gs.dice2 = random.randint(1, 6)
                    gs.dice_value = gs.dice1 + gs.dice2
                    add_chat_message(f"{players[gs.turn_index].name} бросил {gs.dice1}+{gs.dice2}={gs.dice_value}",
                                     PLAYER_COLORS[gs.turn_index])
                    gs.step_phase = "moving"
                    gs.steps_remaining = gs.dice_value
                    gs.last_step_time = current_time
            
            if ui_components.BUILD_BUTTON_RECT.collidepoint(mouse_pos) and gs.step_phase == "waiting" and gs.turn_index == 0 and not gs.auction_active:
                buildable = get_buildable_properties(gs.turn_index)
                if buildable:
                    build_options = [f"{c.name} ({c.house_price}₽)" for c in buildable]
                    gs.build_dialog = DialogWindow(
                        position=(400, 200),
                        manager=manager,
                        title="Постройка домов",
                        message="Выберите участок для постройки:",
                        buttons=build_options[:6]
                    )
                    gs.step_phase = "build_dialog"

            if ui_components.MORTGAGE_BUTTON_RECT.collidepoint(mouse_pos) and gs.step_phase == "waiting" and gs.turn_index == 0 and not gs.auction_active:
                print(f"[MORTGAGE DEBUG] Button clicked! step_phase={gs.step_phase}, turn_index={gs.turn_index}")
                player_props = get_player_properties(gs.turn_index)
                print(f"[MORTGAGE DEBUG] player_props count: {len(player_props)}")
                if player_props:
                    mortgage_options = []
                    for c in player_props:
                        if c.type in ("property", "railroad", "utility") and c.price > 0:
                            if c.mortgaged:
                                unmortgage_price = int(c.price * 0.55)
                                mortgage_options.append(f"{c.name} (Выкуп: {unmortgage_price}₽)")
                            else:
                                mortgage_options.append(f"{c.name} (Залог: {c.price // 2}₽)")
                    print(f"[MORTGAGE DEBUG] mortgage_options: {mortgage_options}")
                    if mortgage_options:
                        gs.build_dialog = DialogWindow(
                            position=(400, 200),
                            manager=manager,
                            title="Залог и выкуп",
                            message="Выберите собственность:",
                            buttons=mortgage_options
                        )
                        gs.step_phase = "mortgage_dialog"
                        print(f"[MORTGAGE DEBUG] Dialog created!")

            if ui_components.SELL_HOUSE_BUTTON_RECT.collidepoint(mouse_pos) and gs.step_phase == "waiting" and gs.turn_index == 0 and not gs.auction_active:
                sellable = get_sellable_properties(gs.turn_index)
                if sellable:
                    sell_options = []
                    for c in sellable:
                        sell_price = c.house_price // 2
                        sell_options.append(f"{c.name} ({c.houses}/5) за {sell_price}₽")
                    if sell_options:
                        gs.build_dialog = DialogWindow(
                            position=(400, 200),
                            manager=manager,
                            title="Продажа домов",
                            message="Выберите дом для продажи:",
                            buttons=sell_options
                        )
                        gs.step_phase = "sell_house_dialog"

            
            if ui_components.TRADE_BUTTON_RECT.collidepoint(mouse_pos) and gs.step_phase == "waiting" and gs.turn_index == 0 and not gs.auction_active:
                other_players = [p for p in players if not p.eliminated and p.index != gs.turn_index]
                if other_players:
                    player_names = [p.name for p in other_players]
                    gs.trade_dialog = DialogWindow(
                        position=(400, 200),
                        manager=manager,
                        title="Выбор партнёра",
                        message="Выберите игрока для торговли:",
                        buttons=player_names[:3]
                    )

        manager.process_events(event)

        if event.type == pgui.UI_BUTTON_PRESSED:
            if gs.buy_dialog and event.ui_element in gs.buy_dialog.buttons.values():
                cell = playground.get_cell(players[gs.turn_index].position)
                if event.ui_element == gs.buy_dialog.buttons.get(f"Купить"):
                    if players[gs.turn_index].money >= cell.price:
                        players[gs.turn_index].money -= cell.price
                        cell.owner = gs.turn_index
                        add_chat_message(f"{players[gs.turn_index].name} купил {cell.name}",
                                         PLAYER_COLORS[gs.turn_index])
                        gs.buy_dialog.kill()
                        gs.buy_dialog = None
                        gs.step_phase = "action_delay"
                        gs.action_end_time = current_time + ACTION_DELAY
                    else:
                        add_chat_message(f"Недостаточно средств для покупки {cell.name}",
                                         PLAYER_COLORS[gs.turn_index])
                elif event.ui_element == gs.buy_dialog.buttons.get("Пропустить"):
                    add_chat_message(f"{players[gs.turn_index].name} пропустил покупку {cell.name}",
                                     PLAYER_COLORS[gs.turn_index])
                    gs.buy_dialog.kill()
                    gs.buy_dialog = None
                    start_auction(cell)
                elif event.ui_element == gs.buy_dialog.buttons.get("Аукцион"):
                    add_chat_message(f"{players[gs.turn_index].name} выбрал аукцион для {cell.name}",
                                     PLAYER_COLORS[gs.turn_index])
                    gs.buy_dialog.kill()
                    gs.buy_dialog = None
                    start_auction(cell)
                elif gs.step_phase == "auction" and gs.buy_dialog:
                    if event.ui_element == gs.buy_dialog.buttons.get("Повысить"):
                        handle_auction_bid("Повысить")
                    elif event.ui_element == gs.buy_dialog.buttons.get("Отказаться"):
                        handle_auction_bid("Отказаться")
                else:
                    gs.buy_dialog.kill()
                    gs.buy_dialog = None
                    gs.step_phase = "action_delay"
                    gs.action_end_time = current_time + ACTION_DELAY

            elif gs.jail_dialog and event.ui_element in gs.jail_dialog.buttons.values():
                player_obj = players[gs.turn_index]
                if event.ui_element == gs.jail_dialog.buttons.get("Заплатить 50₽"):
                    if player_obj.money >= 50:
                        player_obj.money -= 50
                        player_obj.in_jail = False
                        player_obj.jail_turns = 0
                        add_chat_message(f"{player_obj.name} заплатил 50 и вышел из тюрьмы",
                                         PLAYER_COLORS[gs.turn_index])
                        gs.dice1 = random.randint(1, 6)
                        gs.dice2 = random.randint(1, 6)
                        gs.dice_value = gs.dice1 + gs.dice2
                        gs.step_phase = "moving"
                        gs.steps_remaining = gs.dice_value
                        gs.last_step_time = current_time
                    else:
                        add_chat_message(f"{player_obj.name} не хватает денег!",
                                         PLAYER_COLORS[gs.turn_index])
                        gs.jail_dialog.kill()
                        gs.step_phase = 'jail_dialog'
                        gs.jail_dialog = DialogWindow(
                            position=(300, 200),
                            manager=manager,
                            title="Тюрьма",
                            message="Что вы хотите сделать?",
                            buttons=["Бросить кубики", "Заплатить 50₽"]
                        )
                elif event.ui_element == gs.jail_dialog.buttons.get("Бросить кубики"):
                    gs.dice1 = random.randint(1, 6)
                    gs.dice2 = random.randint(1, 6)
                    gs.dice_value = gs.dice1 + gs.dice2
                    add_chat_message(f"{player_obj.name} бросил {gs.dice1}+{gs.dice2}={gs.dice_value} в тюрьме",
                                     PLAYER_COLORS[gs.turn_index])
                    if gs.dice1 == gs.dice2:
                        player_obj.in_jail = False
                        player_obj.jail_turns = 0
                        add_chat_message(f"{player_obj.name} выбросил дубль и вышел из тюрьмы!",
                                         PLAYER_COLORS[gs.turn_index])
                        gs.step_phase = "moving"
                        gs.steps_remaining = gs.dice_value
                    else:
                        player_obj.jail_turns += 1
                        add_chat_message(f"{player_obj.name} провёл ход в тюрьме ({player_obj.jail_turns}/3)",
                                         PLAYER_COLORS[gs.turn_index])
                        if player_obj.jail_turns >= 3:
                            player_obj.money -= 50
                            player_obj.in_jail = False
                            player_obj.jail_turns = 0
                            add_chat_message(f"{player_obj.name} провёл 3 хода в тюрьме и заплатил 50",
                                             PLAYER_COLORS[gs.turn_index])
                            gs.step_phase = "moving"
                            gs.steps_remaining = gs.dice_value
                        else:
                            gs.step_phase = "action_delay"
                            gs.action_end_time = current_time + ACTION_DELAY
                    gs.last_step_time = current_time
                elif "Использовать карту" in event.ui_element.text:
                    if player_obj.jail_free_cards > 0:
                        player_obj.jail_free_cards -= 1
                        player_obj.in_jail = False
                        player_obj.jail_turns = 0
                        add_chat_message(f"{player_obj.name} использовал карту 'Выход из тюрьмы бесплатно' ({player_obj.jail_free_cards} осталось)",
                                         PLAYER_COLORS[gs.turn_index])
                        gs.dice1 = random.randint(1, 6)
                        gs.dice2 = random.randint(1, 6)
                        gs.dice_value = gs.dice1 + gs.dice2
                        gs.step_phase = "moving"
                        gs.steps_remaining = gs.dice_value
                        gs.last_step_time = current_time
                gs.jail_dialog.kill()
                gs.jail_dialog = None

            elif gs.step_phase == "build_dialog" and gs.build_dialog and event.ui_element in gs.build_dialog.buttons.values():
                buildable = get_buildable_properties(gs.turn_index)
                btn_text = event.ui_element.text
                selected_cell = None
                for cell in buildable:
                    if btn_text.startswith(cell.name):
                        selected_cell = cell
                        break
                if selected_cell:
                    if players[gs.turn_index].money >= selected_cell.house_price:
                        players[gs.turn_index].money -= selected_cell.house_price
                        selected_cell.houses += 1
                        add_chat_message(f"{players[gs.turn_index].name} построил дом на {selected_cell.name} ({selected_cell.houses}/5)",
                                         PLAYER_COLORS[gs.turn_index])
                    else:
                        add_chat_message(f"Недостаточно денег для постройки!", PLAYER_COLORS[gs.turn_index])
                gs.build_dialog.kill()
                gs.build_dialog = None
                gs.step_phase = "action_delay"
                gs.action_end_time = current_time + ACTION_DELAY
            
            elif gs.step_phase == "mortgage_dialog" and gs.build_dialog and event.ui_element in gs.build_dialog.buttons.values():
                print(f"[MORTGAGE DEBUG] Dialog button clicked!")
                player_props = get_player_properties(gs.turn_index)
                btn_text = event.ui_element.text
                print(f"[MORTGAGE DEBUG] btn_text: {btn_text}")
                selected_cell = None
                for cell in player_props:
                    if btn_text.startswith(cell.name):
                        selected_cell = cell
                        break
                print(f"[MORTGAGE DEBUG] selected_cell: {selected_cell}")
                if selected_cell:
                    if selected_cell.mortgaged:
                        unmortgage_price = int(selected_cell.price * 0.55)
                        if players[gs.turn_index].money >= unmortgage_price:
                            players[gs.turn_index].money -= unmortgage_price
                            selected_cell.mortgaged = False
                            add_chat_message(f"{players[gs.turn_index].name} выкупил {selected_cell.name} за {unmortgage_price}₽",
                                             PLAYER_COLORS[gs.turn_index])
                        else:
                            add_chat_message(f"Недостаточно денег для выкупа {selected_cell.name}!",
                                             PLAYER_COLORS[gs.turn_index])
                    else:
                        mortgage_value = selected_cell.price // 2
                        if selected_cell.houses > 0:
                            add_chat_message(f"Сначала продайте дома с {selected_cell.name}!",
                                             PLAYER_COLORS[gs.turn_index])
                        else:
                            selected_cell.mortgaged = True
                            players[gs.turn_index].money += mortgage_value
                            add_chat_message(f"{players[gs.turn_index].name} заложил {selected_cell.name} и получил {mortgage_value}₽",
                                             PLAYER_COLORS[gs.turn_index])
                gs.build_dialog.kill()
                gs.build_dialog = None
                gs.step_phase = "action_delay"
                gs.action_end_time = current_time + ACTION_DELAY
            
            elif gs.step_phase == "sell_house_dialog" and gs.build_dialog and event.ui_element in gs.build_dialog.buttons.values():
                sellable = get_sellable_properties(gs.turn_index)
                btn_text = event.ui_element.text
                selected_cell = None
                for cell in sellable:
                    if btn_text.startswith(cell.name):
                        selected_cell = cell
                        break
                if selected_cell:
                    sell_price = selected_cell.house_price // 2
                    players[gs.turn_index].money += sell_price
                    selected_cell.houses -= 1
                    add_chat_message(f"{players[gs.turn_index].name} продал дом на {selected_cell.name} за {sell_price}₽ ({selected_cell.houses}/5)",
                                     PLAYER_COLORS[gs.turn_index])
                gs.build_dialog.kill()
                gs.build_dialog = None
                gs.step_phase = "action_delay"
                gs.action_end_time = current_time + ACTION_DELAY
            elif gs.trade_dialog and not gs.trade_active and hasattr(gs.trade_dialog, 'buttons'):
                clicked_text = event.ui_element.text
                for btn_text, btn_obj in gs.trade_dialog.buttons.items():
                    if btn_obj == event.ui_element:
                        partner_idx = None
                        for p in players:
                            if p.name == clicked_text:
                                partner_idx = p.index
                                break
                        if partner_idx is not None:
                            gs.trade_dialog.kill()
                            gs.trade_dialog = None
                            start_trade_with_partner(partner_idx)
                        break

            elif gs.trade_active and isinstance(gs.trade_dialog, TradeDialog):
                btn_text = event.ui_element.text
                
                if btn_text == "Отправить":
                    selected_player, selected_partner = gs.trade_dialog.get_selected()
                    
                    player_props = [c for c in get_player_properties(gs.turn_index) if can_trade_property(c, gs.turn_index)]
                    partner_props = [c for c in get_player_properties(gs.trade_partner_index) if can_trade_property(c, gs.trade_partner_index)]
                    
                    gs.trade_offer_properties = [c for c in player_props if c.name in selected_player]
                    gs.trade_request_properties = [c for c in partner_props if c.name in selected_partner]
                    
                    give_money, get_money = gs.trade_dialog.get_money_values()
                    player = players[gs.turn_index]
                    partner = players[gs.trade_partner_index]
                    
                    if give_money > player.money:
                        add_chat_message("Недостаточно денег для отдачи!", PLAYER_COLORS[gs.turn_index])
                    elif get_money > partner.money:
                        add_chat_message(f"У {partner.name} недостаточно денег!", PLAYER_COLORS[gs.turn_index])
                    elif not gs.trade_offer_properties and not gs.trade_request_properties and give_money == 0 and get_money == 0:
                        add_chat_message("Выберите что-нибудь для обмена!", PLAYER_COLORS[gs.turn_index])
                    else:
                        gs.trade_offer_money = give_money
                        gs.trade_request_money = get_money
                        execute_trade()
                elif btn_text == "Отмена":
                    gs.trade_active = False
                    gs.trade_partner_index = None
                    gs.trade_offer_properties = []
                    gs.trade_request_properties = []
                    gs.trade_dialog.kill()
                    gs.trade_dialog = None
                    add_chat_message(f"{players[gs.turn_index].name} отменил торговлю", BLACK)
                elif btn_text.startswith("✓-") or btn_text.startswith("-"):
                    prop_name = btn_text[2:] if btn_text.startswith("✓-") else btn_text[1:]
                    gs.trade_dialog.toggle_property(prop_name, True)
                elif btn_text.startswith("✓+") or btn_text.startswith("+"):
                    prop_name = btn_text[2:] if btn_text.startswith("✓") else btn_text[1:]
                    gs.trade_dialog.toggle_property(prop_name, False)

            elif gs.step_phase == "trade_offer" and gs.pending_trade_offer is not None:
                btn_text = event.ui_element.text
                if btn_text in ["Принять", "Отклонить"]:
                    if btn_text == "Принять":
                        give = gs.pending_trade_offer['give']
                        get = gs.pending_trade_offer['get']
                        from_bot = gs.pending_trade_offer['from_bot']
                        
                        give.owner = 0
                        get.owner = from_bot
                        
                        bot_name = players[from_bot].name
                        add_chat_message(f"ТРЕЙД: {bot_name} отдал {give.name} и получил {get.name}",
                                         PLAYER_COLORS[from_bot])
                    elif btn_text == "Отклонить":
                        bot_name = players[gs.pending_trade_offer['from_bot']].name
                        add_chat_message(f"{bot_name}: обмен отклонён", BLACK)
                    
                    if gs.trade_dialog is not None:
                        gs.trade_dialog.kill()
                        gs.trade_dialog = None
                    gs.pending_trade_offer = None
                    gs.step_phase = "waiting"
                    if gs.turn_index != 0:
                        gs.last_move_time = current_time

    if gs.turn_index != 0 and gs.step_phase == "waiting":
        if current_time - gs.last_move_time > BOT_THINK_DELAY:
            bot = players[gs.turn_index]
            
            if bot.in_jail:
                if bot.money >= 50:
                    bot.money -= 50
                    bot.in_jail = False
                    bot.jail_turns = 0
                    add_chat_message(f"{bot.name} заплатил 50 и вышел из тюрьмы",
                                     PLAYER_COLORS[gs.turn_index])
                    gs.dice1 = random.randint(1, 6)
                    gs.dice2 = random.randint(1, 6)
                    gs.dice_value = gs.dice1 + gs.dice2
                    add_chat_message(f"{bot.name} бросил {gs.dice1}+{gs.dice2}={gs.dice_value}",
                                     PLAYER_COLORS[gs.turn_index])
                    gs.step_phase = "moving"
                    gs.steps_remaining = gs.dice_value
                else:
                    gs.dice1 = random.randint(1, 6)
                    gs.dice2 = random.randint(1, 6)
                    gs.dice_value = gs.dice1 + gs.dice2
                    add_chat_message(f"{bot.name} бросил {gs.dice1}+{gs.dice2}={gs.dice_value} в тюрьме",
                                     PLAYER_COLORS[gs.turn_index])
                    if gs.dice1 == gs.dice2:
                        bot.in_jail = False
                        bot.jail_turns = 0
                        add_chat_message(f"{bot.name} выбросил дубль и вышел из тюрьмы!",
                                         PLAYER_COLORS[gs.turn_index])
                        gs.step_phase = "moving"
                        gs.steps_remaining = gs.dice_value
                    else:
                        bot.jail_turns += 1
                        add_chat_message(f"{bot.name} провёл ход в тюрьме ({bot.jail_turns}/3)",
                                         PLAYER_COLORS[gs.turn_index])
                        if bot.jail_turns >= 3:
                            bot.money -= 50
                            bot.in_jail = False
                            bot.jail_turns = 0
                            add_chat_message(f"{bot.name} провёл 3 хода в тюрьме и заплатил 50",
                                             PLAYER_COLORS[gs.turn_index])
                            gs.step_phase = "moving"
                            gs.steps_remaining = gs.dice_value
                        else:
                            gs.step_phase = "action_delay"
                            gs.action_end_time = current_time + ACTION_DELAY
                gs.last_step_time = current_time
                gs.last_move_time = current_time
            
            elif gs.step_phase == "waiting" and gs.turn_index != 0:
                if current_time - gs.last_move_time > BOT_THINK_DELAY:
                    bot = players[gs.turn_index]
                    
                    if bot.in_jail:
                        if bot.money >= 50:
                            bot.money -= 50
                            bot.in_jail = False
                            bot.jail_turns = 0
                            add_chat_message(f"{bot.name} заплатил 50 и вышел из тюрьмы",
                                             PLAYER_COLORS[gs.turn_index])
                            gs.dice1 = random.randint(1, 6)
                            gs.dice2 = random.randint(1, 6)
                            gs.dice_value = gs.dice1 + gs.dice2
                            add_chat_message(f"{bot.name} бросил {gs.dice1}+{gs.dice2}={gs.dice_value}",
                                             PLAYER_COLORS[gs.turn_index])
                            gs.step_phase = "moving"
                            gs.steps_remaining = gs.dice_value
                        else:
                            gs.dice1 = random.randint(1, 6)
                            gs.dice2 = random.randint(1, 6)
                            gs.dice_value = gs.dice1 + gs.dice2
                            add_chat_message(f"{bot.name} бросил {gs.dice1}+{gs.dice2}={gs.dice_value} в тюрьме",
                                             PLAYER_COLORS[gs.turn_index])
                            if gs.dice1 == gs.dice2:
                                bot.in_jail = False
                                bot.jail_turns = 0
                                add_chat_message(f"{bot.name} выбросил дубль и вышел из тюрьмы!",
                                                 PLAYER_COLORS[gs.turn_index])
                                gs.step_phase = "moving"
                                gs.steps_remaining = gs.dice_value
                            else:
                                bot.jail_turns += 1
                                add_chat_message(f"{bot.name} провёл ход в тюрьме ({bot.jail_turns}/3)",
                                                 PLAYER_COLORS[gs.turn_index])
                                if bot.jail_turns >= 3:
                                    bot.money -= 50
                                    bot.in_jail = False
                                    bot.jail_turns = 0
                                    add_chat_message(f"{bot.name} провёл 3 хода в тюрьме и заплатил 50",
                                                     PLAYER_COLORS[gs.turn_index])
                                    gs.step_phase = "moving"
                                    gs.steps_remaining = gs.dice_value
                                else:
                                    gs.step_phase = "action_delay"
                                    gs.action_end_time = current_time + ACTION_DELAY
                        gs.last_step_time = current_time
                        gs.last_move_time = current_time
                    else:
                        gs.dice1 = random.randint(1, 6)
                        gs.dice2 = random.randint(1, 6)
                        gs.dice_value = gs.dice1 + gs.dice2
                        add_chat_message(f"{players[gs.turn_index].name} бросил {gs.dice1}+{gs.dice2}={gs.dice_value}",
                                         PLAYER_COLORS[gs.turn_index])
                        gs.step_phase = "moving"
                        gs.steps_remaining = gs.dice_value
                        gs.last_step_time = current_time
                        gs.last_move_time = current_time
                    
                    if random.random() < 0.15:
                        bot_props = [c for c in cells if c.owner == gs.turn_index]
                        other_players = [p for p in players if not p.eliminated and p.index != gs.turn_index]
                        other_props = []
                        for other in other_players:
                            other_props.extend([c for c in cells if c.owner == other.index])
                        
                        if bot_props and other_props:
                            trade_partner = random.choice(other_players)
                            
                            give = random.sample(bot_props, 1)[0]
                            get = random.sample(other_props, 1)[0]
                            
                            if trade_partner.index == 0 or get.owner == 0:
                                pass
                            else:
                                give.owner = trade_partner.index
                                get.owner = gs.turn_index
                                add_chat_message(f"ТРЕЙД: {bot.name} отдал {give.name} и получил {get.name}",
                                                 PLAYER_COLORS[gs.turn_index])

    if gs.step_phase == "moving":
        if current_time - gs.last_step_time >= STEP_DELAY:
            old_pos = players[gs.turn_index].position
            new_pos = (old_pos + 1) % 40
            players[gs.turn_index].position = new_pos

            if new_pos == 0:
                players[gs.turn_index].money += 200
                add_chat_message(f"{players[gs.turn_index].name} прошёл Старт и получил 200",
                                 PLAYER_COLORS[gs.turn_index])

            gs.steps_remaining -= 1
            gs.last_step_time = current_time

            if gs.steps_remaining == 0:
                gs.step_phase = "processing"

    if gs.step_phase == "processing":
        cell = playground.get_cell(players[gs.turn_index].position)
        if cell.type in ("property", "railroad", "utility"):
            if cell.owner is None:
                if gs.turn_index == 0:
                    if players[gs.turn_index].money >= cell.price:
                        gs.buy_dialog = DialogWindow(
                            position=(300, 200),
                            manager=manager,
                            title="Покупка",
                            message=f"Купить {cell.name} за {cell.price}?",
                            buttons=["Купить", "Пропустить", "Аукцион"]
                        )
                        gs.step_phase = "dialog"
                    else:
                        add_chat_message(f"У вас недостаточно денег для покупки {cell.name}",
                                         PLAYER_COLORS[gs.turn_index])
                        start_auction(cell)
                else:
                    if players[gs.turn_index].money >= cell.price:
                        if random.random() > 0.3:
                            players[gs.turn_index].money -= cell.price
                            cell.owner = gs.turn_index
                            add_chat_message(f"{players[gs.turn_index].name} купил {cell.name}",
                                             PLAYER_COLORS[gs.turn_index])
                            gs.step_phase = "action_delay"
                            gs.action_end_time = current_time + ACTION_DELAY
                        else:
                            add_chat_message(f"{players[gs.turn_index].name} отказался от покупки {cell.name}",
                                             PLAYER_COLORS[gs.turn_index])
                            start_auction(cell)
                            gs.step_phase = "action_delay"
                            gs.action_end_time = current_time + ACTION_DELAY
                    else:
                        add_chat_message(f"{players[gs.turn_index].name} не смог купить {cell.name}",
                                         PLAYER_COLORS[gs.turn_index])
                        gs.step_phase = "action_delay"
                        gs.action_end_time = current_time + ACTION_DELAY
            elif cell.owner != gs.turn_index:
                owner = players[cell.owner]
                if cell.mortgaged:
                    add_chat_message(f"{players[gs.turn_index].name} не платил аренду (заложено)",
                                     PLAYER_COLORS[gs.turn_index])
                else:
                    rent = calculate_rent(cell, gs.dice_value)
                    gs.creditor_index = owner.index
                    if cell.houses > 0:
                        house_info = f" ({cell.houses} дом(а/ов))"
                    else:
                        house_info = ""
                    players[gs.turn_index].money -= rent
                    owner.money += rent
                    add_chat_message(f"{players[gs.turn_index].name} заплатил аренду {rent}{house_info} игроку {owner.name}",
                                     PLAYER_COLORS[gs.turn_index])
                gs.step_phase = "action_delay"
                gs.action_end_time = current_time + ACTION_DELAY
            else:
                gs.step_phase = "action_delay"
                gs.action_end_time = current_time + ACTION_DELAY
        elif cell.type == "tax":
            tax = cell.price
            players[gs.turn_index].money -= tax
            gs.free_parking_jackpot += tax
            add_chat_message(f"{players[gs.turn_index].name} заплатил налог {tax}. Джекпот: {gs.free_parking_jackpot}",
                             PLAYER_COLORS[gs.turn_index])
            gs.step_phase = "action_delay"
            gs.action_end_time = current_time + ACTION_DELAY
        elif cell.type in ("chance"):
            chance_action = chance_cards_action[0]
            chance_cards_action.pop(0)
            chance_cards_action.append(chance_action)
            match  chance_action:
                case 'Перейдите на поле "GO"':
                    players[gs.turn_index].money += 200
                    players[gs.turn_index].position = 0
                    add_chat_message(f"{players[gs.turn_index].name} Получил из шанс - 'Перейдите на поле GO' ",
                                    PLAYER_COLORS[gs.turn_index])
                    gs.step_phase = 'action_delay'
                    gs.action_end_time = current_time + ACTION_DELAY
                case 'Вернитесь на три поля назад' :
                    if players[gs.turn_index].position == 0:
                        players[gs.turn_index].position = 37
                    elif players[gs.turn_index].position == 1:
                        players[gs.turn_index].position = 38
                    elif players[gs.turn_index].position == 2:
                        players[gs.turn_index].position = 39
                    else:
                        players[gs.turn_index].position -= 3
                    add_chat_message(f"{players[gs.turn_index].name} Получил из шанс - 'Вернитесь на три поля назад' ",
                                    PLAYER_COLORS[gs.turn_index])
                    gs.step_phase = 'processing'
                case 'Отправляйтесь в Тюрьму':
                    players[gs.turn_index].position = 10
                    players[gs.turn_index].in_jail = True
                    add_chat_message(f"{players[gs.turn_index].name} Получил из шанс - 'Отправляйтесь в Тюрьму'",
                                    PLAYER_COLORS[gs.turn_index])
                    gs.step_phase = "action_delay"
                    gs.action_end_time = current_time + ACTION_DELAY
                case 'Перейдите на Междуреченск':
                    players[gs.turn_index].position = 39
                    add_chat_message(f"{players[gs.turn_index].name} Получил из шанс - 'Перейдите на Междуреченск' ",
                                    PLAYER_COLORS[gs.turn_index])
                    gs.step_phase = 'processing'
                case 'Перейдите на ближайшую железную дорогу':
                    current_pos = players[gs.turn_index].position
                    if current_pos == 7:
                        players[gs.turn_index].position  = 15
                    elif current_pos == 22:
                        players[gs.turn_index].position = 25
                    elif current_pos == 36:
                          players[gs.turn_index].position = 5 
                          players[gs.turn_index].money += 200
                    add_chat_message(f"{players[gs.turn_index].name} Получил из шанс - 'Перейдите на ближайшую железную дорогу' ",
                                    PLAYER_COLORS[gs.turn_index])
                    gs.step_phase = 'processing'
                case 'Перейдите на ближайшее Предприятие(если занято - бросьте кубики и заплатите в 10 раз больше выпавшего числа)':
                    current_pos = players[gs.turn_index].position
                    if current_pos == 7:
                        players[gs.turn_index].position  = 12 
                    elif current_pos == 22:
                        players[gs.turn_index].position = 28
                    elif current_pos == 36:
                         players[gs.turn_index].position = 12
                         players[gs.turn_index].money += 200
                    cell = playground.get_cell(players[gs.turn_index].position)
                    if cell.owner is None:
                        if players[gs.turn_index].money >= cell.price:
                            gs.buy_dialog = DialogWindow(
                                position=(300, 200),
                                manager=manager,
                                title="Покупка",
                                message=f"Купить {cell.name} за {cell.price}?",
                                buttons=["Купить", "Пропустить", "Аукцион"]
                            )
                            gs.step_phase = "dialog"
                        else:
                            add_chat_message(f"У вас недостаточно денег для покупки {cell.name}",
                                            PLAYER_COLORS[gs.turn_index])
                            start_auction(cell)
                    elif cell.owner != gs.turn_index:
                        if cell.mortgaged:
                            add_chat_message(f"{players[gs.turn_index].name} не платил аренду (заложено)",
                                             PLAYER_COLORS[gs.turn_index])
                        else:
                            gs.dice1 = random.randint(1, 6)
                            gs.dice2 = random.randint(1, 6)
                            gs.dice_value = gs.dice1 + gs.dice2
                            add_chat_message(f"{bot.name} бросил {gs.dice1}+{gs.dice2}={gs.dice_value}",
                                                PLAYER_COLORS[gs.turn_index])
                            if players[gs.turn_index].money >= gs.dice_value * 10:
                                owner = players[cell.owner]
                                gs.creditor_index = owner.index
                                players[gs.turn_index].money -= gs.dice_value * 10
                                owner.money += gs.dice_value * 10
                                add_chat_message(f"{players[gs.turn_index].name} заплатил {gs.dice_value * 10} игроку {owner.name}",
                                                PLAYER_COLORS[gs.turn_index])
                            else:
                                gs.creditor_index = cell.owner
                                current_player = players[gs.turn_index]
                                current_player.eliminated = True
                                add_chat_message(f"{current_player.name} обанкротился и выбыл из игры!",
                                                PLAYER_COLORS[gs.turn_index])
                    gs.step_phase = 'action_delay'
                    gs.action_end_time = current_time + ACTION_DELAY
                case 'Перейдите на Таштагол':
                    if players[gs.turn_index].position == 22 or players[gs.turn_index].position == 36:
                        players[gs.turn_index].money += 200
                    players[gs.turn_index].position = 16
                    add_chat_message(f"{players[gs.turn_index].name} Получил из шанс - 'Перейдите на Таштагол' ",
                                    PLAYER_COLORS[gs.turn_index])
                    gs.step_phase = 'processing'
                case 'Перейдите на Мариинск':
                    if players[gs.turn_index].position == 36:
                        players[gs.turn_index].money += 200
                    players[gs.turn_index].position = 24
                    add_chat_message(f"{players[gs.turn_index].name} Получил из шанс - 'Перейдите на Мариинск' ",
                                    PLAYER_COLORS[gs.turn_index])
                    gs.step_phase = 'processing'
                case 'Перейдите на РЖД_1':
                    players[gs.turn_index].money += 200
                    players[gs.turn_index].position = 5
                    add_chat_message(f"{players[gs.turn_index].name} Получил из шанс - 'Перейдите на РЖД_1' ",
                                    PLAYER_COLORS[gs.turn_index])
                    gs.step_phase = 'processing'
                case 'Выход из тюрьмы бесплатно(можете использовать позже)':
                    players[gs.turn_index].jail_free_cards += 1
                    add_chat_message(f"{players[gs.turn_index].name} Получил карту 'Выход из тюрьмы бесплатно' (всего: {players[gs.turn_index].jail_free_cards})",
                                    PLAYER_COLORS[gs.turn_index])
                    gs.step_phase = 'action_delay'
                    gs.action_end_time = current_time + ACTION_DELAY
                case 'Штраф за превышение скорости(заплатите 15)':
                    players[gs.turn_index].money -= 15
                    add_chat_message(f"{players[gs.turn_index].name} Получил из шанс - 'Штраф за превышение скорости(заплатите 15)' ",
                                    PLAYER_COLORS[gs.turn_index])
                    gs.step_phase = 'action_delay'
                    gs.action_end_time = current_time + ACTION_DELAY
                case 'Налог на капитальный ремонт (платите 25 за каждый дом и 100 за каждый отель)':
                    add_chat_message(f"{players[gs.turn_index].name} Получил из шанс - 'Налог на капитальный ремонт(платите 25 за каждый дом и 100 за каждый отель)' ",
                                    PLAYER_COLORS[gs.turn_index])
                    player_props = get_player_properties(gs.turn_index)
                    house_count = sum(c.houses for c in player_props)
                    hotel_count = sum(1 for c in player_props if c.houses == 5)
                    tax = house_count * 25 + hotel_count * 100
                    players[gs.turn_index].money -= tax
                    add_chat_message(f"{players[gs.turn_index].name} заплатил {tax}",
                                    PLAYER_COLORS[gs.turn_index])
                case 'Банк выплачивает вам дивиденды (получите 50)':
                    players[gs.turn_index].money += 50
                    add_chat_message(f"{players[gs.turn_index].name} Получил из шанс - 'Банк выплачивает вам дивиденды (получите 50)' ",
                                    PLAYER_COLORS[gs.turn_index])
                    gs.step_phase = 'action_delay'
                    gs.action_end_time = current_time + ACTION_DELAY
                case 'Ваша страховка по строительству закончена (получите 100)':
                    players[gs.turn_index].money += 100
                    add_chat_message(f"{players[gs.turn_index].name} Получил из шанс - 'Ваша страховка по строительству закончена (получите 100)' ",
                                    PLAYER_COLORS[gs.turn_index])
                    gs.step_phase = 'action_delay'
                    gs.action_end_time = current_time + ACTION_DELAY
                case 'Штраф за вождение в нетрезвом виде (заплатите 20)':
                    players[gs.turn_index].money -= 20
                    add_chat_message(f"{players[gs.turn_index].name} Получил из шанс - 'Штраф за вождение в нетрезвом виде (заплатите 20)' ",
                                    PLAYER_COLORS[gs.turn_index])
                    gs.step_phase = 'action_delay'
                    gs.action_end_time = current_time + ACTION_DELAY
                case 'Председатель правления выплачивает вам (заплатите по 50 каждому игроку)':
                    current_player = players[gs.turn_index]
                    other_players = [p for p in players if p.index != gs.turn_index and not p.eliminated]
                    payment = 50 * len(other_players)
                    if current_player.money >= payment:
                        current_player.money -= payment
                        for p in other_players:
                            p.money += 50
                        add_chat_message(f"{current_player.name} заплатил по 50 каждому игроку ({payment} всего)",
                                        PLAYER_COLORS[gs.turn_index])
                    else:
                        current_player.eliminated = True
                        add_chat_message(f"{current_player.name} обанкротился (не хватило денег для оплаты)!",
                                        PLAYER_COLORS[gs.turn_index])
                    gs.step_phase = 'action_delay'
                    gs.action_end_time = current_time + ACTION_DELAY

        elif cell.type == "community":
            community_action = community_card_action[0]
            community_card_action.pop(0)
            community_card_action.append(community_action)
            match community_action:
                case 'Банковская ошибка в вашу пользу(Получите 200)':
                    players[gs.turn_index].money += 200
                    add_chat_message(f"{players[gs.turn_index].name} Получил - 'Банковская ошибка в вашу пользу(Получите 200)' ",
                                    PLAYER_COLORS[gs.turn_index])
                    gs.step_phase = 'action_delay'
                    gs.action_end_time = current_time + ACTION_DELAY
                case 'Продажа акций (Получите 50)':
                    players[gs.turn_index].money += 50
                    add_chat_message(f"{players[gs.turn_index].name} Получил - 'Продажа акций (Получите 50)' ",
                                    PLAYER_COLORS[gs.turn_index])
                    gs.step_phase = 'action_delay'
                    gs.action_end_time = current_time + ACTION_DELAY
                case 'Наследство(Получите 100)':
                    players[gs.turn_index].money += 100
                    add_chat_message(f"{players[gs.turn_index].name} Получил - 'Наследство(Получите 100)' ",
                                    PLAYER_COLORS[gs.turn_index])
                    gs.step_phase = 'action_delay'
                    gs.action_end_time = current_time + ACTION_DELAY
                case 'Возврат подоходного налога(Получите 20)':
                    players[gs.turn_index].money += 20
                    add_chat_message(f"{players[gs.turn_index].name} Получил - 'Возврат подоходного налога(Получите 20)' ",
                                    PLAYER_COLORS[gs.turn_index])
                    gs.step_phase = 'action_delay'
                    gs.action_end_time = current_time + ACTION_DELAY
                case 'Срок вклада в банке истек(Получите 100)':
                    players[gs.turn_index].money += 100
                    add_chat_message(f"{players[gs.turn_index].name} Получил - 'Срок вклада в банке истек(Получите 100)' ",
                                    PLAYER_COLORS[gs.turn_index])
                    gs.step_phase = 'action_delay'
                    gs.action_end_time = current_time + ACTION_DELAY
                case 'Выиграли в конкурсе красоты(Получите 10)':
                    players[gs.turn_index].money += 10
                    add_chat_message(f"{players[gs.turn_index].name} Получил - 'Выиграли в конкурсе красоты(Получите 10)' ",
                                    PLAYER_COLORS[gs.turn_index])
                    gs.step_phase = 'action_delay'
                    gs.action_end_time = current_time + ACTION_DELAY
                case 'Страховой взнос возвращается(Получите 100)':
                    players[gs.turn_index].money += 100
                    add_chat_message(f"{players[gs.turn_index].name} Получил - 'Страховой взнос возвращается(Получите 100)' ",
                                    PLAYER_COLORS[gs.turn_index])
                    gs.step_phase = 'action_delay'
                    gs.action_end_time = current_time + ACTION_DELAY
                case 'Ежегодный взнос в фонд помощи(Получите по 10 с каждого игрока)':
                    current_player = players[gs.turn_index]
                    other_players = [p for p in players if p.index != gs.turn_index and not p.eliminated]
                    for p in other_players:
                        if p.money >= 10:
                            p.money -= 10
                            current_player.money += 10
                    add_chat_message(f"{current_player.name} получил по 10 от каждого игрока",
                                    PLAYER_COLORS[gs.turn_index])
                    gs.step_phase = 'action_delay'
                    gs.action_end_time = current_time + ACTION_DELAY
                case 'Оплата услуг и доктора(Заплатите 50)':
                    players[gs.turn_index].money -= 50
                    add_chat_message(f"{players[gs.turn_index].name} Получил - 'Оплата услуг и доктора(Заплатите 50)' ",
                                    PLAYER_COLORS[gs.turn_index])
                    gs.step_phase = 'action_delay'
                    gs.action_end_time = current_time + ACTION_DELAY
                case 'Оплата обучения(Заплатите 50)':
                    players[gs.turn_index].money -= 50
                    add_chat_message(f"{players[gs.turn_index].name} Получил - 'Оплата обучения(Заплатите 50)' ",
                                    PLAYER_COLORS[gs.turn_index])
                    gs.step_phase = 'action_delay'
                    gs.action_end_time = current_time + ACTION_DELAY
                case 'Больничный сбор(заплатите 100)':
                    players[gs.turn_index].money -= 100
                    add_chat_message(f"{players[gs.turn_index].name} Получил - 'Больничный сбор(заплатите 100)' ",
                                    PLAYER_COLORS[gs.turn_index])
                    gs.step_phase = 'action_delay'
                    gs.action_end_time = current_time + ACTION_DELAY
                case 'Уплата налогов(заплатите 25)':
                    players[gs.turn_index].money -= 25
                    add_chat_message(f"{players[gs.turn_index].name} Получил - 'Уплата налогов(заплатите 25)' ",
                                    PLAYER_COLORS[gs.turn_index])
                    gs.step_phase = 'action_delay'
                    gs.action_end_time = current_time + ACTION_DELAY
                case 'Перейдите на поле "GO"':
                    players[gs.turn_index].money += 200
                    players[gs.turn_index].position = 0
                    add_chat_message(f"{players[gs.turn_index].name} Получил - 'Перейдите на поле GO' ",
                                    PLAYER_COLORS[gs.turn_index])
                    gs.step_phase = 'action_delay'
                    gs.action_end_time = current_time + ACTION_DELAY
                case 'Отправляйтесь в Тюрьму':
                    players[gs.turn_index].position = 10
                    players[gs.turn_index].in_jail = True
                    add_chat_message(f"{players[gs.turn_index].name} Получил - 'Отправляйтесь в Тюрьму' ",
                                    PLAYER_COLORS[gs.turn_index])
                    gs.step_phase = 'action_delay'
                    gs.action_end_time = current_time + ACTION_DELAY
                case 'Выход из тюрьмы бесплатно(можете использовать позже)':
                    players[gs.turn_index].jail_free_cards += 1
                    add_chat_message(f"{players[gs.turn_index].name} Получил карту 'Выход из тюрьмы бесплатно' (всего: {players[gs.turn_index].jail_free_cards})",
                                    PLAYER_COLORS[gs.turn_index])
                    gs.step_phase = 'action_delay'
                    gs.action_end_time = current_time + ACTION_DELAY
                case 'Областной ремонт(Платите 40 за каждый дом и 115 за каждый отель)':
                    player_props = get_player_properties(gs.turn_index)
                    house_count = sum(c.houses for c in player_props)
                    hotel_count = sum(1 for c in player_props if c.houses == 5)
                    tax = house_count * 40 + hotel_count * 115
                    players[gs.turn_index].money -= tax
                    add_chat_message(f"{players[gs.turn_index].name} Получил - 'Областной ремонт(Платите 40 за каждый дом и 115 за каждый отель)' ",
                                    PLAYER_COLORS[gs.turn_index])
                    gs.step_phase = 'action_delay'
                    gs.action_end_time = current_time + ACTION_DELAY

        elif cell.type == "go_to_jail":
            players[gs.turn_index].position = 10
            players[gs.turn_index].in_jail = True
            add_chat_message(f"{players[gs.turn_index].name} отправлен в тюрьму",
                             PLAYER_COLORS[gs.turn_index])
            gs.step_phase = "action_delay"
            gs.action_end_time = current_time + ACTION_DELAY
        elif cell.type == "parking":
            if gs.free_parking_jackpot > 0:
                players[gs.turn_index].money += gs.free_parking_jackpot
                add_chat_message(f"{players[gs.turn_index].name} выиграл джекпот {gs.free_parking_jackpot}!",
                                 PLAYER_COLORS[gs.turn_index])
                gs.free_parking_jackpot = 0
            else:
                add_chat_message(f"{players[gs.turn_index].name} на бесплатной парковке",
                                 PLAYER_COLORS[gs.turn_index])
            gs.step_phase = "action_delay"
            gs.action_end_time = current_time + ACTION_DELAY
        elif cell.type in ("jail", "start"):
            gs.step_phase = "action_delay"
            gs.action_end_time = current_time + ACTION_DELAY
        else:
            gs.step_phase = "action_delay"
            gs.action_end_time = current_time + ACTION_DELAY

    if gs.step_phase == "action_delay" and current_time >= gs.action_end_time:
        current_player = players[gs.turn_index]
        
        if current_player.money < 0:
            bankrupt_props = get_player_properties(gs.turn_index)
            if gs.creditor_index is not None:
                creditor = players[gs.creditor_index]
                mortgage_debt = 0
                for prop in bankrupt_props:
                    prop.owner = gs.creditor_index
                    if prop.mortgaged:
                        mortgage_debt += prop.price // 20
                if mortgage_debt > 0:
                    if creditor.money >= mortgage_debt:
                        creditor.money -= mortgage_debt
                        add_chat_message(f"{creditor.name} заплатил банку {mortgage_debt}₽ за заложенные поля!",
                                         PLAYER_COLORS[gs.creditor_index])
                    else:
                        add_chat_message(f"У {creditor.name} недостаточно денег для оплаты залогов ({mortgage_debt}₽)!",
                                         PLAYER_COLORS[gs.creditor_index])
                creditor.money += current_player.money
                prop_count = len(bankrupt_props)
                mortgaged_count = sum(1 for p in bankrupt_props if p.mortgaged)
                add_chat_message(f"{current_player.name} обанкротился. Все {prop_count} полей (из них {mortgaged_count} заложено) перешли к {creditor.name}!",
                                 PLAYER_COLORS[gs.turn_index])
            else:
                for prop in bankrupt_props:
                    prop.owner = None
                    prop.houses = 0
                add_chat_message(f"{current_player.name} обанкротился. Его property стали ничьими!",
                                 PLAYER_COLORS[gs.turn_index])
            current_player.eliminated = True
            gs.creditor_index = None
        
        if gs.turn_index != 0:
            bot = players[gs.turn_index]
            buildable = get_buildable_properties(gs.turn_index)
            if buildable:
                cell_to_build = random.choice(buildable)
                if bot.money >= cell_to_build.house_price:
                    bot.money -= cell_to_build.house_price
                    cell_to_build.houses += 1
                    add_chat_message(f"{bot.name} построил дом на {cell_to_build.name} ({cell_to_build.houses}/5)",
                                     PLAYER_COLORS[gs.turn_index])
        
        gs.doubles_count = 0
        
        active_players = [p for p in players if not p.eliminated]
        if len(active_players) == 1:
            gs.game_over = True
            gs.winner_index = active_players[0].index
            add_chat_message(f"ПОБЕДИТЕЛЬ: {active_players[0].name}! Поздравляем!",
                             PLAYER_COLORS[active_players[0].index])
            gs.step_phase = "game_over"
        elif gs.dice_value > 0 and gs.dice1 == gs.dice2 and not current_player.in_jail:
            if gs.doubles_count >= 3:
                current_player.position = 10
                current_player.in_jail = True
                current_player.jail_turns = 0
                gs.doubles_count = 0
                add_chat_message(f"{current_player.name} выбросил три дубля подряд и отправлен в тюрьму!",
                                 PLAYER_COLORS[gs.turn_index])
                while True:
                    gs.turn_index = (gs.turn_index + 1) % 4
                    if not players[gs.turn_index].eliminated:
                        break
                gs.step_phase = "waiting"
                if gs.turn_index != 0:
                    gs.last_move_time = current_time
            else:
                add_chat_message(f"{current_player.name} выбросил дубль! Ещё один ход!",
                                 PLAYER_COLORS[gs.turn_index])
                gs.step_phase = "waiting"
                if gs.turn_index != 0:
                    gs.last_move_time = current_time
        else:
            gs.doubles_count = 0
            while True:
                gs.turn_index = (gs.turn_index + 1) % 4
                if not players[gs.turn_index].eliminated:
                    break
            gs.step_phase = "waiting"
            if gs.turn_index != 0:
                gs.last_move_time = current_time

    screen.fill(BACKGROUND_COLOR)
    screen.blit(monopoly_pole, monopoly_pole_rect)

    player_cards = f" 🃏{player.jail_free_cards}" if player.jail_free_cards > 0 else ""
    bot1_cards = f" 🃏{bot1.jail_free_cards}" if bot1.jail_free_cards > 0 else ""
    bot2_cards = f" 🃏{bot2.jail_free_cards}" if bot2.jail_free_cards > 0 else ""
    bot3_cards = f" 🃏{bot3.jail_free_cards}" if bot3.jail_free_cards > 0 else ""
    
    player_text = f"{'▶ ' if gs.turn_index == 0 else '  '}{player.name}: {player.money}{player_cards}{' [В ТЮРЬМЕ]' if player.in_jail else ''}{' [ВЫБЫЛ]' if player.eliminated else ''}"
    bot1_text = f"{'▶ ' if gs.turn_index == 1 else '  '}{bot1.name}: {bot1.money}{bot1_cards}{' [В ТЮРЬМЕ]' if bot1.in_jail else ''}{' [ВЫБЫЛ]' if bot1.eliminated else ''}"
    bot2_text = f"{'▶ ' if gs.turn_index == 2 else '  '}{bot2.name}: {bot2.money}{bot2_cards}{' [В ТЮРЬМЕ]' if bot2.in_jail else ''}{' [ВЫБЫЛ]' if bot2.eliminated else ''}"
    bot3_text = f"{'▶ ' if gs.turn_index == 3 else '  '}{bot3.name}: {bot3.money}{bot3_cards}{' [В ТЮРЬМЕ]' if bot3.in_jail else ''}{' [ВЫБЫЛ]' if bot3.eliminated else ''}"

    player_score_text = font_player_1.render(player_text, True, PLAYER_COLORS[0])
    bot1_score_text = font_player_2.render(bot1_text, True, PLAYER_COLORS[1])
    bot2_score_text = font_player_3.render(bot2_text, True, PLAYER_COLORS[2])
    bot3_score_text = font_player_4.render(bot3_text, True, PLAYER_COLORS[3])

    screen.blit(player_score_text, (1100, 50))
    screen.blit(bot1_score_text, (1100, 150))
    screen.blit(bot2_score_text, (1100, 250))
    screen.blit(bot3_score_text, (1100, 350))

    if gs.dice_value > 0:
        dice_text = font_chat.render(f"Кубики: {gs.dice1} {gs.dice2}", True, BLACK)
        screen.blit(dice_text, (1100, 475))

    jackpot_text = font_chat.render(f"Джекпот: {gs.free_parking_jackpot}", True, BLACK)
    screen.blit(jackpot_text, (1300, 475))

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

    is_button_active = gs.step_phase == "waiting" and gs.turn_index == 0 and not gs.auction_active
    current_player = players[gs.turn_index] if gs.turn_index < len(players) else None
    if gs.turn_index == 0 and current_player and current_player.in_jail:
        button_text = "Тюрьма"
    else:
        button_text = "Бросить кубики"
    ui_components.draw_button(screen, is_button_active, button_text)

    can_build = gs.step_phase == "waiting" and gs.turn_index == 0 and not gs.auction_active and len(get_buildable_properties(gs.turn_index)) > 0
    ui_components.draw_build_button(screen, can_build, can_build)
    
    can_trade = gs.step_phase == "waiting" and gs.turn_index == 0 and not gs.auction_active and len([p for p in players if not p.eliminated and p.index != gs.turn_index]) > 0
    ui_components.draw_trade_button(screen, can_trade)
    
    player_props = get_player_properties(gs.turn_index) if gs.turn_index == 0 else []
    can_mortgage = gs.step_phase == "waiting" and gs.turn_index == 0 and not gs.auction_active and len(player_props) > 0
    ui_components.draw_mortgage_button(screen, can_mortgage)
    
    can_sell = gs.step_phase == "waiting" and gs.turn_index == 0 and not gs.auction_active and len(get_sellable_properties(gs.turn_index)) > 0
    ui_components.draw_sell_house_button(screen, can_sell)

    vertical_cells = {11, 13, 14, 16, 18, 19, 31, 32, 34, 37, 39}
    for idx, cell in enumerate(cells):
        if cell.owner is not None and cell.marker_coord:
            cx, cy = cell.marker_coord
            color = PLAYER_COLORS[cell.owner]
            pygame.draw.circle(screen, color, (cx, cy), 12)
            pygame.draw.circle(screen, BLACK, (cx, cy), 12, 2)
            
            if cell.mortgaged:
                z_text = font_chat.render("З", True, RED)
                z_rect = z_text.get_rect(center=(cx, cy - 22))
                screen.blit(z_text, z_rect)
        
        if cell.type == "property" and cell.price > 0 and PRICE_TEXT_COORDS.get(idx):
            price_text = font_chat.render(f"{cell.price}", True, BLACK)
            px, py = PRICE_TEXT_COORDS[idx]
            
            left_side = {11, 13, 14, 16, 18, 19}
            right_side = {31, 32, 34, 37, 39}
            
            if idx in left_side:
                price_text = pygame.transform.rotate(price_text, -90)
            elif idx in right_side:
                price_text = pygame.transform.rotate(price_text, 90)
            screen.blit(price_text, (px - price_text.get_width() // 2, py - price_text.get_height() // 2))

        if cell.type == "railroad" and cell.price > 0 and PRICE_TEXT_COORDS.get(idx):
            price_text = font_chat.render(f"{cell.price}", True, BLACK)
            px, py = PRICE_TEXT_COORDS[idx]
            
            left_side = {15}
            right_side = {35}
            
            if idx in left_side:
                price_text = pygame.transform.rotate(price_text, -90)
            elif idx in right_side:
                price_text = pygame.transform.rotate(price_text, 90)
            screen.blit(price_text, (px - price_text.get_width() // 2, py - price_text.get_height() // 2))
            
                

        if cell.type == "utility" and cell.price > 0 and PRICE_TEXT_COORDS.get(idx):
            price_text = font_chat.render(f"{cell.price}", True, BLACK)
            px, py = PRICE_TEXT_COORDS[idx]
            
            left_side = {12}
            
            if idx in left_side:
                price_text = pygame.transform.rotate(price_text, -90)
            screen.blit(price_text, (px - price_text.get_width() // 2, py - price_text.get_height() // 2))
            

        
        if cell.houses > 0 and hasattr(cell, 'house_coord') and cell.house_coord:
            hx, hy = cell.house_coord
            if cell.houses == 5:
                screen.blit(hotel_icon_small, (hx - hotel_icon_small.get_width() // 2, hy - hotel_icon_small.get_height() // 2))
            else:
                for i in range(cell.houses):
                    if idx in vertical_cells:
                        offset_y = (i - (cell.houses - 1) / 2) * 20
                        screen.blit(home_icon_small, (hx - home_icon_small.get_width() // 2, hy + offset_y - home_icon_small.get_height() // 2))
                    else:
                        offset_x = (i - (cell.houses - 1) / 2) * 20
                        screen.blit(home_icon_small, (hx + offset_x - home_icon_small.get_width() // 2, hy - home_icon_small.get_height() // 2))

    draw_chat(screen, messages)
    manager.draw_ui(screen)

    if gs.game_over and gs.winner_index is not None:
        winner = players[gs.winner_index]
        game_over_text = font_player_1.render(f"ПОБЕДИТЕЛЬ: {winner.name}!", True, GREEN)
        text_rect = game_over_text.get_rect(center=(WIN_WIDTH // 2, WIN_HEIGHT // 2))
        pygame.draw.rect(screen, WHITE, text_rect.inflate(20, 20))
        pygame.draw.rect(screen, BLACK, text_rect.inflate(20, 20), 3)
        screen.blit(game_over_text, text_rect)

    pygame.display.update()