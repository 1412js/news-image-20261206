#!/usr/bin/env python3
"""The Daily Globe - a one-page broadsheet front page, 1024x1024, drawn with Pillow."""

import math
import os
import textwrap

from PIL import Image, ImageDraw, ImageFont

W = H = 1024
MARGIN = 48
CONTENT_W = W - 2 * MARGIN

PAPER = (247, 242, 231)
INK = (20, 18, 14)
RED = (150, 30, 25)

SERIF_BLACK = "/usr/share/fonts/truetype/noto/NotoSerif-Black.ttf"
SERIF_BOLD = "/usr/share/fonts/truetype/noto/NotoSerif-Bold.ttf"
SERIF = "/usr/share/fonts/truetype/noto/NotoSerif-Regular.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SANS_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

OUT = "entry.png"


def fnt(path, size):
    return ImageFont.truetype(path, size)


def wrap_text(draw, text, font, max_width):
    """Word-wrap with textwrap, then verify every line with draw.textlength."""
    paragraphs = text.split("\n")
    all_lines = []
    for para in paragraphs:
        para = " ".join(para.split())
        if not para:
            continue
        lines = _wrap_paragraph(draw, para, font, max_width)
        all_lines.extend(lines)
    return all_lines


def _wrap_paragraph(draw, text, font, max_width):
    lo, hi, best = 1, len(text), None
    while lo <= hi:
        mid = (lo + hi) // 2
        lines = textwrap.wrap(
            text, width=mid, break_long_words=False, break_on_hyphens=False
        )
        if lines and max(draw.textlength(line, font=font) for line in lines) <= max_width:
            best, lo = lines, mid + 1
        else:
            hi = mid - 1
    if best is not None:
        return best
    # Single unbreakable word wider than the column: hard-break by character.
    lines, cur = [], ""
    for ch in text:
        if not cur or draw.textlength(cur + ch, font=font) <= max_width:
            cur += ch
        else:
            lines.append(cur)
            cur = ch
    if cur:
        lines.append(cur)
    return lines


def ink_metrics(font, text):
    x0, y0, x1, y1 = font.getbbox(text)
    return x0, y0, x1, y1


def draw_centered(draw, text, font, top, fill=INK, cx=W // 2):
    x0, y0, x1, y1 = ink_metrics(font, text)
    draw.text((cx - (x0 + x1) / 2.0, top - y0), text, font=font, fill=fill)


def draw_left(draw, text, font, x, top, fill=INK):
    x0, y0, _, _ = ink_metrics(font, text)
    draw.text((x - x0, top - y0), text, font=font, fill=fill)


def draw_right(draw, text, font, right, top, fill=INK):
    _, y0, x1, _ = ink_metrics(font, text)
    draw.text((right - x1, top - y0), text, font=font, fill=fill)


# --------------------------------------------------------------------------- #
# Layout helpers for the lower story columns
# --------------------------------------------------------------------------- #

def build_column(draw, stories, width, head_size, body_size):
    hf = fnt(SERIF_BOLD, head_size)
    bf = fnt(SANS, body_size)
    head_adv = max(head_size, int(round(head_size * 1.15)))
    body_adv = max(body_size + 2, int(round(body_size * 1.26)))
    items = []
    total = 0
    for head, body in stories:
        head_lines = wrap_text(draw, head, hf, width)
        body_lines = wrap_text(draw, body, bf, width)
        height = len(head_lines) * head_adv + 4 + len(body_lines) * body_adv
        items.append((head_lines, body_lines))
        total += height
    total += (len(stories) - 1) * 10
    return items, total, head_adv, body_adv, hf, bf


def column_content_height(items, head_adv, body_adv):
    """Height of a column's stories with no inter-story gaps."""
    return sum(len(h) * head_adv + 4 + len(b) * body_adv for h, b in items)


def draw_column(draw, items, x, top, head_adv, body_adv, hf, bf, gap):
    y = top
    for i, (head_lines, body_lines) in enumerate(items):
        for line in head_lines:
            draw.text((x, y), line, font=hf, fill=INK)
            y += head_adv
        y += 4
        for line in body_lines:
            draw.text((x, y), line, font=bf, fill=INK)
            y += body_adv
        if i < len(items) - 1:
            rule_y = y + gap // 2
            draw.line([(x, rule_y), (x + 120, rule_y)], fill=INK, width=1)
            y += gap
    return y


# --------------------------------------------------------------------------- #
# Illustration: dawn over the base
# --------------------------------------------------------------------------- #

def draw_scene(draw):
    px0, py0, px1, py1 = 48, 452, 976, 668
    draw.rectangle([px0, py0, px1, py1], outline=INK, width=2)

    left, right = px0 + 2, px1 - 2
    top, bottom = py0 + 2, py1 - 2
    horizon = 621

    # Dawn sky: warm grey-orange bands fading to a pale horizon.
    def sky_at(y):
        t = (y - top) / float(horizon - top)
        t = t ** 0.85
        return (int(200 + (235 - 200) * t), int(120 + (200 - 120) * t),
                int(80 + (150 - 80) * t))

    for y in range(top, horizon):
        draw.line([(left, y), (right, y)], fill=sky_at(y))

    # Full pale sun clear of the fence and the horizon, right of centre.
    sun_x, sun_y = 752, 534
    draw.ellipse([sun_x - 36, sun_y - 36, sun_x + 36, sun_y + 36], fill=(238, 203, 158))
    draw.ellipse([sun_x - 27, sun_y - 27, sun_x + 27, sun_y + 27], fill=(245, 221, 178))
    draw.ellipse([sun_x - 19, sun_y - 19, sun_x + 19, sun_y + 19], fill=(252, 238, 210))

    # Flat ground, slightly darker toward the bottom edge.
    ground_h = bottom - horizon
    for y in range(horizon, bottom + 1):
        t = (y - horizon) / float(max(1, ground_h))
        r = int(160 + (120 - 160) * t)
        g = int(128 + (95 - 128) * t)
        b = int(95 + (72 - 95) * t)
        draw.line([(left, y), (right, y)], fill=(r, g, b))
    draw.line([(left, horizon), (right, horizon)], fill=INK, width=2)

    # Flagpole and finial.
    pole_x = 194
    pole_top = 490
    draw.rectangle([pole_x - 2, pole_top, pole_x + 2, horizon], fill=INK)
    draw.ellipse([pole_x - 6, pole_top - 8, pole_x + 6, pole_top + 4], fill=INK)

    # Flag at half-staff: top edge sits at ~55% of the pole, waving to the right.
    flag_x0 = pole_x + 2
    flag_w = 74
    flag_h = 36
    flag_top = pole_top + int(round(0.55 * (horizon - pole_top)))
    steps = 16

    def wave(t):
        return 3.0 * math.sin(2 * math.pi * t) * (0.35 + 0.65 * t)

    top_edge = []
    bottom_edge = []
    for i in range(steps + 1):
        t = i / float(steps)
        fx = flag_x0 + flag_w * t
        top_edge.append((fx, flag_top + wave(t)))
        bottom_edge.append((fx, flag_top + flag_h + wave(t)))
    draw.polygon(top_edge + list(reversed(bottom_edge)), fill=INK)

    # Three thin stripes in the sky colour so the silhouette reads as a flag.
    for k in (1, 2, 3):
        sy = flag_top + flag_h * k / 4.0
        stripe = [
            (flag_x0 + flag_w * (i / float(steps)), sy + wave(i / float(steps)))
            for i in range(steps + 1)
        ]
        draw.line(stripe, fill=sky_at(int(sy)), width=3, joint="curve")

    # Base gate: two short posts with a small gabled guardhouse between them.
    draw.rectangle([290, 592, 300, horizon], fill=INK)
    draw.rectangle([456, 592, 466, horizon], fill=INK)
    draw.rectangle([316, 600, 440, horizon], fill=INK)
    draw.polygon([(306, 601), (378, 572), (450, 601)], fill=INK)

    # Fence line along the bottom right.
    fence_left, fence_right = 548, 946
    draw.rectangle([fence_left, 592, fence_right, 595], fill=INK)
    draw.rectangle([fence_left, 607, fence_right, 610], fill=INK)
    x = fence_left
    while x <= fence_right - 3:
        draw.rectangle([x, 583, x + 3, horizon], fill=INK)
        x += 26


# --------------------------------------------------------------------------- #
# Build the page
# --------------------------------------------------------------------------- #

def main():
    img = Image.new("RGB", (W, H), PAPER)
    draw = ImageDraw.Draw(img)

    # 1. Top rules
    draw.rectangle([MARGIN, 28, W - MARGIN, 30], fill=INK)
    draw.rectangle([MARGIN, 34, W - MARGIN, 39], fill=INK)

    # 2. Masthead
    mast_font = fnt(SERIF_BLACK, 96)
    draw_centered(draw, "The Daily Globe", mast_font, 44)

    # 3. Rule under masthead
    draw.rectangle([MARGIN, 158, W - MARGIN, 160], fill=INK)

    # 4. Dateline row
    left_font = fnt(SANS_BOLD, 15)
    date_font = fnt(SANS_BOLD, 30)
    draw_left(draw, "WORLD EDITION", left_font, MARGIN, 178)
    draw_right(draw, "ONE PAGE, ALL THE NEWS", left_font, W - MARGIN, 178)
    draw_centered(draw, "SUNDAY, 6 DECEMBER 2026", date_font, 176, fill=RED)
    draw.rectangle([MARGIN, 214, W - MARGIN, 219], fill=INK)

    # 5. Lead headline
    lead_font = fnt(SERIF_BLACK, 57)
    draw_centered(draw, "FORT HOOD GUNMAN HASAN", lead_font, 232)
    draw_centered(draw, "EXECUTED BY FIRING SQUAD", lead_font, 302)

    # 6. Lead deck
    deck_font = fnt(SERIF, 24)
    draw_centered(draw, "First U.S. military execution since 1961, carried out at the Texas base", deck_font, 380)
    draw_centered(draw, "where the former Army psychiatrist killed 13 people in 2009", deck_font, 412)

    # 7. Illustration and caption
    draw_scene(draw)
    cap_font = fnt(SANS, 17)
    draw_centered(
        draw,
        "Fort Hood, Texas \u2014 the flag at half-staff over the base where Hasan was put to death.",
        cap_font,
        676,
    )

    # 8. Story columns
    left_stories = [
        (
            "F-16 DOWN NEAR HORMUZ;\nPILOT SAVED BY DRONE BOAT",
            "The jet was lost near the strait and its pilot plucked from the sea by an "
            "unmanned boat. Trump says he is in great shape; Tehran claims friendly fire. "
            "The cause is disputed.",
        ),
        (
            "RUSSIA POUNDS UKRAINE\nFOR A FIFTH DAY",
            "Twelve people were killed across Ukraine as missiles and drones struck Kyiv "
            "again and targeted the Kaniv dam on the Dnipro.",
        ),
    ]
    right_stories = [
        (
            "TUNNEL FIRE KILLS 26 IN FUJIAN",
            "A truck blaze trapped a tour bus in smoke on the Shenhai Expressway. Five "
            "people have been held, and Beijing has ordered oversight of the inquiry.",
        ),
        (
            "REKO DIQ SIEGE ENDS IN PAKISTAN",
            "Eight hostages \u2014 an Australian and two South Africans among them \u2014 were "
            "killed at the Balochistan mine; all seven gunmen died as troops retook the camp.",
        ),
        (
            "WALTZ TO TAKE THE PODIUM",
            "The UN envoy is named White House press secretary from January 1. Trump "
            "doubts Putin will attend the Florida G20.",
        ),
    ]

    col_y = 716
    col_bottom = 948
    col_end = 945
    left_x, right_x, col_w = 48, 536, 440

    # Start at the requested 25/19 and step down only until both columns fit.
    chosen = None
    for body_size in range(19, 10, -1):
        for head_size in range(25, 16, -1):
            left = build_column(draw, left_stories, col_w, head_size, body_size)
            right = build_column(draw, right_stories, col_w, head_size, body_size)
            if max(left[1], right[1]) <= col_bottom - col_y:
                chosen = (head_size, body_size, left, right)
                break
        if chosen:
            break

    if chosen is None:
        raise RuntimeError("Story columns do not fit above the footer rule.")

    head_size, body_size, left, right = chosen

    # Spread each column's spare room into its inter-story gaps so both end
    # just above the footer rule, without touching the chosen font sizes.
    def gap_for(col):
        if len(col[0]) < 2:
            return 0
        content = column_content_height(col[0], col[2], col[3])
        return max(10, (col_end - col_y - content) // (len(col[0]) - 1))

    left_gap, right_gap = gap_for(left), gap_for(right)

    # Safety: nothing may touch the footer rule.
    for col, gap in ((left, left_gap), (right, right_gap)):
        end = (col_y + column_content_height(col[0], col[2], col[3])
               + (len(col[0]) - 1) * gap)
        assert end <= col_bottom

    draw_column(draw, left[0], left_x, col_y, left[2], left[3], left[4], left[5], left_gap)
    draw_column(draw, right[0], right_x, col_y, right[2], right[3], right[4], right[5], right_gap)
    draw.line([(512, col_y), (512, col_bottom)], fill=INK, width=1)

    # 9. Footer
    draw.rectangle([MARGIN, 962, W - MARGIN, 963], fill=INK)
    foot_font = fnt(SANS, 16)
    draw_centered(
        draw,
        "The Daily Globe \u2014 Sunday, 6 December 2026 \u2014 The day's world news on one page",
        foot_font,
        974,
    )

    img.save(OUT, "PNG", optimize=True)
    print("Saved %s (%d bytes)" % (OUT, os.path.getsize(OUT)))


if __name__ == "__main__":
    main()
