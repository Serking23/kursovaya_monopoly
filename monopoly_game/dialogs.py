import pygame
import pygame_gui as pgui


class DialogWindow(pgui.elements.UIWindow):
    def __init__(self, position, manager, title, message, buttons):
        button_width = 120
        button_height = 40
        button_spacing = 10
        num_buttons = len(buttons) if buttons else 1
        
        dialog_width = max(400, num_buttons * button_width + (num_buttons - 1) * button_spacing + 60)
        
        lines = message.split('\n')
        dialog_height = max(150, len(lines) * 30 + 100)
        
        super().__init__(
            pygame.Rect(position, (dialog_width, dialog_height)),
            manager,
            window_display_title=title,
            object_id='#dialog'
        )
        
        label_height = len(lines) * 25 + 20
        self.message = pgui.elements.UILabel(
            relative_rect=pygame.Rect(20, 20, dialog_width - 40, label_height),
            text=message,
            manager=manager,
            container=self
        )
        
        self.buttons = {}
        total_buttons_width = num_buttons * button_width + (num_buttons - 1) * button_spacing
        x_start = (dialog_width - total_buttons_width) // 2
        x_pos = x_start
        for btn_text in buttons:
            long_text = len(btn_text) > 8
            btn_w = button_width + 40 if long_text else button_width
            self.buttons[btn_text] = pgui.elements.UIButton(
                relative_rect=pygame.Rect(x_pos, label_height + 20, btn_w, button_height),
                text=btn_text,
                manager=manager,
                container=self
            )
            x_pos += btn_w + button_spacing


class TradeDialog(pgui.elements.UIWindow):
    def __init__(self, position, manager, title, player_money, partner_money, player_props, partner_props, partner_name):
        dialog_width = 600
        dialog_height = 500
        
        super().__init__(
            pygame.Rect(position, (dialog_width, dialog_height)),
            manager,
            window_display_title=title,
            object_id='#trade_dialog'
        )
        
        self.selected_player = set()
        self.selected_partner = set()
        
        y_pos = 20
        
        self.money_labels = {}
        self.money_inputs = {}
        
        self.selected_labels = pgui.elements.UILabel(
            relative_rect=pygame.Rect(20, y_pos, 550, 25),
            text="Выбрано: ничего",
            manager=manager,
            container=self
        )
        y_pos += 30
        
        pgui.elements.UILabel(
            relative_rect=pygame.Rect(20, y_pos, 250, 25),
            text=f"Вы отдаёте (у вас {player_money}₽):",
            manager=manager,
            container=self
        )
        self.money_inputs['give'] = pgui.elements.UITextEntryLine(
            relative_rect=pygame.Rect(280, y_pos, 100, 30),
            manager=manager,
            container=self
        )
        self.money_inputs['give'].set_text("0")
        y_pos += 35
        
        self.buttons = {}
        col = 0
        row = 0
        for prop in player_props:
            btn_text = f"-{prop.name}"
            self.buttons[btn_text] = pgui.elements.UIButton(
                relative_rect=pygame.Rect(20 + col * 140, y_pos + row * 35, 130, 30),
                text=btn_text,
                manager=manager,
                container=self
            )
            col += 1
            if col >= 4:
                col = 0
                row += 1
        
        y_pos += (row + 1) * 35 + 20
        
        pgui.elements.UILabel(
            relative_rect=pygame.Rect(20, y_pos, 250, 25),
            text=f"Вы получаете (у {partner_name} {partner_money}₽):",
            manager=manager,
            container=self
        )
        self.money_inputs['get'] = pgui.elements.UITextEntryLine(
            relative_rect=pygame.Rect(280, y_pos, 100, 30),
            manager=manager,
            container=self
        )
        self.money_inputs['get'].set_text("0")
        y_pos += 35
        
        col = 0
        row = 0
        for prop in partner_props:
            btn_text = f"+{prop.name}"
            self.buttons[btn_text] = pgui.elements.UIButton(
                relative_rect=pygame.Rect(20 + col * 140, y_pos + row * 35, 130, 30),
                text=btn_text,
                manager=manager,
                container=self
            )
            col += 1
            if col >= 4:
                col = 0
                row += 1
        
        y_pos += (row + 1) * 35 + 20
        
        btn_y = y_pos
        self.buttons["Отправить"] = pgui.elements.UIButton(
            relative_rect=pygame.Rect(150, btn_y, 120, 40),
            text="Отправить",
            manager=manager,
            container=self
        )
        self.buttons["Отмена"] = pgui.elements.UIButton(
            relative_rect=pygame.Rect(330, btn_y, 120, 40),
            text="Отмена",
            manager=manager,
            container=self
        )
    
    def toggle_property(self, prop_name, is_player_prop):
        if is_player_prop:
            if prop_name in self.selected_player:
                self.selected_player.remove(prop_name)
                self.buttons[f"-{prop_name}"].set_text(f"-{prop_name}")
            else:
                self.selected_player.add(prop_name)
                self.buttons[f"-{prop_name}"].set_text(f"✓-{prop_name}")
        else:
            if prop_name in self.selected_partner:
                self.selected_partner.remove(prop_name)
                self.buttons[f"+{prop_name}"].set_text(f"+{prop_name}")
            else:
                self.selected_partner.add(prop_name)
                self.buttons[f"+{prop_name}"].set_text(f"✓+{prop_name}")
        
        self.update_selected_label()
    
    def update_selected_label(self):
        parts = []
        if self.selected_player:
            parts.append(f"Отдаёте: {', '.join(self.selected_player)}")
        if self.selected_partner:
            parts.append(f"Получаете: {', '.join(self.selected_partner)}")
        
        text = "Выбрано: " + (", ".join(parts) if parts else "ничего")
        self.selected_labels.set_text(text)
    
    def get_selected(self):
        return list(self.selected_player), list(self.selected_partner)
    
    def get_money_values(self):
        try:
            give = int(self.money_inputs['give'].get_text())
            get = int(self.money_inputs['get'].get_text())
            return give, get
        except:
            return 0, 0