# Claude Test
import tkinter as tk
from tkinter import font as tkfont
import random

# ── Colors ────────────────────────────────────────────────────────────────────
BG                 = "#121212"
TEXT               = "#FFFFFF"
SUBTLE             = "#818384"
TILE_G             = "#538d4e"
TILE_Y             = "#b59f3b"
TILE_O             = "#c2692a"
TILE_B             = "#3a3a3c"
TILE_EMPTY         = "#121213"
TILE_BORDER        = "#3a3a3c"
TILE_BORDER_ACTIVE = "#999999"
KEY_DEFAULT        = "#818384"

SCORE_COLOR    = {"G": TILE_G, "Y": TILE_Y, "O": TILE_O, "B": TILE_B}
COLOR_PRIORITY = {TILE_G: 4, TILE_O: 3, TILE_Y: 2, TILE_B: 1, KEY_DEFAULT: 0}

TILE_SIZE = 58
GAP       = 5

KEYBOARD_ROWS = [
    list("qwertyuiop"),
    list("asdfghjkl"),
    ["ENTER"] + list("zxcvbnm") + ["⌫"],
]

LEGEND_ITEMS = [
    ("🟩", "Correct position"),
    ("🟨", "Wrong position"),
    ("🟧", "Wrong position — duplicate still hiding"),
    ("⬛", "Not in word"),
]

# ── App setup ─────────────────────────────────────────────────────────────────
app = tk.Tk()
app.title("Wordle")
app.configure(bg=BG)
app.geometry("600x800")
app.resizable(True, True)

words  = [w.strip().lower() for w in open("5-letter-words.txt") if len(w.strip()) == 5]
target = random.choice(words)
print(f"[DEBUG] target = {target}")

# ── Fonts ─────────────────────────────────────────────────────────────────────
title_font  = tkfont.Font(family="Helvetica Neue", size=26, weight="bold")
legend_font = tkfont.Font(family="Helvetica Neue", size=11)
tile_font   = tkfont.Font(family="Times",           size=26, weight="bold")
key_font    = tkfont.Font(family="Helvetica Neue", size=13, weight="bold")

# ── Header ────────────────────────────────────────────────────────────────────
tk.Label(app, text="WORDLE", font=title_font, bg=BG, fg=TEXT).pack(pady=(18, 4))
tk.Frame(app, bg="#3a3a3c", height=1).pack(fill="x", padx=20, pady=(4, 0))


# ── Author Title ────────────────────────────────────────────────────────────────────
tk.Label(app, text="Remixed by Mr. Di Tieri", font=legend_font, bg=BG, fg=TEXT).pack(pady=(18, 2))
tk.Frame(app, bg="#3a3a3c", height=.5).pack(fill="x", padx=20, pady=(2, 0))


# ── Legend ────────────────────────────────────────────────────────────────────
legend = tk.Frame(app, bg=BG)
legend.pack(pady=(10, 0))
for emoji, desc in LEGEND_ITEMS:
    row = tk.Frame(legend, bg=BG)
    row.pack(anchor="w", padx=24)
    tk.Label(row, text=f"{emoji}  {desc}", font=legend_font, bg=BG, fg=SUBTLE).pack(side="left")

# ── Grid ──────────────────────────────────────────────────────────────────────
grid_frame = tk.Frame(app, bg=BG)
grid_frame.pack(pady=16)

tiles, labels = [], []
for r in range(6):
    row_tiles, row_labels = [], []
    for c in range(5):
        f = tk.Frame(
            grid_frame, width=TILE_SIZE, height=TILE_SIZE,
            bg=TILE_EMPTY, highlightbackground=TILE_BORDER, highlightthickness=2,
        )
        f.grid(row=r, column=c, padx=GAP // 2, pady=GAP // 2)
        f.grid_propagate(False)
        lbl = tk.Label(f, text="", font=tile_font, bg=TILE_EMPTY, fg="#ffffff", anchor="center")
        lbl.place(relwidth=1, relheight=1)
        row_tiles.append(f)
        row_labels.append(lbl)
    tiles.append(row_tiles)
    labels.append(row_labels)

# ── Keyboard ──────────────────────────────────────────────────────────────────
kb_frame = tk.Frame(app, bg=BG)
kb_frame.pack(pady=(4, 12))
key_buttons, key_states = {}, {}

for row in KEYBOARD_ROWS:
    row_frame = tk.Frame(kb_frame, bg=BG)
    row_frame.pack(pady=3)
    for key in row:
        wide  = key in ("ENTER", "⌫")
        label = key if wide else key.upper()
        btn   = tk.Label(
            row_frame, text=label, font=key_font,
            bg=KEY_DEFAULT, fg="#ffffff", relief="flat",
            padx=14 if wide else 8, pady=8,
        )
        # Map on-screen key labels to the same strings handle_input expects
        sym = "BackSpace" if key == "⌫" else "Return" if key == "ENTER" else key
        btn.bind("<Button-1>", lambda e, s=sym: handle_input(s))
        btn.pack(side="left", padx=3)
        if not wide:
            key_buttons[key] = btn
            key_states[key]  = KEY_DEFAULT

# ── Game state ────────────────────────────────────────────────────────────────
current_row, current_col, current_letters = 0, 0, []
animating = False

# ── Helpers ───────────────────────────────────────────────────────────────────
def score_guess(guess: str, target: str) -> list[str]:
    result = ["B"] * 5
    pool   = list(target)

    for i in range(5):                      # Pass 1: greens
        if guess[i] == target[i]:
            result[i] = "G"
            pool[i]   = None

    for i in range(5):                      # Pass 2: yellows
        if result[i] == "B" and guess[i] in pool:
            result[i] = "Y"
            pool[pool.index(guess[i])] = None

    for i in range(5):                      # Pass 3: orange duplicate hint
        if result[i] == "Y" and target.count(guess[i]) > guess.count(guess[i]):
            result[i] = "O"

    return result


def set_tile(row: int, col: int, text: str, bg: str, border: str) -> None:
    tiles[row][col].config(bg=bg, highlightbackground=border)
    labels[row][col].config(text=text, bg=bg)


# ── Flip animation ────────────────────────────────────────────────────────────
FLIP_STEPS   = 7    # steps per half of the flip
FLIP_STEP_MS = 25   # ms per step → ~126 ms per half, ~252 ms total per tile
FLIP_STAGGER = 280  # ms delay between each tile in the row

def _animate_tile(row: int, col: int, color: str, on_done) -> None:
    """Shrink tile to nothing, swap color at midpoint, then grow back."""

    def shrink(step: int) -> None:
        h = max(2, int(TILE_SIZE * (FLIP_STEPS - step) / FLIP_STEPS))
        tiles[row][col].config(height=h)
        if step < FLIP_STEPS:
            app.after(FLIP_STEP_MS, lambda: shrink(step + 1))
        else:
            # Midpoint: apply the reveal color
            tiles[row][col].config(bg=color, highlightbackground=color, height=2)
            labels[row][col].config(bg=color)
            app.after(FLIP_STEP_MS, lambda: grow(1))

    def grow(step: int) -> None:
        h = max(2, int(TILE_SIZE * step / FLIP_STEPS))
        tiles[row][col].config(height=h)
        if step < FLIP_STEPS:
            app.after(FLIP_STEP_MS, lambda: grow(step + 1))
        else:
            tiles[row][col].config(height=TILE_SIZE)
            on_done()

    shrink(1)


def flip_row(row: int, score: list, on_complete) -> None:
    """Fire the flip animation on all 5 tiles, staggered, then call on_complete."""
    remaining = [5]  # mutable counter so the closure can decrement it

    def tile_done():
        remaining[0] -= 1
        if remaining[0] == 0:
            on_complete()

    for col in range(5):
        color = SCORE_COLOR[score[col]]
        app.after(col * FLIP_STAGGER, lambda c=col, clr=color: _animate_tile(row, c, clr, tile_done))


def handle_input(key: str) -> None:
    global current_row, current_col, current_letters, animating

    if key == "Return":
        if animating or len(current_letters) < 5:
            return
        guess = "".join(current_letters)
        if guess not in words:
            return

        score        = score_guess(guess, target)
        flip_at_row  = current_row  # capture before advancing

        # Advance state immediately so typing is blocked during animation
        animating       = True
        current_row    += 1
        current_col     = 0
        current_letters = []

        def on_flip_done():
            global animating
            animating = False

            # Update keyboard colors after tiles have revealed
            for i, letter in enumerate(guess):
                if letter in key_buttons:
                    new_color = SCORE_COLOR[score[i]]
                    if COLOR_PRIORITY[new_color] > COLOR_PRIORITY[key_states[letter]]:
                        key_buttons[letter].config(bg=new_color)
                        key_states[letter] = new_color

            if guess == target:
                print("You got it!")
            elif current_row == 6:
                print(f"Out of guesses! The word was: {target}")

        flip_row(flip_at_row, score, on_complete=on_flip_done)

    elif key == "BackSpace":
        if not animating and current_letters:
            current_col -= 1
            current_letters.pop()
            set_tile(current_row, current_col, "", TILE_EMPTY, TILE_BORDER)
            app.bell()

    elif len(key) == 1 and key.isalpha() and current_col < 5 and not animating:
        current_letters.append(key.lower())
        set_tile(current_row, current_col, key.upper(), TILE_EMPTY, TILE_BORDER_ACTIVE)
        current_col += 1


app.bind("<Key>", lambda e: handle_input(e.keysym))
app.mainloop()