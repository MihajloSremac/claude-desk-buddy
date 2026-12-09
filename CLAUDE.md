# Claude desk buddy — notes for Claude

This repo drives a GeekMagic SmallTV-Ultra desk screen (stock firmware, Wi-Fi only, no USB data) that
shows Claude Code activity and usage limits. `README.md` explains it for humans.

## When the user asks to "set this up" / install it

1. First ask whether the screen should also start when they log in (so the napping clock and weather show
   before they open Claude Code). Then run the installer with the Python they have, adding `--autostart` or
   `--no-autostart`: `python3 install.py --autostart` (Windows: `py install.py …`, or `python install.py …`).
   Run without a terminal it can't ask, so without a flag it leaves autostart as it was. Show them what
   it printed. It edits `~/.claude/settings.json` (hooks + status line, with a timestamped backup) and is
   safe to re-run.
2. If Pillow is missing and pip can't install it (e.g. "externally-managed-environment" on
   Debian/Ubuntu), install the distro package (`sudo apt install python3-pil`) — ask before using sudo —
   then run the installer again.
3. If it reports **"no screen found"**: ask the user for the IP address shown on the screen (top right corner, every few seconds) and run
   `python3 claude_screen.py set-ip <ip>`. If the screen shows a `GIFTV` hotspot instead, it isn't on
   their Wi-Fi yet — walk them through step 1 of the README (do it from a phone, not this computer,
   or this computer loses internet).
4. Tell them to start a new Claude Code session; the updater starts by itself. Confirm with
   `python3 claude_screen.py status` and the log it names.

Don't add systemd units, scheduled tasks or startup entries yourself: the `SessionStart` hook starts the updater.
Starting at login is an opt-in the user turns on with `claude_screen.py autostart on` (Windows Run key,
macOS LaunchAgent, Linux XDG autostart); `autostart off` and `install.py --uninstall` remove it.

## Troubleshooting

- `python3 claude_screen.py status` — is the updater running, which IP, log path.
- Log: `~/.cache/claude-screen/daemon.log`. "screen not on this network" = wrong network or guest Wi-Fi.
- Screen stuck on an old picture: `off` then `on`.
- Two computers on one network: the one with the most recent Claude activity owns the screen (by design).

## Working on the code

### Map

`claude_screen.py` is only the entry point (hooks, the status line, the updater and login autostart run it); the
code is the `buddy/` package. Data flows one way:

```
Claude Code ─ hook ──────▶ hooks.py ──▶ sessions/*.json ─┐
            ─ status line ▶ statusline.py ▶ status.json ──┤
weather.py (Open-Meteo) ──────────────────────────────────┤
outside.py (music playing, games running) ─ eggs/ ────────┤
                                                          ▼
              daemon.py (one updater per computer): view.py build_view() → a view (a plain dict)
                       → render/gif.py render_gif(view) → device.py uploads the GIF to the screen
```

| module | what's in it |
|---|---|
| `config.py` | paths, settings file, palette (`BG`, `ORANGE`...), `mix`, `log`, `shorten` |
| `hooks.py` | what each hook event means (`hook()`, `describe_tool`, reactions, the done summary) |
| `view.py` | `build_view()`: sessions + limits + weather + music/games → the view; `apply_outside()`, `occasion()` (hats) |
| `weather.py` | `weather()` fetch and cache, `sky_for()` → `view["sky"]`, `busy_sky()` |
| `outside.py` | `outside()`: polls media controls (`_media_windows` winrt / `_media_linux` playerctl) and `running_game()` |
| `ci.py` | after a push: `watch_push` (hook, no network) → `ci_status` (updater, polls GitHub via `gh` or HTTPS) |
| `uncommitted.py` | work not on the remote (unpushed commits, uncommitted files) in the session's `cwd` → `view["pile"]` |
| `moments.py` | now and then, from the clock alone: `rare_moment` (bird/ufo/star), `dog_visit`, `break_due`, `season`, `christmas`, `new_year`, `easter` |
| `eggs/` | one file per easter egg + `base.py` (the `Egg` hooks) + `__init__.py` (the registry, `egg_for_music`...) |
| `render/canvas.py` | geometry (`S`, `GROUND`, `SCENE_Y`), `pixel_sprite`, `spark`, `draw_shadow` |
| `render/mascot.py` | `draw_mascot()`, `HATS`, `Outfit` / `OUTFITS`, props (`PROPS`, `prop_rows`, `draw_prop`) |
| `render/header.py` | `render_base()`: header, limit bars, now-playing card, big clock |
| `render/scenes.py` | one function per state (`working`, `napping`...) taking a `Stage`; `SCENES`; `scene_frames()` |
| `render/scenery.py` | shared scene pieces: walls, hourglass, calendar, bug, confetti, `walk_plan`, `hop_squish` |
| `render/sky.py` | `weather_layer()` (rain, snow, fog, puddles, lightning), umbrella, frosty breath, `SCARE` |
| `render/moments.py`, `render/dogs.py` | the bird (`bird_on_head`), UFO, shooting star, `season_layer()`; `draw_dog()` in three coats |
| `render/frame.py` | `drawing`: the frame being drawn and this GIF's thunderclap, shared while a GIF renders |
| `render/gif.py` | `render_gif()`: header + scene + weather per frame, the address in the header, hand-over rotation |
| `daemon.py`, `process.py`, `device.py` | the updater loop; starting/stopping it; the screen's HTTP API |
| `goodbye.py` | `watch(away, back)`: shutdown / log off / sleep (a hidden window on Windows, SIGTERM elsewhere) |
| `autostart.py`, `cli.py` | login autostart; the command line and `preview` |

State that lives between updates (all inside the updater process): `outside._outside` (polling), `yakuza._ROT`
(scene rotation), `view._EGG_LOG`, `header._art` (cover cache), `fonts._fonts`, `view._stats_cache`. On disk:
`recap.json` (the evening recap, once a day; on Fridays the week's, `week_numbers`), `ci.json` (the push being followed), `streak.json` (continuous work: tiredness and the break nudge).

### Adding an easter egg

Copy `buddy/eggs/metro.py` (a game) or `kino.py` (music only), then:
1. Set `key`, `name`, `line` and the triggers: `music` (artist + title), `programs` (running program names,
   lowercase, matched from the start), `titles` (window titles; they must start with the game's name), and
   `game_names`. A game beats music, so a false game match blocks every music egg: test lookalikes.
2. Give it an `Outfit` (`OUTFITS[key] = ...`; hooks `body` / `arms` / `face` / `finish`, colours `jacket`,
   `sleeves`, `trousers`, `shoes`) and any hats (`HATS.update(...)`); `dress()` puts them on.
3. Write `idle(st)` (its scene; `st.mascot`, `st.base_y`...) and, for while Claude works, `backdrop` /
   `overlay` / `behind` (things on its back). Several scenes: `scene()` picks `view["eggscene"]` (see yakuza.py).
4. List it in `ALL` in `buddy/eggs/__init__.py` (order = priority), add detection cases to
   `tests/test_detection.py`, a demo in `tools/make_docs.py`, and a section in the README's Easter eggs.
Nothing outside `buddy/eggs/` names a game (a test checks). Homages in the mascot's style, never copied game art.
Napping in an egg scene, the clock and weather go to the header (`view["corner"]`); an egg whose `outdoor(view)`
says so keeps `view["sky"]`, and `render_gif` draws the weather over its scene (`over=True`: no stars, the flash
lights the scene up, no umbrella); `own_sky(sky)` can swap the weather for its own (Kino: snow). An outfit replaces the headphones. Preview: `preview idle egg=metro`, `preview idle music="Song|Artist"`, `preview idle egg=yakuza eggscene=beach`.

### Checking your work

- `python3 -m unittest discover -s tests` (about 5 s): every module imports, every egg is complete, detection
  (including the lookalikes that must stay off), a whole hook session in a sandbox, the status line, `log()`
  with non-Latin titles, and every state/egg/scene rendering. Run it before committing.
- CI (`.github/workflows/tests.yml`) runs them on Windows, Linux and macOS, Python 3.8 and 3.13: expected paths and
  platform behaviour must hold on all of them. A local Windows run doesn't show that: after pushing, check
  `gh run watch`.
- Refactors: `python3 tools/render_check.py save` before, `check` after each step: 524 views must render to
  the same bytes. (`make_docs.py` also reproduces the README images byte for byte when nothing changed.)
- **After any change to how something looks or behaves on screen, update the README images with it.**
  1. Regenerate them: `python3 tools/make_docs.py` re-records every GIF in `docs/` from the real renderer.
  2. Work out which README images the change could show up in, by context, not just by name: a scarf change
     touches every cold-weather image (snow, freezing rain, "It's snowing!", "Below zero"); a napping change
     touches every napping one (weather, limits, music); a mascot/outfit change touches everything it wears.
  3. Look at each of those, at the frames where the change happens (a yawn is half a second of a loop:
     find those frames), and check it reads right. Regenerated is not the same as checked.
  4. If the change isn't visible in any image (it happens too briefly, or no demo shows it), adjust or add a
     demo in `tools/make_docs.py` and the README gallery so it is. Then fix captions and text to match.
  5. Commit the images with the change. GitHub caches README images for a few minutes: a stale picture
     right after a push is the cache (Ctrl+F5), not a missing update.
- Previews: `python3 claude_screen.py preview <state>[:prop]` (states: working, thinking, needs_you, done, idle,
  party, passed, comeback, bug, tableflip, compacting, fresh, limited, stretch, friday, recap; moments:
  `moment=bird|ufo|star dog=blue|pied|red season=autumn|spring|fireflies`; props: pencil, terminal, magnifier, globe,
  wrench, buddy, coffee), then look at `preview_sheet.png`. `key=value` args override the view, e.g.
  `preview working hat=santa tired=2 agents=3 trail=Read,Grep,Edit` or `preview idle clock=14:05 weather=rain:7`.
  Limits: `preview limited limit=5h` / `limit=7d days_left=3`, add `napping=1 clock=14:05` for the nap against
  the wall. Weather: `sky=rain:2 sky.wet=0.8`, `sky.wind=2`, `sky.temp=cold|hot`, `sky.night=1`, `thunder=True`.
- After changing code the updater runs, restart it: `claude_screen.py off` then `on`.

### Notes by area

- Platforms: only Windows has been run for real. On macOS/Linux, expect to fix platform-specific bits if
  something fails: `process.py` (starting/stopping the updater), `autostart.py`, `outside.py` (`_media_linux`,
  `_processes`; macOS has no music detection yet). Run the tests there first: they show what breaks.

- Text and files: Windows' default code page is not UTF-8. Hooks read stdin as bytes and decode UTF-8; pass
  `encoding="utf-8"` to subprocesses. Write shared files with `_write_file` / `_write_json` only (they retry:
  Windows refuses to replace a file another process is reading, and the update would be lost).
- Sub-agents: `SubagentStart` writes `agents/<session>~<agent>.json`, the agent's tool calls update it (not the
  session's file: agents run in parallel and the turn may be over), `SubagentStop` deletes it; 20 quiet minutes
  and the updater drops it. `effective()` shows the latest agent's news while any are alive, helpers =
  live agents. Without those hooks registered it falls back to the session's own count. Esc runs no hook:
  `interrupted()` reads the transcript's tail for "[Request interrupted". The status line also saves
  `status/<session>.json`: the model and context come from the session on screen, the limits from `status.json`.
- "Needs you" ends on the `PostToolUse` of the tool it was about (`waiting_on`). Claude Code has no "approved"
  event, so an approved long command keeps showing it until the command finishes.
- Hooks must never fail loudly or block: `hook()` swallows all errors, and `claude_screen.py` exits quietly for
  `hook` even if `buddy` can't be imported. Hooks don't import Pillow (a test checks): keep them light. New hook
  events must be added to `EVENTS` in `install.py`; users re-run the installer to pick them up.
- Music and games: `outside()` polls media every 3 s and games every 10 s; `running_game()` checks program names,
  then window titles, skipping `NOT_GAMES` (browsers, terminals, viewers) and file-ish titles (`FILE_TITLE`).
  Users add their own words per egg in `"egg_words"`. The log says "easter egg: … (why)". Config:
  `"music": false`, `"games": false`.
- Now and then (`moments.py`): everything is decided from the clock in fixed slots (rare moments: 15 min slots,
  ~30% get one for 75 s; dogs: 20 min slots, half of them), so the view stays the same between updates and only
  changes when one starts or ends. Never use `random` without a seed in drawing code: the same view must draw the
  same GIF (a test checks). In an easter egg the dog comes along at work, and outdoor scenes (`outdoor`) get the
  moments: each egg places the dog in its `idle`; the UFO stops beside the mascot (`aside`), the star needs
  `starry`. Seasons only while napping (busy loops must stay small) and make the nap use the
  short loop, like rain. The break nudge and the recap are states (`stretch`, `recap`); Friday is a reaction.
- CI: a push (Claude's, seen by the hook) is followed for up to 45 min; the result is a reaction (`ci_passed`,
  `ci_failed`). `gh api` is used when installed (private repos), else HTTPS with GH_TOKEN/GITHUB_TOKEN, else
  anonymous (public only, polled once a minute: 60 requests/hour). Any error ends the watch quietly (logged).
- Heads-up: `view["pace"]` ([None, where the weekly limit lands by its reset], `pace_at_reset`) draws a tick on the bar;
  `view["heavy"]` (context ≥ 85% while busy) puts a backpack on the mascot. Both are only set when they apply,
  so older views render unchanged. `view["pile"]` (1-3, `uncommitted.py`: git asked every 2 min, after 2 h of
  unpushed work) draws `draw_paper_pile` in working / thinking / done / napping.
- Christmas: `christmas()` (moments.py) → `view["tree"]` (`tree` / `presents`) while napping, `draw_tree` beside it;
  dates per `"christmas"`: `western` (default), `orthodox`, `false`. `new_year()` → `view["fireworks"]` for the first
  30 min of 1 Jan (and 14 Jan if orthodox): `draw_fireworks` behind the clock, the screen kept lit; at work, a
  party reaction. `easter()` (Good Friday to Easter Monday; Orthodox or Western by `"christmas"`, computed for
  each year) → `view["easter"]`, `draw_easter_eggs`; from Sunday the greeting is the headline.
- The corner right of the nap holds one thing: `nap_corner()` (easter > pile > tree > snowman > dog). A dog that
  loses it curls up on the left (x 92), and on weekends that drops the mug. Use it for anything new there.
- Hats: `occasion()` picks santa / newyear / pumpkin / birthday; the birthday is `"birthday": "MM-DD"` in
  `~/.claude/claude-screen.json` (personal, never in the repo). Same file: `"weather": "<town>"` (Open-Meteo).
- Weather: `weather()` fetches Open-Meteo every 30 min (all states) and keeps `wet`, `last_rain`,
  `rain_started` in `weather.json`; `sky_for()` turns that into `view["sky"]`; `weather_layer()` draws it behind
  and in front of each frame. `sky["moon"]` (0..27, `moon_phase`, from the clock) draws tonight's moon (`draw_moon`);
  `sky["glow"]` (`glow_for`: Open-Meteo's sunrise/sunset, scaled by the weather, none in real rain/snow) draws dawn /
  dusk (`draw_glow`). `sky["cover"]` (snow lying, `snow_cover`) and
  `sky["snowman"]` (1-3 built, 4 thawing, `snowman_for`) draw snowy ground and `draw_snowman`. All only set when they
  apply, so older views render unchanged. Storms: `render_gif` picks a thunderclap for ~60% of GIFs with 40+ frames
  (`drawing.flash`); `Stage.mascot` plays the scare for `SCARE` frames and darkens the mascot on the two flash
  frames; `draw_bolt` goes in after the scene, in the widest open sky (never hidden behind the mascot or the clock). Busy skies double GIF size: keep loops short.
- Animation: `walk_plan()` scripts the working loop (walk, stop to use the prop via `prop_rows(k=…)`, look
  around, turn); `draw_mascot(legs="a"/"p"/"b", squish=, arm_dy=)` does steps, squash/stretch and arm swing;
  `hop_squish()`, `draw_shadow()`, `draw_confetti()` are shared by the jumping scenes. Working GIFs are ~60 KB
  (~5 s upload); keep new loops about that size so the screen keeps up with tool changes. A GIF stores frame
  durations in 10 ms steps: 125 ms plays as 120 (render_gif accounts for it).
- The address shows in the header in `IP_STATES` only, at most once per `IP_MIN_LOOP_MS`: short loops are
  repeated to stretch them, but busy-weather loops can't be (size), so those skip it rather than flicker.
- Hand-overs: the daemon keeps `shown` (timeline, start, switch time, loop length). If `timeline(view)` (state +
  frame timing) is unchanged, `render_gif(view, start_ms=…)` rotates the frames to the phase the screen is at.
  The screen freezes its animation while it receives an upload (seen on video), so the phase is taken at the
  moment the upload starts, and the switch happens right after it. Updates that keep the same animation are
  spaced `CONTINUE_EVERY` (15 s) apart to freeze it less often. Log lines say "(continued)".
- The computer going away (`goodbye.py`): the updater sets `brt=0` if the screen shows this computer, pauses
  until it's back, then re-reads the screen (`ready = False`) so the brightness comes back. `"off_with_pc": false`
  turns it off. Only Windows has been tried (by sending the window the messages, `tests/test_goodbye.py`).
- Device API (stock firmware): `POST /doUpload?dir=/image/` (multipart field `file`), `/set?img=/image/x.gif`,
  `/set?theme=3` (photo album), `/set?i_i=30&autoplay=0`, `/set?brt=N` (-10..255), `/brt.json`,
  `/filelist?dir=/image/`, `/delete?file=…`, `/v.json` (model + firmware).
- The panel washes out mid-tones and runs blue: use saturated colours and check on the real screen.
