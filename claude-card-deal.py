import random

SUITS = {'Hearts': '♥', 'Diamonds': '♦', 'Clubs': '♣', 'Spades': '♠'}
RANKS = ['A', '2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K']


def create_deck():
	return [(rank, SUITS[suit]) for suit in SUITS for rank in RANKS]


def shuffle_deck(deck):
	random.shuffle(deck)


def deal(deck, n=2):
	hand = deck[:n]
	del deck[:n]
	return hand


def card_ascii(card):
	rank, suit = card
	# ensure rank fits in two-char width on edges
	left = rank.ljust(2)
	right = rank.rjust(2)
	lines = []
	lines.append('┌─────────┐')
	lines.append(f'|{left}       |')
	lines.append('|         |')
	lines.append(f'|    {suit}    |')
	lines.append('|         |')
	lines.append(f'|       {right}|')
	lines.append('└─────────┘')
	return lines


def render_hand_ascii(hand):
	card_lines = [card_ascii(c) for c in hand]
	# transpose and join with a space
	out_lines = []
	for row in range(len(card_lines[0])):
		out_lines.append('  '.join(card_lines[i][row] for i in range(len(card_lines))))
	return '\n'.join(out_lines)


def main():
	deck = create_deck()
	shuffle_deck(deck)
	player = deal(deck, 2)
	print('Player hand:')
	print(render_hand_ascii(player))


if __name__ == '__main__':
	main()

