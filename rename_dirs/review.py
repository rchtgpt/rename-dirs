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
            colors = (81, 121, 245, 215) if curses.COLORS >= 256 else (6, 2, 7, 3)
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
    blue, green, muted, amber = palette()
    bold = curses.A_BOLD
    total = len(rows)
    selected = set(range(total))
    cursor = top = 0
    confirming = False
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
        put(0, 2, "◆  RENAME DIRS", blue | bold)
        counter = f"{cursor+1} / {total}"
        put(0, w - len(counter) - 2, counter, muted)
        put(1, 2, f"{count} selected", green | bold)
        put(1, 20, f"{total-count} skipped", amber if count != total else muted)
        split = (w + 6) // 2
        put(3, 8, "CURRENT", muted | bold)
        put(3, split + 2, "PROPOSED", muted | bold)
        for i in range(top, min(total, top + page)):
            src, dst, _ = rows[i]
            y = 4 + i - top
            focus = bold if i == cursor else 0
            active = i in selected
            if focus:
                put(y, 1, "❯", blue | bold)
            put(y, 3, "[✓]" if active else "[ ]", green if active else muted)
            put(y, 8, src.name, focus | (0 if active else muted), split - 10)
            put(y, split - 1, "→", blue if active else muted)
            put(y, split + 2, dst.name, focus | (green if active else muted))
        src, dst, _ = rows[cursor]
        put(h-6, 2, "─" * (w-4), muted)
        put(h-5, 2, str(src.parent), blue)
        put(h-4, 2, src.name, bold)
        put(h-3, 2, "→ " + dst.name, green if cursor in selected else muted)
        if confirming:
            put(h-2, 2, f"Rename {count} of {total} files? Links may break.", amber | bold)
            put(h-1, 2, "y  Confirm    n  Back    q  Cancel", bold)
        else:
            put(h-2, 2, "↑↓ Move   Space Toggle   a All   n None", bold)
            action = "Approve all" if count == total else f"Approve {count}"
            put(h-1, 2, f"Enter {action}   q Cancel" if count else "Select files to continue   q Cancel", blue | bold)
        key = screen.getch()
        if key == ord("q"):
            return []
        if confirming:
            if key == ord("y"):
                return [row for i, row in enumerate(rows) if i in selected]
            if key in (27, ord("n")):
                confirming = False
            continue
        if key == 27:
            return []
        if key in (10, 13, curses.KEY_ENTER) and selected:
            confirming = True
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
