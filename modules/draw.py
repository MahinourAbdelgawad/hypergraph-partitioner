import math

RADIUS = 14
SPACING = 70
MARGIN = 60
GAP = 100
TOP = 110
PAD = 40

COLORS = ["#2b6cb0", "#dd6b20"]
FILLS = ["#ebf4ff", "#fff4ec"]


def draw_svg(netlist, side):
    positions = layout_cells(netlist, side)
    n = len(netlist.cell_names)

    sizes = [0, 0]
    for c in range(n):
        sizes[side[c]] += 1

    cut_flags = []
    for cells in netlist.net_cells:
        cut_flags.append(len(set(side[c] for c in cells)) == 2)
    cut = sum(cut_flags)

    max_x = max([p[0] for p in positions.values()] + [MARGIN])
    max_y = max([p[1] for p in positions.values()] + [TOP])
    empty_nets = [k for k, cells in enumerate(netlist.net_cells) if not cells]
    empty_rows = (len(empty_nets) + 7) // 8

    width = max_x + MARGIN + PAD
    if empty_nets:
        width = max(width, MARGIN + 8 * 80)
    height = max_y + PAD + 100 + 16 * empty_rows

    out = []
    out.append('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
               'viewBox="0 0 %d %d" font-family="sans-serif">' % (width, height, width, height))
    
    title = "FM partition: cut=%d, PART0=%d cells, PART1=%d cells" % (cut, sizes[0], sizes[1])
    out.append('<title>%s</title>' % title)
    out.append('<rect width="100%" height="100%" fill="white"/>')
    out.append('<text x="%d" y="35" font-size="20" font-weight="bold">%s</text>'
               % (MARGIN, title))

    # side regions
    for s in (0, 1):
        pts = [positions[c] for c in range(n) if side[c] == s]
        if not pts:
            continue
        x0 = min(p[0] for p in pts) - RADIUS - PAD
        x1 = max(p[0] for p in pts) + RADIUS + PAD
        y0 = min(p[1] for p in pts) - RADIUS - PAD
        y1 = max(p[1] for p in pts) + RADIUS + PAD
        out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="12" '
                   'fill="%s" stroke="%s" stroke-width="1.5"/>'
                   % (x0, y0, x1 - x0, y1 - y0, FILLS[s], COLORS[s]))
        out.append('<text x="%.1f" y="%.1f" font-size="14" font-weight="bold" fill="%s">'
                   'PART%d (%d cells)</text>' % (x0 + 10, y0 + 20, COLORS[s], s, sizes[s]))

    # nets as stars: uncut first, cut on top
    centers = []
    for cells in netlist.net_cells:
        centers.append(net_center([positions[c] for c in cells]) if cells else None)

    for want_cut in (False, True):
        for k, cells in enumerate(netlist.net_cells):
            if not cells or cut_flags[k] != want_cut:
                continue
            cx, cy = centers[k]
            color = "#e53e3e" if want_cut else "#a0aec0"
            w = 2.2 if want_cut else 1
            for c in cells:
                x, y = positions[c]
                out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" '
                           'stroke="%s" stroke-width="%s"/>' % (cx, cy, x, y, color, w))
            out.append('<circle cx="%.1f" cy="%.1f" r="3" fill="%s"/>' % (cx, cy, color))
            out.append('<text x="%.1f" y="%.1f" font-size="9" fill="%s">%s</text>'
                       % (cx + 4, cy - 4, color, esc(netlist.net_names[k])))

    # cells
    for c in range(n):
        x, y = positions[c]
        out.append('<circle cx="%.1f" cy="%.1f" r="%d" fill="white" stroke="%s" stroke-width="2"/>'
                   % (x, y, RADIUS, COLORS[side[c]]))
        out.append('<text x="%.1f" y="%.1f" font-size="11" font-weight="bold" '
                   'text-anchor="middle" dominant-baseline="central">%s</text>'
                   % (x, y, esc(netlist.cell_names[c])))

    # nets with no cells have no star, so list their names in a row above the legend
    for i, k in enumerate(empty_nets):
        out.append('<text x="%d" y="%d" font-size="9" fill="#a0aec0">%s</text>'
                   % (MARGIN + 80 * (i % 8), height - 70 - 16 * (empty_rows - 1 - i // 8),
                      esc(netlist.net_names[k])))

    # legend
    ly = height - 45
    out.append('<text x="%d" y="%d" font-size="12" font-weight="bold">Legend</text>' % (MARGIN, ly))
    out.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#e53e3e" stroke-width="2.2"/>'
               % (MARGIN + 70, ly - 4, MARGIN + 100, ly - 4))
    out.append('<text x="%d" y="%d" font-size="12">cut net</text>' % (MARGIN + 106, ly))
    out.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#a0aec0" stroke-width="1"/>'
               % (MARGIN + 180, ly - 4, MARGIN + 210, ly - 4))
    out.append('<text x="%d" y="%d" font-size="12">uncut net</text>' % (MARGIN + 216, ly))
    out.append('<circle cx="%d" cy="%d" r="5" fill="white" stroke="%s" stroke-width="2"/>'
               % (MARGIN + 310, ly - 4, COLORS[0]))
    out.append('<text x="%d" y="%d" font-size="12">PART0 cell</text>' % (MARGIN + 320, ly))
    out.append('<circle cx="%d" cy="%d" r="5" fill="white" stroke="%s" stroke-width="2"/>'
               % (MARGIN + 410, ly - 4, COLORS[1]))
    out.append('<text x="%d" y="%d" font-size="12">PART1 cell</text>' % (MARGIN + 420, ly))
    out.append('<circle cx="%d" cy="%d" r="3" fill="#718096"/>' % (MARGIN + 510, ly - 4))
    out.append('<text x="%d" y="%d" font-size="12">net centre</text>' % (MARGIN + 518, ly))

    out.append('</svg>')
    return "\n".join(out) + "\n"


def layout_cells(netlist, side):
    groups = [[], []]
    for c in range(len(netlist.cell_names)):
        groups[side[c]].append(c)

    positions = {}
    x_start = MARGIN
    for s in (0, 1):
        cells = groups[s]
        cols = max(1, math.ceil(math.sqrt(len(cells))))
        for i, c in enumerate(cells):
            row, col = divmod(i, cols)
            positions[c] = (x_start + col * SPACING, TOP + row * SPACING)
        x_start += cols * SPACING + GAP
    return positions


def net_center(points):
    n = len(points)
    return (sum(p[0] for p in points) / n, sum(p[1] for p in points) / n)


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
