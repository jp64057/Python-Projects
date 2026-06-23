import random
import sys
from collections import Counter
from itertools import combinations

# The board/cards use Unicode suit and box-drawing glyphs; force UTF-8 so the
# game runs in legacy Windows consoles (cp1252) without crashing.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding='utf-8')
    except (AttributeError, ValueError):
        pass

SUITS = {'Hearts': '♥', 'Diamonds': '♦', 'Clubs': '♣', 'Spades': '♠'}
RANKS = ['A', '2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K']

# Numeric value of each rank for hand evaluation (Ace high).
RANK_VALUE = {r: v for v, r in enumerate(
    ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K', 'A'], start=2)}

HAND_NAMES = [
    'High Card', 'Pair', 'Two Pair', 'Three of a Kind', 'Straight',
    'Flush', 'Full House', 'Four of a Kind', 'Straight Flush',
]


# ---------------------------------------------------------------------------
# Deck
# ---------------------------------------------------------------------------

def create_deck():
    return [(rank, SUITS[suit]) for suit in SUITS for rank in RANKS]


def shuffle_deck(deck):
    random.shuffle(deck)


def deal(deck, n=2):
    hand = deck[:n]
    del deck[:n]
    return hand


# ---------------------------------------------------------------------------
# ASCII rendering
# ---------------------------------------------------------------------------

def card_ascii(card):
    rank, suit = card
    left = rank.ljust(2)
    right = rank.rjust(2)
    return [
        '┌─────────┐',
        f'|{left}       |',
        '|         |',
        f'|    {suit}    |',
        '|         |',
        f'|       {right}|',
        '└─────────┘',
    ]


def render_hand_ascii(hand):
    if not hand:
        return '(none)'
    card_lines = [card_ascii(c) for c in hand]
    out_lines = []
    for row in range(len(card_lines[0])):
        out_lines.append('  '.join(card_lines[i][row] for i in range(len(card_lines))))
    return '\n'.join(out_lines)


# ---------------------------------------------------------------------------
# Hand evaluation (best 5-card hand out of 7)
# ---------------------------------------------------------------------------

def score_five(cards):
    """Return a comparable tuple; larger means a stronger 5-card hand."""
    values = sorted((RANK_VALUE[r] for r, _ in cards), reverse=True)
    suits = [s for _, s in cards]
    counts = Counter(values)
    # Ranks ordered by (count, value) descending -> natural kicker order.
    ordered = [v for v, _ in sorted(counts.items(), key=lambda x: (x[1], x[0]), reverse=True)]
    pattern = sorted(counts.values(), reverse=True)

    is_flush = len(set(suits)) == 1

    distinct = sorted(set(values), reverse=True)
    straight_high = None
    if len(distinct) == 5 and distinct[0] - distinct[4] == 4:
        straight_high = distinct[0]
    elif set(values) == {14, 5, 4, 3, 2}:  # wheel: A-2-3-4-5
        straight_high = 5

    if straight_high and is_flush:
        return (8, (straight_high,))
    if pattern == [4, 1]:
        return (7, tuple(ordered))
    if pattern == [3, 2]:
        return (6, tuple(ordered))
    if is_flush:
        return (5, tuple(values))
    if straight_high:
        return (4, (straight_high,))
    if pattern == [3, 1, 1]:
        return (3, tuple(ordered))
    if pattern == [2, 2, 1]:
        return (2, tuple(ordered))
    if pattern == [2, 1, 1, 1]:
        return (1, tuple(ordered))
    return (0, tuple(values))


def best_hand(seven):
    """Best 5-card score from up to 7 cards."""
    return max(score_five(combo) for combo in combinations(seven, 5))


# ---------------------------------------------------------------------------
# Player
# ---------------------------------------------------------------------------

class Player:
    def __init__(self, name, stack, is_human=False):
        self.name = name
        self.stack = stack
        self.is_human = is_human
        self.hole = []
        self.current_bet = 0   # chips committed on the current street
        self.committed = 0     # chips committed across the whole hand
        self.folded = False
        self.all_in = False

    def reset_for_hand(self):
        self.hole = []
        self.current_bet = 0
        self.committed = 0
        self.folded = False
        self.all_in = False


def post(player, amount):
    """Move up to `amount` chips from stack into the pot. Returns chips paid."""
    amount = max(0, min(amount, player.stack))
    player.stack -= amount
    player.current_bet += amount
    player.committed += amount
    if player.stack == 0:
        player.all_in = True
    return amount


def pot_total(players):
    return sum(p.committed for p in players)


# ---------------------------------------------------------------------------
# Actions
# ---------------------------------------------------------------------------

def get_human_action(p, to_call, current_bet, last_raise, can_raise):
    min_raise_to = current_bet + last_raise
    max_raise_to = p.current_bet + p.stack
    while True:
        opts = ['(f)old']
        if to_call == 0:
            opts.append('(c)heck')
        else:
            opts.append(f'(c)all {min(to_call, p.stack)}')
        if can_raise and max_raise_to > current_bet:
            verb = 'bet' if current_bet == 0 else 'raise'
            opts.append(f'({verb[0]}){verb} <to>  (min {min_raise_to}, all-in {max_raise_to})')
        opts.append('(a)ll-in')
        print('  Options: ' + '   '.join(opts))
        cmd = input('  > ').strip().lower().split()
        if not cmd:
            continue
        verb = cmd[0]

        if verb in ('f', 'fold'):
            return ('fold', 0)
        if verb in ('c', 'call', 'check', 'k'):
            return ('check' if to_call == 0 else 'call', 0)
        if verb in ('a', 'allin', 'all-in'):
            if max_raise_to <= current_bet:
                return ('call', 0)  # all-in is only enough to (partially) call
            return ('raise', max_raise_to)
        if verb in ('b', 'bet', 'r', 'raise'):
            if not can_raise:
                print('  Cannot raise here.')
                continue
            if len(cmd) < 2:
                print('  Specify an amount, e.g. "raise 80".')
                continue
            try:
                target = int(cmd[1])
            except ValueError:
                print('  Amount must be a whole number.')
                continue
            if target > max_raise_to:
                print(f'  You only have {max_raise_to} to raise to.')
                continue
            if target < min_raise_to and target != max_raise_to:
                print(f'  Minimum raise is to {min_raise_to} (or all-in {max_raise_to}).')
                continue
            return ('raise', target)
        print('  Unrecognized command.')


def preflop_strength(hole):
    (r1, s1), (r2, s2) = hole
    v1, v2 = RANK_VALUE[r1], RANK_VALUE[r2]
    hi, lo = max(v1, v2), min(v1, v2)
    score = (hi + lo) / 28.0 * 0.4
    if v1 == v2:
        score += 0.4 + (hi - 2) / 12 * 0.2
    if s1 == s2:
        score += 0.1
    gap = hi - lo
    if v1 != v2:
        if gap == 1:
            score += 0.08
        elif gap == 2:
            score += 0.04
    return min(score, 1.0)


def made_strength(hole, community):
    cat, kickers = best_hand(hole + list(community))
    score = cat / 8.0
    if cat == 0:
        score += kickers[0] / 14 * 0.15
    return min(score, 1.0)


def ai_action(p, to_call, current_bet, last_raise, pot, can_raise, stage):
    if stage == 'preflop':
        strength = preflop_strength(p.hole)
    else:
        strength = made_strength(p.hole, p._community)
    r = random.random()
    max_raise_to = p.current_bet + p.stack

    def raise_to():
        target = current_bet + max(last_raise, int(0.66 * max(pot, last_raise)))
        target = min(target, max_raise_to)
        if target < current_bet + last_raise:
            target = min(current_bet + last_raise, max_raise_to)
        return target

    if to_call == 0:
        if can_raise and (strength > 0.65 or (r < 0.15 and strength > 0.3)):
            return ('raise', raise_to())
        return ('check', 0)

    pot_odds = to_call / (pot + to_call) if (pot + to_call) > 0 else 0
    if strength > 0.82 and can_raise and r < 0.7:
        return ('raise', raise_to())
    if strength > pot_odds + 0.08:
        return ('call', 0)
    if can_raise and r < 0.07:  # occasional bluff
        return ('raise', raise_to())
    return ('fold', 0)


# ---------------------------------------------------------------------------
# Betting round
# ---------------------------------------------------------------------------

def betting_round(players, community, first_idx, big_blind, stage):
    """Run one street of betting. Returns False if the hand ended on a fold."""
    order = [players[first_idx], players[1 - first_idx]]
    pending = [p for p in order if not p.folded and not p.all_in]
    last_raise = big_blind

    # Attach community so the AI can read it without extra plumbing.
    for p in players:
        p._community = community

    while pending:
        p = pending.pop(0)
        if p.folded or p.all_in:
            continue
        opp = next((q for q in players if q is not p and not q.folded), None)
        if opp is None:
            break

        current_bet = max(q.current_bet for q in players if not q.folded)
        to_call = current_bet - p.current_bet
        if opp.all_in and to_call == 0:
            continue  # nothing left to do; opponent can't act on a raise
        can_raise = not opp.all_in and p.stack > to_call

        if p.is_human:
            action, target = get_human_action(p, to_call, current_bet, last_raise, can_raise)
        else:
            action, target = ai_action(p, to_call, current_bet, last_raise,
                                        pot_total(players), can_raise, stage)

        if action == 'fold':
            p.folded = True
            print(f'  {p.name} folds.')
            return False
        if action in ('check', 'call'):
            paid = post(p, to_call)
            if action == 'check':
                print(f'  {p.name} checks.')
            elif p.all_in:
                print(f'  {p.name} calls all-in for {paid}.')
            else:
                print(f'  {p.name} calls {paid}.')
        elif action == 'raise':
            paid = post(p, target - p.current_bet)
            new_level = p.current_bet
            raise_amount = new_level - current_bet
            if raise_amount > 0:
                last_raise = max(last_raise, raise_amount)
            verb = 'bets' if current_bet == 0 else 'raises to'
            tag = ' all-in' if p.all_in else ''
            print(f'  {p.name} {verb} {new_level}{tag}.')
            if not opp.folded and not opp.all_in and opp not in pending:
                pending.append(opp)

    return True


# ---------------------------------------------------------------------------
# Pot settlement
# ---------------------------------------------------------------------------

def settle(players, result):
    """result: 0, 1 (winner index) or 'split'. Refunds uncalled chips first."""
    committed = [players[0].committed, players[1].committed]
    if committed[0] != committed[1]:
        hi_idx = 0 if committed[0] > committed[1] else 1
        refund = abs(committed[0] - committed[1])
        players[hi_idx].stack += refund
        players[hi_idx].committed -= refund

    pot = pot_total(players)
    if result == 'split':
        players[0].stack += pot // 2
        players[1].stack += pot - pot // 2
    else:
        players[result].stack += pot
    for p in players:
        p.committed = 0
    return pot


# ---------------------------------------------------------------------------
# One hand
# ---------------------------------------------------------------------------

def show_state(players, community, hero_idx):
    print('\n' + '=' * 40)
    print(f'Pot: {pot_total(players)}')
    for p in players:
        tag = ' (you)' if p.is_human else ''
        print(f'  {p.name}{tag}: {p.stack} chips')
    print('Board:')
    print(render_hand_ascii(community))
    hero = players[hero_idx]
    print('Your hand:')
    print(render_hand_ascii(hero.hole))
    print('=' * 40)


def play_hand(players, button_idx, small_blind, big_blind):
    for p in players:
        p.reset_for_hand()

    deck = create_deck()
    shuffle_deck(deck)
    for p in players:
        p.hole = deal(deck, 2)

    community = []
    hero_idx = next(i for i, p in enumerate(players) if p.is_human)

    # Heads-up: button posts the small blind and acts first pre-flop.
    sb_idx = button_idx
    bb_idx = 1 - button_idx
    post(players[sb_idx], small_blind)
    post(players[bb_idx], big_blind)
    print(f'\n{players[sb_idx].name} posts small blind {small_blind}, '
          f'{players[bb_idx].name} posts big blind {big_blind}.')

    streets = [
        ('preflop', 0, sb_idx),     # button acts first pre-flop
        ('flop', 3, bb_idx),        # non-button acts first post-flop
        ('turn', 1, bb_idx),
        ('river', 1, bb_idx),
    ]

    for stage, n_cards, first_idx in streets:
        if n_cards:
            deal(deck, 1)  # burn
            community.extend(deal(deck, n_cards))
        if stage != 'preflop':  # keep the blinds live for the pre-flop round
            for p in players:
                p.current_bet = 0

        print(f'\n--- {stage.upper()} ---')
        if stage != 'preflop':
            print('Board:')
            print(render_hand_ascii(community))
        show_state(players, community, hero_idx)

        # If both are all-in, no betting is possible; just keep dealing.
        active = [p for p in players if not p.folded]
        if sum(1 for p in active if not p.all_in) >= 2:
            if not betting_round(players, community, first_idx, big_blind, stage):
                winner = next(i for i, p in enumerate(players) if not p.folded)
                pot = settle(players, winner)
                print(f'\n{players[winner].name} wins {pot} (opponent folded).')
                return

    # Showdown
    print('\n--- SHOWDOWN ---')
    while len(community) < 5:  # fill board if we got here via all-in
        community.extend(deal(deck, 1))
    print('Board:')
    print(render_hand_ascii(community))

    scores = []
    for p in players:
        s = best_hand(p.hole + community)
        scores.append(s)
        print(f'\n{p.name} shows {HAND_NAMES[s[0]]}:')
        print(render_hand_ascii(p.hole))

    if scores[0] > scores[1]:
        result = 0
    elif scores[1] > scores[0]:
        result = 1
    else:
        result = 'split'

    pot = settle(players, result)
    if result == 'split':
        print(f'\nSplit pot: {pot} chips divided.')
    else:
        print(f'\n{players[result].name} wins {pot} with {HAND_NAMES[scores[result][0]]}.')


# ---------------------------------------------------------------------------
# Game loop
# ---------------------------------------------------------------------------

def main():
    print('=== Heads-Up Texas Hold\'em ===')
    starting_stack = 1000
    small_blind, big_blind = 10, 20
    players = [Player('You', starting_stack, is_human=True),
               Player('CPU', starting_stack)]
    button_idx = 0

    while all(p.stack > 0 for p in players):
        play_hand(players, button_idx, small_blind, big_blind)
        print('\n' + '-' * 40)
        for p in players:
            print(f'  {p.name}: {p.stack} chips')

        if any(p.stack <= 0 for p in players):
            break
        cont = input('\nDeal another hand? (Y/n) ').strip().lower()
        if cont in ('n', 'no', 'q', 'quit'):
            break
        button_idx = 1 - button_idx  # alternate the button

    print('\n=== Game over ===')
    winner = max(players, key=lambda p: p.stack)
    print(f'{winner.name} finishes with {winner.stack} chips.')


if __name__ == '__main__':
    main()
