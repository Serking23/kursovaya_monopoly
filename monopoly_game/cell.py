from dataclasses import dataclass, field
from typing import Optional, Tuple, Dict, List

COLOR_GROUPS = {
    "darkpurple": [1, 3],
    "lightblue": [6, 8, 9],
    "pink": [11, 13, 14],
    "orange": [16, 18, 19],
    "red": [21, 23, 24],
    "yellow": [26, 27, 29],
    "green": [31, 32, 34],
    "blue": [37, 39]
}


@dataclass
class Cell:
    name: str
    type: str
    price: int = 0
    rent: int = 0
    color: Optional[str] = None
    marker_coord: Optional[Tuple[int, int]] = None
    house_price: int = 0
    house_coord: Optional[Tuple[int, int]] = None
    owner: Optional[int] = field(default=None)
    houses: int = field(default=0)
    mortgaged: bool = field(default=False)
    
    @property
    def mortgage_value(self) -> int:
        return self.price // 2
    
    @property
    def unmortgage_price(self) -> int:
        return int(self.mortgage_value * 1.1)
    
    def can_mortgage(self) -> bool:
        if self.mortgaged:
            return False
        if self.houses > 0:
            return False
        if self.color:
            color_cells = COLOR_GROUPS.get(self.color, [])
            for pos in color_cells:
                if cells[pos].houses > 0:
                    return False
        return True
    
    def mortgage(self, player) -> str:
        if not self.can_mortgage():
            if self.houses > 0 or self.mortgaged:
                return "Нельзя заложить"
            color_cells = COLOR_GROUPS.get(self.color, [])
            for pos in color_cells:
                if cells[pos].houses > 0:
                    return "Сначала продайте все строения в этой цветовой группе"
            return "Ошибка залога"
        
        self.mortgaged = True
        player.money += self.mortgage_value
        return f"Заложено за {self.mortgage_value}₽"
    
    def unmortgage(self, player) -> str:
        if not self.mortgaged:
            return "Не заложено"
        
        if player.money < self.unmortgage_price:
            return f"Недостаточно денег. Нужно {self.unmortgage_price}₽"
        
        player.money -= self.unmortgage_price
        self.mortgaged = False
        return f"Выкуплено за {self.unmortgage_price}₽"
    
    def sell_houses_first(self, player) -> int:
        if self.houses == 0:
            return 0
        
        sell_price = 0
        for _ in range(self.houses):
            sell_price += self.house_price // 2
            self.houses -= 1
        
        player.money += sell_price
        return sell_price


COLOR_GROUPS = {
    "darkpurple": [1, 3],
    "lightblue": [6, 8, 9],
    "pink": [11, 13, 14],
    "orange": [16, 18, 19],
    "red": [21, 23, 24],
    "yellow": [26, 27, 29],
    "green": [31, 32, 34],
    "blue": [37, 39]
}

HOUSE_RENTS = {
    0: 1,
    1: 5,
    2: 15,
    3: 35,
    4: 50,
    5: 100
}


MARKER_COORDS = {
    1: (885, 915),   # Прокопьевск
    3: (718, 915),   # Юрга
    5: (545, 915),   # Ж/д вокзал (первый)
    6: (455, 915),   # Кемерово
    8: (285, 915),   # Белово
    9: (195, 915),   # Новокузнецк
    11: (165, 890),  # Мундыбаш
    12: (165, 800),  # Энергетическая компания
    13: (165, 715),  # Шерегеш
    14: (165, 625),  # Берёзовский
    15: (165, 540),  # Ж/д вокзал (второй)
    16: (165, 450),  # Таштагол
    18: (165, 275),  # Гурьевск
    19: (165, 195),  # Тайга
    21: (190, 165),  # Полысаево
    23: (365, 165),  # Топки
    24: (455, 165),  # Мариинск
    25: (545, 165),  # Ж/д вокзал (третий)
    26: (628, 165),  # Салаир
    27: (715, 165),  # Мыски
    28: (803, 165),  # Водопровод
    29: (890, 165),  # Осинники
    31: (915, 193),  # Калтан
    32: (915, 280),  # Анжеро-Судженск
    34: (915, 455),  # Киселевск
    35: (915, 545),  # Ж/д вокзал (четвёртый)
    37: (915, 715),  # Ленинск-Кузнецкий
    39: (915, 885)   # Междуреченск
}


HOUSE_COORDS = {
    1: (885, 950),   # Прокопьевск
    3: (718, 950),   # Юрга
    6: (455, 950),   # Кемерово
    8: (285, 950),   # Белово
    9: (195, 950),   # Новокузнецк
    11: (135, 890),  # Мундыбаш
    13: (135, 715),  # Шерегеш
    14: (135, 625),  # Берёзовский
    16: (135, 450),  # Таштагол
    18: (135, 275),  # Гурьевск
    19: (135, 195),  # Тайга
    21: (195, 130),  # Полысаево
    23: (365, 130),  # Топки
    24: (455, 130),  # Мариинск
    26: (628, 130),  # Салаир
    27: (715, 130),  # Мыски
    29: (890, 130),  # Осинники
    31: (950, 193),  # Калтан
    32: (950, 280),  # Анжеро-Судженск
    34: (950, 455),  # Киселевск
    37: (950, 715),  # Ленинск-Кузнецкий
    39: (950, 885)   # Междуреченск
}

PRICE_TEXT_COORDS = {
    1: (888, 1060),   # Прокопьевск
    3: (718, 1060),   # Юрга
    5: (545, 1060),    # Жд вокзал
    6: (455, 1060),   # Кемерово
    8: (285, 1060),   # Белово
    9: (195, 1060),   # Новокузнецк
    11: (20, 890),  # Мундыбаш (слева)
    12: (20, 805), # Электроэнергия  
    13: (20, 715),  # Шерегеш
    14: (20, 625),  # Берёзовский
    15: (20, 545), # Жд вокзал
    16: (20, 450),  # Таштагол
    18: (20, 275),  # Гурьевск
    19: (20, 195),  # Тайга
    21: (195, 20),  # Полысаево
    23: (365, 20),  # Топки
    24: (455, 20),  # Мариинск
    25: (540, 20), # Жд вокзал     
    26: (628, 20),  # Салаир
    27: (715, 20),  # Мыски
    28: (805, 20), # Водопровод  
    29: (890, 20),  # Осинники (справа)
    31: (1065, 193),  # Калтан
    32: (1065, 280),  # Анжеро-Судженск
    34: (1065, 455),  # Киселевск
    35: (1065, 550),   # ЖД вокзал
    37: (1065, 715),  # Ленинск-Кузнецкий
    39: (1065, 885)   # Междуреченск
}


cells = [
    Cell("Старт", "start"),
    Cell("Прокопьевск", "property", 60, 2, "darkpurple", marker_coord=MARKER_COORDS.get(1), house_price=50, house_coord=HOUSE_COORDS.get(1)),
    Cell("Общественная казна", "community"),
    Cell("Юрга", "property", 60, 4, "darkpurple", marker_coord=MARKER_COORDS.get(3), house_price=50, house_coord=HOUSE_COORDS.get(3)),
    Cell("Налог", "tax", 200),
    Cell("Ж/д вокзал", "railroad", 200, 25, marker_coord=MARKER_COORDS.get(5)),
    Cell("Кемерово", "property", 100, 6, "lightblue", marker_coord=MARKER_COORDS.get(6), house_price=50, house_coord=HOUSE_COORDS.get(6)),
    Cell("Шанс", "chance"),
    Cell("Белово", "property", 100, 6, "lightblue", marker_coord=MARKER_COORDS.get(8), house_price=50, house_coord=HOUSE_COORDS.get(8)),
    Cell("Новокузнецк", "property", 120, 8, "lightblue", marker_coord=MARKER_COORDS.get(9), house_price=50, house_coord=HOUSE_COORDS.get(9)),
    Cell("Тюрьма", "jail"),
    Cell("Мундыбаш", "property", 140, 10, "pink", marker_coord=MARKER_COORDS.get(11), house_price=100, house_coord=HOUSE_COORDS.get(11)),
    Cell("Энергетическая компания", "utility", 150, marker_coord=MARKER_COORDS.get(12)),
    Cell("Шерегеш", "property", 140, 10, "pink", marker_coord=MARKER_COORDS.get(13), house_price=100, house_coord=HOUSE_COORDS.get(13)),
    Cell("Берёзовский", "property", 160, 12, "pink", marker_coord=MARKER_COORDS.get(14), house_price=100, house_coord=HOUSE_COORDS.get(14)),
    Cell("Ж/д вокзал", "railroad", 200, 25, marker_coord=MARKER_COORDS.get(15)),
    Cell("Таштагол", "property", 180, 14, "orange", marker_coord=MARKER_COORDS.get(16), house_price=100, house_coord=HOUSE_COORDS.get(16)),
    Cell("Общественная казна", "community"),
    Cell("Гурьевск", "property", 180, 14, "orange", marker_coord=MARKER_COORDS.get(18), house_price=100, house_coord=HOUSE_COORDS.get(18)),
    Cell("Тайга", "property", 200, 16, "orange", marker_coord=MARKER_COORDS.get(19), house_price=100, house_coord=HOUSE_COORDS.get(19)),
    Cell("Бесплатная парковка", "parking"),
    Cell("Полысаево", "property", 220, 18, "red", marker_coord=MARKER_COORDS.get(21), house_price=150, house_coord=HOUSE_COORDS.get(21)),
    Cell("Шанс", "chance"),
    Cell("Топки", "property", 220, 18, "red", marker_coord=MARKER_COORDS.get(23), house_price=150, house_coord=HOUSE_COORDS.get(23)),
    Cell("Мариинск", "property", 240, 20, "red", marker_coord=MARKER_COORDS.get(24), house_price=150, house_coord=HOUSE_COORDS.get(24)),
    Cell("Ж/д вокзал", "railroad", 200, 25, marker_coord=MARKER_COORDS.get(25)),
    Cell("Салаир", "property", 260, 22, "yellow", marker_coord=MARKER_COORDS.get(26), house_price=150, house_coord=HOUSE_COORDS.get(26)),
    Cell("Мыски", "property", 260, 22, "yellow", marker_coord=MARKER_COORDS.get(27), house_price=150, house_coord=HOUSE_COORDS.get(27)),
    Cell("Водопровод", "utility", 150, marker_coord=MARKER_COORDS.get(28)),
    Cell("Осинники", "property", 280, 24, "yellow", marker_coord=MARKER_COORDS.get(29), house_price=150, house_coord=HOUSE_COORDS.get(29)),
    Cell("В тюрьму", "go_to_jail"),
    Cell("Калтан", "property", 300, 26, "green", marker_coord=MARKER_COORDS.get(31), house_price=200, house_coord=HOUSE_COORDS.get(31)),
    Cell("Анжеро-Судженск", "property", 300, 26, "green", marker_coord=MARKER_COORDS.get(32), house_price=200, house_coord=HOUSE_COORDS.get(32)),
    Cell("Общественная казна", "community"),
    Cell("Киселевск", "property", 320, 28, "green", marker_coord=MARKER_COORDS.get(34), house_price=200, house_coord=HOUSE_COORDS.get(34)),
    Cell("Ж/д вокзал", "railroad", 200, 25, marker_coord=MARKER_COORDS.get(35)),
    Cell("Шанс", "chance"),
    Cell("Ленинск-Кузнецкий", "property", 350, 35, "blue", marker_coord=MARKER_COORDS.get(37), house_price=300, house_coord=HOUSE_COORDS.get(37)),
    Cell("Налог", "tax", 100),
    Cell("Междуреченск", "property", 400, 50, "blue", marker_coord=MARKER_COORDS.get(39), house_price=300, house_coord=HOUSE_COORDS.get(39))
]

def get_cell(position):
    return cells[position]