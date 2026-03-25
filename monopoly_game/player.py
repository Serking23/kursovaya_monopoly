from dataclasses import dataclass, field
from typing import Optional
import pygame

@dataclass
class Player:
    money: int
    position: int
    image: pygame.Surface
    name: str
    index: int
    in_jail: bool = field(default=False)
    jail_turns: int = field(default=0)
    eliminated: bool = field(default=False)
    jail_free_cards: int = field(default=0)
