import random
from typing import List, Tuple, Optional
from constants import (
    PLAYER_COLORS, ACTION_DELAY, STARTING_MONEY, PASSING_START_BONUS,
    JAIL_PAYMENT, JAIL_MAX_TURNS, DOUBLES_LIMIT, PROPERTY_TAX, LUXURY_TAX
)
from cell import cells, COLOR_GROUPS, HOUSE_RENTS
from player import Player
from utils import add_chat_message
import game_state as gs


def roll_dice() -> Tuple[int, int]:
    dice1 = random.randint(1, 6)
    dice2 = random.randint(1, 6)
    return dice1, dice2


def get_owned_color_groups(player_index: int) -> List[str]:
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


def get_buildable_properties(player_index: int) -> List:
    owned_groups = get_owned_color_groups(player_index)
    buildable = []
    for color in owned_groups:
        for pos in COLOR_GROUPS[color]:
            cell = cells[pos]
            if cell.houses < 5:
                buildable.append(cell)
    return buildable


def calculate_rent(cell) -> int:
    if cell.houses == 0:
        return cell.rent
    return HOUSE_RENTS.get(cell.houses, cell.rent * 2)


def get_player_properties(player_index: int) -> List:
    return [c for c in cells if c.owner == player_index]


def calculate_property_value(cell) -> int:
    base_value = cell.price
    house_value = cell.houses * cell.house_price
    return base_value + house_value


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


def check_elimination(players: List[Player]) -> bool:
    current_player = players[gs.turn_index]
    if current_player.money < 0:
        current_player.eliminated = True
        add_chat_message(f"{current_player.name} обанкротился и выбыл из игры!",
                         PLAYER_COLORS[gs.turn_index])
        return True
    return False


def check_win_condition(players: List[Player]) -> bool:
    active_players = [p for p in players if not p.eliminated]
    if len(active_players) == 1:
        gs.game_over = True
        gs.winner_index = active_players[0].index
        add_chat_message(f"ПОБЕДИТЕЛЬ: {active_players[0].name}! Поздравляем!",
                         PLAYER_COLORS[active_players[0].index])
        gs.step_phase = "game_over"
        return True
    return False


def next_turn(players: List[Player], current_time: int) -> None:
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


def process_tax(cell, current_time: int,players: List[Player]) -> None:
    tax = PROPERTY_TAX if cell.price <= 200 else LUXURY_TAX
    players[gs.turn_index].money -= tax
    gs.free_parking_jackpot += tax
    add_chat_message(f"{players[gs.turn_index].name} заплатил налог {tax}. Джекпот: {gs.free_parking_jackpot}",
                     PLAYER_COLORS[gs.turn_index])
    gs.step_phase = "action_delay"
    gs.action_end_time = current_time + ACTION_DELAY


def process_chance_community(cell, current_time: int,players: List[Player]) -> None:
    bonus = random.choice([-50, -20, 0, 20, 50, 100])
    players[gs.turn_index].money += bonus
    if bonus > 0:
        add_chat_message(f"{players[gs.turn_index].name} получил {bonus} из {cell.type}",
                         PLAYER_COLORS[gs.turn_index])
    elif bonus < 0:
        add_chat_message(f"{players[gs.turn_index].name} потерял {-bonus} из {cell.type}",
                         PLAYER_COLORS[gs.turn_index])
    else:
        add_chat_message(f"{players[gs.turn_index].name} ничего не получил из {cell.type}",
                         PLAYER_COLORS[gs.turn_index])
    gs.step_phase = "action_delay"
    gs.action_end_time = current_time + ACTION_DELAY


def process_go_to_jail(current_time: int,players: List[Player]) -> None:
    players[gs.turn_index].position = 10
    players[gs.turn_index].in_jail = True
    add_chat_message(f"{players[gs.turn_index].name} отправлен в тюрьму",
                     PLAYER_COLORS[gs.turn_index])
    gs.step_phase = "action_delay"
    gs.action_end_time = current_time + ACTION_DELAY


def process_free_parking(current_time: int,players: List[Player]) -> None:
    if gs.free_parking_jackpot > 0:
        players[gs.turn_index].money += gs.free_parking_jackpot
        add_chat_message(f"{players[gs.turn_index].name} выиграл джекпот {gs.free_parking_jackpot}!",
                         PLAYER_COLORS[gs.turn_index])
    gs.step_phase = "action_delay"
    gs.action_end_time = current_time + ACTION_DELAY


def process_jail_visit(current_time: int,players: List[Player]) -> None:
    add_chat_message(f"{players[gs.turn_index].name} навестил друзей в тюрьме",
                     PLAYER_COLORS[gs.turn_index])
    gs.step_phase = "action_delay"
    gs.action_end_time = current_time + ACTION_DELAY
