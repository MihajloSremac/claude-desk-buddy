"""Your dogs: stocky little Staffies in three coats, keeping the mascot company (buddy/moments.py says when)."""

EYE_C, NOSE_C = (28, 26, 26), (48, 46, 50)
WHITE = (236, 233, 226)
COATS = {   # main colour, a darker shade (far legs, ears), and where the white goes
    "blue": {"c": (122, 130, 142), "dk": (92, 98, 110), "white": ("blaze", "chest", "socks")},     # grey-blue
    "pied": {"c": WHITE, "dk": (196, 194, 188), "patch": (122, 130, 142), "white": ()},          # white, grey-blue patches
    "red":  {"c": (198, 116, 64), "dk": (152, 84, 44), "white": ("blaze", "chest", "socks", "muzzle")},
}


def draw_dog(d, x, ground, coat="blue", pose="stand", facing=1, step=0, wag=0, breathe=0, eyes="open", u=2):
    """A Staffy, in blocks of u px. x: its left edge; ground: where its paws rest. pose: stand / trot / sit /
    curl (asleep, lying down). facing 1 = right. step: trot phase; wag: tail phase; breathe: 0/1 (curl)."""
    k = COATS.get(coat, COATS["blue"])
    c, dk, white = k["c"], k["dk"], k["white"]
    patch = k.get("patch")
    span = 21

    def r(cx, cy, w, h, col):                       # cx, cy in units from the left / from the ground (up)
        if facing < 0:
            cx = span - cx - w
        d.rectangle([x + cx * u, ground - (cy + h) * u, x + (cx + w) * u - 1, ground - cy * u - 1], fill=col)

    def head(hx, hy, asleep=False):
        """Broad skull, short blocky muzzle, big cheeks, small folded ears; (hx, hy) its back-bottom corner."""
        r(hx, hy - 1, 4, 1, c)                                       # the big cheeks
        r(hx, hy, 5, 4, c)                                           # skull: wide, not tall
        r(hx + 4, hy, 2, 2, c)                                       # short muzzle
        r(hx + 5, hy + 1, 1, 1, NOSE_C)                              # nose
        if patch:                                                    # pied: a patch over the eye and ear
            r(hx, hy + 1, 3, 3, patch)
        if "muzzle" in white:
            r(hx + 4, hy, 2, 1, WHITE)
        if "blaze" in white or patch:                                # the white stripe up the face
            r(hx + 4, hy + 2, 1, 2, WHITE)
        if asleep:
            r(hx + 2, hy + 2, 2, 1, EYE_C)                           # eyes shut
        else:
            r(hx + 3, hy + 2, 1, 1, EYE_C)
        ear = patch or dk                                            # rose ears: folded back along the skull
        r(hx, hy + 4, 2, 1, ear)
        r(hx + 1, hy + 3, 1, 1, ear)

    def tail(tx, ty):                                                # thin, carried low
        if wag % 2:
            r(tx, ty, 2, 1, c); r(tx - 1, ty + 1, 1, 1, c)
        else:
            r(tx, ty, 2, 1, c); r(tx - 1, ty - 1, 1, 1, c)

    if pose in ("stand", "trot"):
        lift = 1 if pose == "trot" and step % 2 else 0               # a little bounce in its trot
        for lx, far in ((6, True), (12, True), (3, False), (14, False)):
            up = 1 if pose == "trot" and (lx in (3, 12)) == bool(step % 2) else 0
            w = 1 if far else 2
            r(lx, up, w, 4 + lift - up, dk if far else c)
            if "socks" in white:
                r(lx, up, w, 1, WHITE)
        r(3, 4 + lift, 13, 4, c)                                     # body: short and solid
        r(11, 3 + lift, 6, 2, c)                                     # the deep chest
        if "chest" in white:
            r(15, 3 + lift, 2, 5, WHITE)
        if patch:
            r(6, 6 + lift, 4, 2, patch); r(3, 5 + lift, 2, 3, patch)  # patches on the back and the rump
        r(13, 6 + lift, 4, 3, c)                                     # thick neck
        head(15, 7 + lift)
        tail(1, 6 + lift)
    elif pose == "sit":
        r(3, 0, 7, 5, c)                                             # haunches
        r(3, 0, 3, 1, dk)                                            # a back paw tucked in front
        r(9, 1, 6, 7, c)                                             # chest, sitting up
        if patch:
            r(4, 2, 3, 3, patch)
        r(13, 0, 2, 3, c); r(11, 0, 1, 2, dk)                        # front legs
        if "chest" in white:
            r(13, 2, 2, 5, WHITE)
        if "socks" in white:
            r(13, 0, 2, 1, WHITE)
        head(12, 8)
        tail(1, 1 if not wag % 2 else 0)
    else:                                                            # curl: lying down asleep, chin up on its paws
        r(2, 0, 11, 4, c)                                            # body
        r(2, 0, 4, 5, c)                                             # the haunch
        if breathe:
            r(6, 4, 6, 1, c)                                         # the ribs rise as it breathes
        if patch:
            r(6, 1, 4, 3, patch)
        r(1, 0, 2, 1, dk)                                            # its tail, tucked round
        if wag % 2:
            r(0, 1, 1, 1, c)                                         # ...the tip thumping
        r(12, 0, 7, 1, WHITE if "socks" in white else dk)            # front paws, stretched out
        r(12, 1, 2, 2, c)                                            # chest
        if "chest" in white:
            r(12, 1, 2, 2, WHITE)
        head(13, 2, asleep=True)
