"""What's being drawn right now: render_gif sets it for each frame, and the mascot, the weather and the
scenes read it, so one thunderclap lights the sky, startles the mascot and stops its z's on the same frame."""


class _Drawing:
    index = 0           # the frame being drawn
    length = 1          # how many frames this GIF has
    flash = None        # the frame of this GIF's thunderclap (None: no lightning this time)
    loop_ms = 0         # how long the last GIF rendered loops, in ms (the updater needs it for hand-overs)
    head = None         # (centre x, top y) of the main mascot's head in this frame, once it's drawn (the UFO's aim)


drawing = _Drawing()
