"""C3 battle score. Coordinates are forward from the root, y down. No hit callbacks.

Each row: tick, head lead, sink, nod°, hair drag, right wrist x y, key turn°,
left wrist x y, fingers, expression. A tick is 1/120 s. No tweening.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Key:
    at:int; lead:int; sink:int; nod:int; drag:int
    rx:int; ry:int; turn:int; lx:int; ly:int; fingers:str; face:str


SCORE = {}


def clip(name, stop, lines):
    keys = []
    for line in lines.strip().splitlines():
        *points, fingers, face = line.split()
        keys.append(Key(*map(int, points), fingers, face))
    assert keys[0].at == 0 and keys[-1].at < stop
    SCORE[name] = (stop, keys)


# Basic: punch with the free hand. The order and possible hit are simultaneous.
clip('basic-cast', 40, '''
 0  5  2  5  8   -17 152 49    27 149 fist  strike
 4  6  3  7 10   -18 154 58    28 150 fist  strike
 9  5  2  5  7   -18 155 54    26 151 fist  aim
15  3  0  1  4   -16 155 43    21 152 fold  aim
22  0 -1 -3  0   -14 153 26    16 152 fold  soft
31  1  0  0  2   -13 154 16    15 155 rest  soft
''')

# Anticipation is optional, ONLY for a hold that Read() has armed. Its first
# sample has holdAge=1. At age=36 an order, if accepted, REPLACES the pose.
clip('rally-hold', 35, '''
 0  1  0  0  2   -13 154 16    15 155 rest soft
 6  0  1  3  2   -15 155 32    16 153 fold aim
13 -1  2  6  0   -17 153 58    16 150 fold shut
21 -2  3  9 -1   -19 150 76    16 148 fold shut
29 -2  4 10 -1   -20 148 91    17 148 fist shut
''')
clip('rally-cast', 60, '''
 0  2 -2 -8  6   -21 141 101   25 137 wing  call
 4  4 -3 -9  9   -21 139 109   27 135 wing  call
10  4 -3 -7 11   -21 140 107   27 136 wing  call
17  3 -2 -4  8   -21 143  95   27 140 open  call
25  3  0 -1  6   -20 146  80   26 144 open  aim
34  2  1  2  3   -18 150  64   24 148 open  aim
43  1  2  3  1   -17 153  40   20 152 fold  blink
50  1  1  2  1   -15 155  25   17 154 fold  soft
56  1  0  0  2   -13 154  16   15 155 rest  soft
''')

# Ember: an offered palm, a curled recall, then a pointed pursuit.
clip('ember-summon', 60, '''
 0  2  1  2  4   -15 150 38    23 154 open call
 6  3  0  0  6   -17 147 50    25 152 open call
12  4 -1 -3  8   -18 145 63    26 149 open call
18  4 -1 -4  7   -19 144 70    26 147 open aim
26  3  0 -1  5   -18 145 61    25 148 open aim
35  2  1  1  2   -16 149 46    22 150 open soft
44  1  1  2  0   -15 152 30    18 153 fold soft
52  1  0  0  2   -13 154 16    15 155 rest soft
''')
clip('ember-hold', 35, '''
 0  1  0  0  2   -13 154 16    15 155 rest soft
 7  1  0  0  2   -14 155 22    18 155 open aim
14  2  1  2  3   -14 154 28    20 153 open aim
21  1  1  3  2   -14 153 37    18 152 fold blink
28  0  2  4  1   -15 152 46    16 151 fold shut
''')
clip('ember-renew', 60, '''
 0  1  0 -1  3   -17 149 58    21 150 open soft
 6  2 -1 -4  6   -18 147 65    23 149 open soft
12  2 -2 -5  7   -18 146 58    24 148 open soft
18  1 -1 -3  6   -16 149 41    22 149 fold blink
26  0  1  3  2   -14 152 24    18 150 fold shut
35  0  2  6  0   -13 154 17    16 151 fold shut
44  1  1  3  1   -13 154 12    15 153 fold soft
52  1  0  0  2   -13 154 16    15 155 rest soft
''')
clip('ember-pursuit', 60, '''
 0  5  1  3  9   -17 148 64    26 146 point strike
 4  6  2  6 11   -19 149 74    28 147 point strike
10  7  3  7 12   -20 151 78    29 148 point call
17  6  3  6 10   -19 153 69    28 149 point call
25  5  2  4  6   -18 155 55    27 151 point aim
34  3  0  1  3   -16 155 40    23 152 point aim
43  1 -1 -2  1   -15 154 24    18 152 fold soft
52  1  0  0  2   -13 154 16    15 155 rest soft
''')

# Mist: a split fingertip cue for the back line. First summon ALSO intercepts.
clip('mist-cast_and_summon', 60, '''
 0  0 -1 -6  4   -17 151 45    24 139 wing call
 5  1 -2 -9  6   -18 149 54    25 136 wing call
11  1 -2 -9  7   -19 146 67    25 134 wing call
18  0 -1 -7  4   -20 144 82    24 136 wing aim
26 -1  0 -4  1   -19 144 78    23 138 wing aim
35  0  1 -1  0   -17 148 57    21 145 open aim
44  1  1  1  1   -15 152 35    18 150 fold soft
52  1  0  0  2   -13 154 16    15 155 rest soft
''')
clip('mist-hold', 35, '''
 0  1  0  0  2   -13 154 16    15 155 rest soft
 7  1  0 -1  2   -14 152 26    18 152 open soft
14  0 -1 -3  1   -16 150 43    21 148 open aim
21 -1 -1 -5  0   -18 148 61    22 144 wing aim
28 -2  0 -7 -1   -19 146 77    22 141 wing blink
''')
clip('mist-renew', 60, '''
 0 -2 -1 -7  1   -20 144 91    23 139 open shut
 6 -1 -2 -8  3   -20 142 98    24 137 open shut
12  0 -2 -7  5   -20 143 95    24 138 open shut
18  0 -1 -5  6   -19 145 88    23 140 open soft
26  1  0 -2  4   -18 148 72    21 145 open soft
35  2  1  2  2   -16 151 52    18 149 fold soft
44  2  1  3  1   -14 154 30    16 152 fold soft
52  1  0  0  2   -13 154 16    15 155 rest soft
''')
clip('mist-intercept', 60, '''
 0  3 -1 -7  7   -18 154 26    26 137 wing strike
 4  4 -2 -8  9   -19 155 34    27 135 wing strike
10  4 -1 -5  9   -20 154 45    28 138 wing call
17  4  0  1  7   -19 153 56    28 143 ward call
25  3  1  4  4   -18 151 58    26 148 ward aim
34  2  1  4  2   -16 151 46    23 150 ward aim
43  1  0  2  1   -14 153 30    19 152 fold soft
52  1  0  0  2   -13 154 16    15 155 rest soft
''')

# Stone: low pact seal and an emphatic downward hammer.
clip('stone-summon', 60, '''
 0  2  2  6  4   -16 151 63    20 158 seal call
 6  3  3  8  5   -17 149 74    21 160 seal call
12  4  4 10  6   -18 147 85    22 162 seal call
18  4  4  9  5   -17 147 81    22 163 seal aim
26  3  3  7  3   -16 149 69    21 161 seal aim
35  2  2  5  1   -15 152 52    19 159 seal soft
44  1  1  2  1   -14 154 32    17 157 rest soft
52  1  0  0  2   -13 154 16    15 155 rest soft
''')
clip('stone-hold', 35, '''
 0  1  0  0  2   -13 154 16    15 155 rest soft
 7  1  1  2  2   -14 155 22    16 156 rest aim
14  2  2  5  3   -15 156 29    18 157 seal aim
21  2  3  7  2   -16 155 37    18 159 seal blink
28  1  4  8  1   -16 154 45    17 160 seal shut
''')
clip('stone-renew', 60, '''
 0  2  4  9  3   -17 153 50    20 162 seal shut
 6  2  4 10  4   -18 153 56    21 163 seal shut
12  2  3  8  4   -18 152 59    21 161 open blink
18  2  2  5  3   -17 151 57    20 158 open soft
26  1  0  2  1   -16 150 48    19 154 open soft
35  0 -1 -1  0   -15 151 36    17 151 fold soft
44  1  0  1  1   -14 153 24    16 153 fold soft
52  1  0  0  2   -13 154 16    15 155 rest soft
''')
clip('stone-bash', 60, '''
 0  5  3  8  8   -19 145  91   24 157 fist strike
 4  6  4 10 10   -20 144  99   25 160 fist strike
10  6  5 12 11   -20 145 104   25 163 fist strike
17  5  4 10  8   -19 148  96   24 162 fist aim
25  4  3  7  5   -18 151  78   22 160 seal aim
34  3  2  4  3   -16 153  55   20 158 seal aim
43  2  1  2  1   -15 154  33   17 156 rest soft
52  1  0  0  2   -13 154  16   15 155 rest soft
''')

# Ward age continues independently during all other commands. A catch uses a
# separate, short accent sampled from the success signal; it never restarts Z.
clip('ward-cast', 108, '''
 0 -1  1 -2  0   -15 150 32    23 147 ward aim
 5 -2  2 -3 -1   -16 148 39    24 146 ward aim
11 -2  2 -3 -2   -17 147 46    24 145 ward aim
18 -1  2 -1  0   -17 148 51    23 146 ward aim
26  0  1  0  2   -16 149 48    22 147 ward aim
36  0  0  0  2   -16 149 44    22 146 ward aim
48  0  1  0  2   -16 150 41    22 147 ward blink
60  0  2  0  2   -16 151 40    22 148 ward aim
72  0  1  0  2   -16 150 43    22 147 ward aim
84  0  0  0  2   -16 149 45    22 146 ward aim
94  1  0  0  3   -15 151 36    20 149 open soft
101 1  0  0  2   -14 153 23    17 153 fold soft
''')
clip('guard-success', 24, '''
 0 -3  3 -4 -2   -17 152 47    21 148 ward shut
 4 -4  4 -5 -3   -18 153 54    20 149 ward shut
10 -3  3 -3 -1   -17 152 51    21 148 ward blink
17 -1  2 -1  1   -16 150 45    22 147 ward aim
''')
clip('guard-perfect', 30, '''
 0  2  1  2  6   -18 145 78    26 145 ward strike
 4  3  0  3  8   -19 143 88    27 144 ward strike
 9  3  0  2  7   -19 144 84    27 144 ward call
15  2  1  1  5   -18 146 70    25 145 ward aim
22  0  2  0  2   -17 148 54    23 146 ward aim
''')
