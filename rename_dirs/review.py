"""Pick a batch in memory. No filesystem operations occur in this screen."""
import curses
import os
import unicodedata


def width(char):
    if unicodedata.combining(char):
        return 0
    return 2 if unicodedata.east_asian_width(char) in "WF" else 1


def clip(text, limit):
    text = "".join(c if c.isprintable() else "?" for c in text)
    if sum(map(width, text)) <= limit:
        return text
    left, right = [], []
    for chars, out, budget in ((text, left, limit // 2),
                               (reversed(text), right, (limit - 1) // 2)):
        for char in chars:
            budget -= width(char)
            if budget < 0:
                break
            out.append(char)
    return "".join(left) + "…" + "".join(reversed(right))


def palette():
    bold = curses.A_BOLD
    if curses.has_colors() and "NO_COLOR" not in os.environ:
        try:
            curses.use_default_colors()
            colors = (147, 115, 246, 216) if curses.COLORS >= 256 else (6, 2, 7, 3)
            for i, color in enumerate(colors, 1):
                curses.init_pair(i, color, -1)
            return tuple(curses.color_pair(i) for i in range(1, 5))
        except curses.error:
            pass
    return bold, bold, curses.A_DIM, bold


def choose(screen, rows):
    try:
        curses.curs_set(0)
    except curses.error:
        pass
    if not rows:
        return []
    blue, green, muted, amber = palette()
    bold = curses.A_BOLD
    total = len(rows)
    selected = set(range(total))
    cursor = top = 0
    confirming = help_open = False
    while True:
        h, w = screen.getmaxyx()
        screen.erase()

        def put(y, x, text, attr=0, limit=None):
            size = min(w - x - 1, limit or w)
            if size > 0 and y < h:
                try:
                    screen.addstr(y, x, clip(text, size), attr)
                except curses.error:  # Window resized during painting
                    pass

        if h < 12 or w < 48:
            put(0, 0, "Resize to 48 × 12 or press q to quit", amber)
            if screen.getch() in (27, ord("q")):
                return []
            continue
        page = h - 10
        top = max(0, min(max(top, cursor - page + 1), cursor, max(0, total - page)))
        count = len(selected)
        counter = f"{count} of {total} selected"
        put(0, 2, "◇  rename-dirs", blue | bold)
        put(0, w - len(counter) - 2, counter, green if count else muted)
        split = (w + 5) // 2
        put(2, 7, "Current name", muted)
        put(2, split + 2, "New name", muted)
        rule = "─" * (w - 4)
        put(3, 2, rule, muted)
        for i in range(top, min(total, top + page)):
            src, dst, _ = rows[i]
            y = 4 + i - top
            active = i in selected
            focus = i == cursor
            if focus:
                put(y, 1, "›", blue | bold)
            put(y, 3, "[✓]" if active else "[ ]", green if active else muted)
            weight = bold if focus else 0
            put(y, 7, src.name, weight | (0 if active else muted), split - 9)
            put(y, split - 1, "→" if active else "·", blue if active else muted)
            put(y, split + 2, dst.name, weight | (green if active else muted), w - split - 4)

        src, dst, _ = rows[cursor]
        position = f"{cursor + 1}/{total}"
        put(h-6, 2, rule, muted)
        put(h-5, 2, str(src.parent), muted, w - len(position) - 6)
        put(h-5, w - len(position) - 2, position, muted)
        put(h-4, 2, src.name, bold)
        put(h-3, 2, "→ " + dst.name if cursor in selected else "Keep original name",
            green if cursor in selected else muted)
        action = "Enter  Review" if count else "Select files"
        put(h-1, 2, action, blue | bold)
        hints = "↑↓ Move   Space Toggle   a All   n None   ? Help   q Quit"
        if w < len(hints) + 22:
            hints = "↑↓ Move   Space Toggle   ? Help" if w >= 54 else "Space Toggle   ? Help"
        put(h-1, w - len(hints) - 2, hints)

        if confirming or help_open:
            screen.erase()
            box_width = min(56, w - 4)
            left, start = (w - box_width) // 2, (h - 10) // 2
            middle = left + box_width // 2
            edge = "─" * (box_width - 2)
            put(start, left, "╭" + edge + "╮", blue)
            for line in range(1, 9):
                put(start + line, left, "│", blue)
                put(start + line, left + box_width - 1, "│", blue)
            put(start + 9, left, "╰" + edge + "╯", blue)
            if help_open:
                put(start + 1, left + 3, "Keyboard shortcuts", blue | bold)
                for line, (label, keys) in enumerate((
                        ("Move", "↑ ↓   or   k j"), ("First / last", "g / G"),
                        ("Skip / restore", "Space"), ("All / none", "a / n"),
                        ("Review", "Enter"), ("Close help", "?  or  Esc")), 3):
                    put(start + line, left + 3, label)
                    put(start + line, left + 24, keys, blue)
            else:
                title = f"Rename {count} of {total} files?" if total > 1 else "Rename this file?"
                put(start + 2, middle - len(title) // 2, title, bold)
                put(start + 4, middle - 16, "Links may break. No undo history.", amber)
                highlight = curses.A_REVERSE | bold
                put(start + 6, middle - 14, "  Go Back  ", blue if approve else blue | highlight)
                put(start + 6, middle + 3, "  Confirm  ", green | highlight if approve else green)
                put(start + 8, middle - 18, "← → Choose   Enter Select   Esc Back", muted)
        key = screen.getch()
        enter = key in (10, 13, curses.KEY_ENTER)
        if key == ord("q"):
            return []
        if help_open:
            if key in (27, ord("?")) or enter:
                help_open = False
            continue
        if not confirming and key == ord("?"):
            help_open = True
            continue
        if confirming:
            if key == ord("y") or (enter and approve):
                return [row for i, row in enumerate(rows) if i in selected]
            if enter or key in (27, ord("n")):
                confirming = False
            elif key in (curses.KEY_LEFT, curses.KEY_UP):
                approve = False
            elif key in (curses.KEY_RIGHT, curses.KEY_DOWN):
                approve = True
            elif key in (9, curses.KEY_BTAB):
                approve = not approve
            continue
        if key == 27:
            return []
        if enter and selected:
            confirming = True
            approve = False
        elif key == ord(" "):
            selected.symmetric_difference_update([cursor])
        elif key == ord("a"):
            selected = set(range(total))
        elif key == ord("n"):
            selected.clear()
        else:
            moves = {curses.KEY_UP: -1, curses.KEY_DOWN: 1, ord("j"): 1, ord("k"): -1,
                     curses.KEY_NPAGE: page, curses.KEY_PPAGE: -page,
                     curses.KEY_HOME: -total, curses.KEY_END: total,
                     ord("g"): -total, ord("G"): total}
            cursor = max(0, min(total - 1, cursor + moves.get(key, 0)))


def pick(rows):
    return curses.wrapper(choose, rows)
