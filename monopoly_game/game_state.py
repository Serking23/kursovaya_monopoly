
# состояния связанные с ходами
turn_index = 0
step_phase = "waiting"
dice_value = 0
dice1 = 0
dice2 = 0
steps_remaining = 0
last_step_time = 0
action_end_time = 0

# состояния связанные с диалогами
buy_dialog = None
jail_dialog = None
build_dialog = None
trade_dialog = None

last_move_time = 0

free_parking_jackpot = 0
game_over = False
winner_index = None
doubles_count = 0


# состояния связанные с Трейдом
trade_active = False
trade_partner_index = None
trade_offer_properties = []
trade_offer_money = 0
trade_request_properties = []
trade_request_money = 0

pending_trade_offer = None

# состояния связанные с банкротством
creditor_index = None

# состояния связанные с аукционом
auction_active = False
auction_cell = None
auction_current_bid = 0
auction_bidder = None
auction_bots_order = []
auction_bots_order_index = 0