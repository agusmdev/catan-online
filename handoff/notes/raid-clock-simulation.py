from fractions import Fraction
from random import Random


# A roll advances the raid 0, 1, or 2 days with probabilities 3/6, 2/6, 1/6.
remaining_rolls = [Fraction(0)] * 10
for day in range(7, -1, -1):
    remaining_rolls[day] = (
        2 + Fraction(2, 3) * remaining_rolls[day + 1]
        + Fraction(1, 3) * remaining_rolls[day + 2]
    )
print('Mean rolls to raid:', remaining_rolls[0], float(remaining_rolls[0]))

# Estimate time from day 0 to the next raid.
random = Random(20261231)
samples = 100_000
total_rolls = 0
first_attack_by_roll = [0] * 7
for _ in range(samples):
    days = 0
    rolls = 0
    while days < 8:
        face = random.randrange(6)
        days += (1, 1, 2, 0, 0, 0)[face]
        rolls += 1
    total_rolls += rolls
    if rolls < len(first_attack_by_roll):
        first_attack_by_roll[rolls] += 1
print('Simulated rolls per raid:', total_rolls / samples)
print('Raid within six rolls:', sum(first_attack_by_roll) / samples)
print('Rolls for ten laurels on average:', float(10 * remaining_rolls[0]))
print('Protected construction route:', 2 * 2 + 4 + 2 * 2 + 2)
