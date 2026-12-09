<div align="center">

# Claude desk buddy

**A tiny pixel friend on your desk that acts out what Claude Code is doing,<br>and keeps your usage limits in sight.**

<img src="docs/reel.gif" width="360" alt="A showreel: the mascot at work, celebrating a commit, frightened by thunder, in the snow, and in its Metro, Blasphemous, Kino and Like a Dragon scenes">

![No flashing, no soldering](https://img.shields.io/badge/stock_firmware-no_flashing,_no_soldering-ff7a3d)
![Tested on Windows; macOS and Linux untested](https://img.shields.io/badge/tested_on-Windows-4c8bf5) ![macOS and Linux untested](https://img.shields.io/badge/macOS_·_Linux-untested-lightgrey)
[![tests](https://github.com/MihajloSremac/claude-desk-buddy/actions/workflows/tests.yml/badge.svg)](https://github.com/MihajloSremac/claude-desk-buddy/actions/workflows/tests.yml)
![MIT](https://img.shields.io/badge/license-MIT-3cb371)

[**The gallery**](#the-gallery) · [**Easter eggs**](#easter-eggs) · [**Set it up**](#set-it-up) · [**Make it yours**](#make-it-yours) · [**How it works**](#how-it-works)

</div>

Claude desk buddy turns a GeekMagic SmallTV-Ultra, a little 240×240 desk cube, into a live status screen
for Claude Code. A pixel mascot acts out what Claude is doing: carrying a pencil while it
edits, waving when it needs your approval, napping next to a clock when it's done. Your 5-hour and 7-day
limits sit right below it. Keep the terminal minimised: when the screen glows orange, Claude is waiting for you.

It runs on the screen's **stock firmware**: no flashing, no soldering, no cables beyond power. Your computer
draws every frame and sends it over Wi-Fi.

> Unofficial fan project, not affiliated with Anthropic or GeekMagic.

## Why you'll like it

<table>
  <tr>
    <td align="center" width="33%"><img src="docs/needs-you.gif" width="240"><br><b>It glows when Claude needs you</b><br><sub>Permission prompts, questions, plan reviews: an orange glow and a wave, from across the room.</sub></td>
    <td align="center" width="33%"><img src="docs/party.gif" width="240"><br><b>It celebrates with you</b><br><sub>Confetti for a commit or a PR, a check for green tests, a table flip after three failures.</sub></td>
    <td align="center" width="33%"><img src="docs/wx-thunder-walk.gif" width="240"><br><b>It lives in your weather</b><br><sub>Real rain, snow and storms from your town, and a thunderclap that gives it a fright.</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/napping.gif" width="240"><br><b>It naps when you're done</b><br><sub>A big clock, the date and the weather, with the mascot dozing, yawning and rolling over.</sub></td>
    <td align="center"><img src="docs/music-nap.gif" width="240"><br><b>It listens along</b><br><sub>Whatever you play gets a now-playing card, and on go the headphones.</sub></td>
    <td align="center"><img src="docs/egg-yakuza-beach.gif" width="240"><br><b>It plays your games</b><br><sub>Metro, Blasphemous, Like a Dragon and Kino each get scenes and outfits of their own.</sub></td>
  </tr>
</table>

## The gallery

Everything here is the real renderer, recorded straight from the code, so you can see the rare moments
before they happen on your desk.

<p align="center"><img src="docs/anatomy.png" width="780" alt="The parts of the screen, labelled"></p>

The limits come from Claude Code itself, so they're account-wide and include your other devices. They're as
fresh as your last Claude Code session: after a break, each window shows 0% once its reset time has passed.
Session dots appear when more than one session is open, and a session that's waiting on you takes over the
screen, even if you're working in another one. The model and the context strip are those of the session on screen.

### At work

<table>
  <tr>
    <td align="center" width="25%"><img src="docs/working.gif" width="180"><br><sub>Working: walks, stops to use its tool</sub></td>
    <td align="center" width="25%"><img src="docs/thinking.gif" width="180"><br><sub>Thinking</sub></td>
    <td align="center" width="25%"><img src="docs/needs-you.gif" width="180"><br><sub>Waiting on you: an orange glow (after 2 minutes, the screen flashes now and then)</sub></td>
    <td align="center" width="25%"><img src="docs/done.gif" width="180"><br><sub>Done, and how long it took</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/helpers.gif" width="180"><br><sub>A helper per running sub-agent</sub></td>
    <td align="center"><img src="docs/compacting.gif" width="180"><br><sub>Compacting the conversation</sub></td>
    <td align="center"><img src="docs/late.gif" width="180"><br><sub>After 23:00: coffee</sub></td>
    <td align="center"><img src="docs/tired.gif" width="180"><br><sub>3 hours without a break</sub></td>
  </tr>
</table>

What it carries depends on the tool Claude is using, and halfway across it stops to use it: it scribbles on
a note, types into the terminal, peers through the magnifier, spins the globe, turns the wrench or sips its
coffee.

<p align="center"><img src="docs/props.png" width="600" alt="The mascot with a pencil, terminal, magnifier, globe, wrench and a small helper"></p>

### Reactions

<table>
  <tr>
    <td align="center" width="25%"><img src="docs/party.gif" width="180"><br><sub>A commit, push or PR landed</sub></td>
    <td align="center" width="25%"><img src="docs/passed.gif" width="180"><br><sub>Tests passed</sub></td>
    <td align="center" width="25%"><img src="docs/bug.gif" width="180"><br><sub>A command failed: a bug got out</sub></td>
    <td align="center" width="25%"><img src="docs/tableflip.gif" width="180"><br><sub>Three failures in a row</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/comeback.gif" width="180"><br><sub>Tests pass after a rough patch</sub></td>
    <td align="center"><img src="docs/fresh.gif" width="180"><br><sub>Your 5-hour window reset</sub></td>
    <td align="center"><img src="docs/limit-5h.gif" width="180"><br><sub>Hit the 5-hour limit</sub></td>
    <td align="center"><img src="docs/limit-week.gif" width="180"><br><sub>Hit the weekly limit</sub></td>
  </tr>
</table>

### Heads-up

Things worth knowing before they become a problem.

<table>
  <tr>
    <td align="center" width="25%"><img src="docs/ci-watch.gif" width="180"><br><sub>After a push, it follows the CI...</sub></td>
    <td align="center" width="25%"><img src="docs/ci-passed.gif" width="180"><br><sub>...and cheers when it passes</sub></td>
    <td align="center" width="25%"><img src="docs/ci-failed.gif" width="180"><br><sub>or shows you which check failed</sub></td>
    <td align="center" width="25%"><img src="docs/backpack.gif" width="180"><br><sub>Context nearly full, and the week on pace to run out</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/pile.gif" width="180"><br><sub>Work not pushed for hours: a pile of papers...</sub></td>
    <td align="center"><img src="docs/pile-work.gif" width="180"><br><sub>...that grows with every commit</sub></td>
    <td></td><td></td>
  </tr>
</table>

- **CI after a push:** when Claude pushes, the updater follows that commit's checks on GitHub (GitHub Actions
  or any other CI that reports there). While they run, the napping line says "CI running 3m"; when they finish
  it cheers, or shows which check failed for a minute. Repositories without CI are left alone. For private
  repositories it needs the [GitHub CLI](https://cli.github.com) signed in once (`gh auth login`); public ones
  work without it. Only the commit's check results are read. Turn it off with `"ci": false`.
- **Weekly pace:** a tick on the 7-day bar shows where you'll be when it resets if you keep going at the pace
  so far: white while there's room, red at the end of the bar when you're on track to run out. It appears once
  a day or so of the week has passed (the first hours say little).
- **Work not on GitHub yet:** when the project Claude works in has commits that were never pushed, or changes
  never committed, for two hours, a pile of papers grows next to the mascot (bigger with more of them), and the
  napping line says what's waiting ("3 commits not pushed · 2h40"). Two hours count from the oldest such
  commit or change. Projects without a remote are left alone. Turn it off with `"uncommitted": false`.
- **A full context:** past 85% of the context window the mascot carries a big backpack while it works, a hint
  that the conversation will soon be compacted, so it's a good moment to wrap up or start fresh. (Not in the
  easter egg scenes: those outfits carry their own gear.)

### Napping

<table>
  <tr>
    <td align="center" width="25%"><img src="docs/napping.gif" width="180"><br><sub>Next to a clock and the weather</sub></td>
    <td align="center" width="25%"><img src="docs/napping-limit.gif" width="180"><br><sub>Against the wall until the limit resets</sub></td>
    <td align="center" width="25%"><img src="docs/wx-rain-nap.gif" width="180"><br><sub>Under its umbrella in the rain</sub></td>
    <td align="center" width="25%"><img src="docs/wx-stars.gif" width="180"><br><sub>A clear night, and tonight's moon</sub></td>
  </tr>
  <tr>
    <td align="center" colspan="4"><img src="docs/weekend.gif" width="180"><br><sub>Weekend mornings (Saturday and Sunday, 7 to 12): a blanket, a steaming coffee, and one of your dogs curled up beside it all morning</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/wx-dusk.gif" width="180"><br><sub>Sunset, at your real sunset time</sub></td>
    <td align="center"><img src="docs/wx-dusk-cloudy.gif" width="180"><br><sub>...muted behind the clouds</sub></td>
    <td align="center"><img src="docs/wx-dawn.gif" width="180"><br><sub>Sunrise on a frosty morning</sub></td>
    <td align="center"><sub>The moon is the real one: its phase from the date, the lit side the right way round for your half of the world. Dawn and dusk come with the real weather: bright under a clear sky, muted by clouds, a trace in fog or drizzle, and not at all in proper rain or snow.</sub></td>
  </tr>
</table>

### Weather

With your town set (see [Make it yours](#make-it-yours)), the real weather plays out behind the mascot, and it
dresses for it.

<table>
  <tr>
    <td align="center" width="25%"><img src="docs/wx-rainstart.gif" width="180"><br><sub>"It's raining!" when it starts</sub></td>
    <td align="center" width="25%"><img src="docs/wx-drizzle.gif" width="180"><br><sub>Drizzle: out comes the umbrella</sub></td>
    <td align="center" width="25%"><img src="docs/wx-downpour.gif" width="180"><br><sub>Downpour: puddles, and splashes</sub></td>
    <td align="center" width="25%"><img src="docs/wx-storm.gif" width="180"><br><sub>Thunderstorm</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/wx-snowstart.gif" width="180"><br><sub>"It's snowing!": catching a flake</sub></td>
    <td align="center"><img src="docs/wx-snow.gif" width="180"><br><sub>Snow settling on the ground</sub></td>
    <td align="center"><img src="docs/wx-hail.gif" width="180"><br><sub>Hail bouncing off the umbrella</sub></td>
    <td align="center"><img src="docs/wx-freezing.gif" width="180"><br><sub>Freezing rain: icy drops, pellets, icicles</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/wx-fog.gif" width="180"><br><sub>Fog drifting past</sub></td>
    <td align="center"><img src="docs/wx-wind.gif" width="180"><br><sub>Windy: leaves blowing by</sub></td>
    <td align="center"><img src="docs/wx-kosava.gif" width="180"><br><sub>Gale: holding on to its hat</sub></td>
    <td align="center"><img src="docs/wx-cold.gif" width="180"><br><sub>Below zero: scarf, frosty breath (tugged down for a yawn)</sub></td>
  </tr>
  <tr>
    <td align="center" colspan="2"><img src="docs/wx-hot.gif" width="180"><br><sub>Above 30°: shades and heat haze</sub></td>
    <td align="center" colspan="2"><img src="docs/wx-snowman.gif" width="180"><br><sub>After real snow, a snowman: a ball, then two, then the lot (it stays while the snow does, and droops when it thaws)</sub></td>
  </tr>
</table>

**Thunder!** In a storm, a thunderclap now and then gives the little guy a fright. The sky flashes, he's a dark
shape against it for a moment, and the bolt strikes wherever there's open sky:

<table>
  <tr>
    <td align="center" width="50%"><img src="docs/wx-thunder-walk.gif" width="240"><br><sub>Mid-walk: jumps, arms up</sub></td>
    <td align="center" width="50%"><img src="docs/wx-thunder-nap.gif" width="240"><br><sub>Mid-nap: jolted awake, then back to sleep</sub></td>
  </tr>
</table>

### Hats

<p align="center"><img src="docs/hats.png" width="560" alt="The mascot in a Santa hat, a New Year hat, a birthday hat and a pumpkin, plus a yawning and a tired mascot"></p>

A Santa hat from 1 to 26 December, a party hat on 31 December and 1 January (and on 13 and 14 January with Orthodox
dates), a pumpkin from 24 to 31 October, and a birthday hat on yours (see [Make it yours](#make-it-yours)).

<p align="center"><img src="docs/christmas.gif" width="240" alt="The mascot napping beside a little Christmas tree with blinking lights and presents under it, in the snow"></p>

Around Christmas a little tree stands beside the nap, its lights blinking in time with its breathing, with
presents under it on Christmas Eve and Christmas Day. Western or Orthodox dates, your pick (`christmas` in
[Make it yours](#make-it-yours)).

<table>
  <tr>
    <td align="center" width="50%"><img src="docs/fireworks.gif" width="240"><br><sub>The first half hour of the year</sub></td>
    <td align="center" width="50%"><img src="docs/easter.gif" width="240"><br><sub>Easter: a basket of painted eggs</sub></td>
  </tr>
</table>

**New Year** brings fireworks over the nap for the first half hour of 1 January, and the screen stays lit for
them even though it's the middle of the night. At work at midnight, it's a party instead. With Orthodox dates
the Serbian New Year, on 14 January, gets them too ("Srećna Nova godina!"). At **Easter** a basket of painted eggs
stands beside the nap from Good Friday, when they're dyed, to Easter Monday, mostly red. With Orthodox dates it's
Orthodox Easter, worked out for each year, and from Sunday it greets you: "Hristos vaskrse!", "Vaistinu vaskrse!".

There's room for one thing beside the nap, so on a busy day the eggs come first, then the pile of unpushed
papers, the tree and the snowman. Your dog curls up on the other side.

### Now and then

Little things that happen on their own, so there's always a reason to glance over. About once an hour, for
a minute or so, something rare turns up:

<table>
  <tr>
    <td align="center" width="33%"><img src="docs/moment-bird-nap.gif" width="200"><br><sub>A robin lands on its hat; the stretch sends it off</sub></td>
    <td align="center" width="33%"><img src="docs/moment-ufo.gif" width="200"><br><sub>A UFO stops by. It peeks with one eye</sub></td>
    <td align="center" width="33%"><img src="docs/moment-star.gif" width="200"><br><sub>A shooting star on a clear evening</sub></td>
  </tr>
</table>

**Your dogs** keep it company. Tell it which coats yours have (see [Make it yours](#make-it-yours)) and,
about half the time, one of them is around: trotting along while it works, waiting while it thinks, asleep
next to it while it naps. These three are Staffies in grey-blue, pied and red.

<table>
  <tr>
    <td align="center" width="33%"><img src="docs/moment-bird.gif" width="200"><br><sub>Trotting along (and a robin riding on top)</sub></td>
    <td align="center" width="33%"><img src="docs/dog-think.gif" width="200"><br><sub>Sitting by while it thinks</sub></td>
    <td align="center" width="33%"><img src="docs/dog-nap.gif" width="200"><br><sub>Asleep next to it, tail thumping when it stirs</sub></td>
  </tr>
</table>

**Your day** gets a few moments too: a stretch and a glass of water after every 30 minutes of nonstop work
(a small pomodoro: it lasts 45 seconds and then it's back to work), a nervous moment when you push on a
Friday afternoon, and a recap card on the first nap after 18:00 with what got done today.

<table>
  <tr>
    <td align="center" width="33%"><img src="docs/break.gif" width="200"><br><sub>Every 30 minutes of work: time for a break</sub></td>
    <td align="center" width="33%"><img src="docs/friday.gif" width="200"><br><sub>Pushing on a Friday after 16:00</sub></td>
    <td align="center" width="33%"><img src="docs/recap.gif" width="200"><br><sub>The end of the day: commits, tools, time</sub></td>
  </tr>
  <tr>
    <td align="center" colspan="3"><img src="docs/recap-week.gif" width="200"><br><sub>On Fridays, the whole week instead: time with Claude, commits, your busiest day, and how much of the weekly limit you used</sub></td>
  </tr>
</table>

**The seasons** drift past while it naps: leaves in October and November, blossoms in April and May,
fireflies on summer evenings. (Rain, snow and wind take over when they come.)

<table>
  <tr>
    <td align="center" width="33%"><img src="docs/season-autumn.gif" width="200"><br><sub>Autumn</sub></td>
    <td align="center" width="33%"><img src="docs/season-spring.gif" width="200"><br><sub>Spring</sub></td>
    <td align="center" width="33%"><img src="docs/season-fireflies.gif" width="200"><br><sub>A summer evening</sub></td>
  </tr>
</table>

<details>
<summary><b>Every little detail</b></summary>

- **It's alive:** a proper walk cycle (legs step, arms swing, dust where the feet land), blinking, a
  three-step wave when it needs you, squash and stretch with a shadow on every jump, and tumbling confetti.
  At the edges it slows down, looks around and turns back.
- **Recent tools** run along a thin line above the limits while Claude works ("Read › Grep › Edit"),
  so after looking away you can still see what it's been up to.
- **Long commands** (builds, installs, test runs) count up after 30 seconds ("running 2m"), so you can
  tell busy from stuck.
- **Sub-agents** each get a small helper walking along in the back row, up to four, for as long as they work.
  Background agents keep theirs after Claude's turn ends, and the headline follows what the latest one is doing.
- **Compacting** a long conversation gets its own scene: the mascot sweeps up with a little broom.
- **After 23:00** the mascot works with a cup of coffee instead of its usual tool.
- **Waiting on you** covers permission prompts, questions and plan reviews. After a minute it counts
  up ("waiting 4m"), so you can tell a fresh question from one that's been sitting there.
- **Pressing Esc** ends the turn on the screen too ("Stopped"), instead of leaving it working.
- **Done** gets a happy hop, how long the turn took ("Done in 6m 12s") and a few words on what was
  done, taken from Claude's final message.
- **Reactions** pop up for a few seconds: confetti for a commit, a push, or a pull request opened or
  merged with `gh`, a green check when tests pass (pytest, npm test, jest, go test, cargo test and the
  like), a bug scuttling out when a command fails (the stomp always misses). Three failures in a row and
  it flips the table; when the tests finally pass after that, the celebration comes with confetti.
- **Napping** starts three minutes after Claude finishes: a big clock and the date on the left (plus the
  weather, if you set it up), the mascot dozing on the right. Every minute it peeks with one eye, stretches
  with a yawn and rolls over. The headline says since when ("Napping since 14:20"), so you can always tell
  how fresh the screen is.
- **Over 80% of a limit**, the mascot starts to sweat.
- **Hitting a limit** gets its own scene. At the **5-hour** limit it bonks into a short brick wall, sees
  stars, then sits watching an hourglass run. At the **weekly** limit the wall is tall: it slides down it and
  waits while a calendar shows the days left and a tumbleweed rolls by. The text says when you're back
  ("back at 15:40 · in 1h20"). Once Claude is done, it naps against that wall until the limit resets.
- **Your 5-hour window resetting** gets a short stretch: "Fresh limits!"
- **Long sessions** tire it out. After two hours of work without a 15-minute break the mascot starts
  yawning; after three it gets bags under its eyes. A real break (waiting on you counts) resets it.
- **Weather** stacks with everything: an umbrella in the rain, a blue scarf and frosty breath below zero,
  shades above 30°, stars and a moon on a clear evening, and Santa gets an umbrella too.
- **Brightness** dims after 30 minutes of napping. Between 23:00 and 07:00 the napping screen stays lit
  for three minutes (long enough to see the clock), then goes dark. After a reboot both count from when the
  updater started. It wakes as soon as Claude starts working, and stays lit while music plays or a game runs.
- **Still waiting on you** after 2 minutes, the screen flashes brighter three times, once a minute, until you
  answer (for half an hour at most): easier to catch from the corner of your eye. `"pulse": false` turns it off.
- **When the computer goes**, the screen goes dark with it, rather than staying frozen on the last picture: on
  shut down, restart, log off and sleep (it lights up again when the computer is back). A power cut or a crash
  gives no warning, so then it keeps its picture. Only the computer on the screen does this; turn it off with
  `"off_with_pc": false` in `~/.claude/claude-screen.json`.

</details>

## Easter eggs

Play one of these, or put on its soundtrack, and while Claude is idle the nap gives way to a scene of its
own; while Claude works, the mascot wears the outfit (it beats any hat, and stands in for the headphones).
The clock and weather move up to the top right corner, and in the outdoor scenes (the Metro surface, the
streets of Kamurocho, the beach, the Continent) the real rain, snow and fog fall on the scene too (Kino's gig snows whenever
the real weather isn't rain or a storm). The visitors come along:
your dog sits by it out there and trots after it at work, the bird lands on its helmet or hair, and the UFO stops
over the scene to beam something up. They're homages drawn in the mascot's own pixel style, never the games' art.

### Like a Dragon

*Five nights out as Kiryu: each time the theme starts it picks one at random, then moves on every ten minutes.*

<table>
  <tr>
    <td align="center" width="33%"><img src="docs/egg-yakuza.gif" width="220"><br><sub><b>Karaoke night</b>: lyrics turning gold, rhythm circles, a mirror ball; he sways at the mic and belts out the chorus</sub></td>
    <td align="center" width="33%"><img src="docs/egg-yakuza-ramen.gif" width="220"><br><sub><b>Ramen at the yatai</b>: noren swaying, red lanterns, a steaming pot; he lifts the noodles and slurps, rain or not</sub></td>
    <td align="center" width="33%"><img src="docs/egg-yakuza-smoke.gif" width="220"><br><sub><b>A smoke under the Kamurocho gate</b>: the arch of red bulbs, neon, billboards, and a stray cat (your dog gets up when it comes)</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/egg-yakuza-beach.gif" width="220"><br><sub><b>A night on the beach in Okinawa</b>: the orphanage on the hill, a shooting star, and fetch with a shiba (your dog races it for the ball, and loses)</sub></td>
    <td align="center"><img src="docs/egg-yakuza-work.gif" width="220"><br><sub><b>At work</b>: the grey suit, crimson collar and slicked-back hair, the street dimly behind</sub></td>
    <td align="center"><img src="docs/egg-yakuza-beach-work.gif" width="220"><br><sub><b>...or on the beach</b>, in the aloha shirt and white trousers</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/egg-yakuza-disco.gif" width="220"><br><sub><b>Friday night at the disco</b>: Kiryu in the white suit and Majima in black dance face to face, the floor lighting up on every beat</sub></td>
    <td align="center"><img src="docs/egg-yakuza-disco-work.gif" width="220"><br><sub><b>...or at work on the dance floor</b>, still in the white suit</sub></td>
    <td></td>
  </tr>
</table>

<sub>Spotted from any Yakuza, Like a Dragon or Judgment game, or anything playing about it: Like a Dragon, Infinite Wealth, The Man Who Erased His Name, Kiwami; Kiryu, Majima, Ichiban Kasuga, Dojima, the Tojo Clan, Sotenbori; Baka Mitai, 24-Hour Cinderella, Judgement; Hidenori Shoji, Takaya Kuroda; also in Japanese (龍が如く, 桐生, ジャッジアイズ).</sub>

### Metro

*Up on the surface at dusk, filter ticking.*

<table>
  <tr>
    <td align="center" width="50%"><img src="docs/egg-metro.gif" width="240"><br><sub>A ruined skyline with a snapped spire, a dead tree, a rusted wreck, the red M on a pole and crows overhead. It winds a hand-crank charger until its bulb glows, the rucksack and rifle on its back; the visor mists up and gets wiped. Out here, the rain falls on it and your dog keeps it company.</sub></td>
    <td align="center" width="50%"><img src="docs/egg-metro-work.gif" width="240"><br><sub>At work: the Spartan helmet with its red mark, the Ranger vest, field trousers tucked into boots, the rucksack and rifle, and МЕТРО over the ruins</sub></td>
  </tr>
</table>

<sub>Spotted from Metro 2033, Last Light, Exodus, Awakening and 2039, or their soundtracks (Alexey Omelchuk).</sub>

### Blasphemous

*Penance, in silence.*

<table>
  <tr>
    <td align="center" width="50%"><img src="docs/egg-blasphemous.gif" width="240"><br><sub>Kneeling at a prie-dieu in a candlelit cathedral, beside a sword planted in a pool of red; the prayer book glows, red drips fall</sub></td>
    <td align="center" width="50%"><img src="docs/egg-blasphemous-work.gif" width="240"><br><sub>At work: the tall spiked helmet on a crown of thorns, the robe and red sash, steel arms, the sword on its back, in the candlelit cathedral</sub></td>
  </tr>
</table>

<sub>Spotted from Blasphemous 1 and 2, or its soundtrack (Carlos Viola).</sub>

### Clair Obscur: Expedition 33

*For those who come after: ten minutes at camp, ten out with Esquie.*

<table>
  <tr>
    <td align="center" width="33%"><img src="docs/egg-expedition33.gif" width="220"><br><sub><b>Camp at dusk</b>: Verso at an upright piano by candlelight, notes drifting up, while Monoco listens, leaning on his bell staff (now and then it rings). The Monolith stands on the horizon with its 33, and the red and white petals of the Gommage rise past</sub></td>
    <td align="center" width="33%"><img src="docs/egg-expedition33-esquie.gif" width="220"><br><sub><b>Out with Esquie</b>: floating by the sea in his sunburst, while the mascot waves up at him and looks out at the Monolith across the water</sub></td>
    <td align="center" width="33%"><img src="docs/egg-expedition33-work.gif" width="220"><br><sub><b>At work</b>: Verso's black coat with the fur collar, gold chains and purple sash, the silver streak in his hair and his sword on his back; dusk and the Monolith behind</sub></td>
  </tr>
</table>

<sub>Spotted from the game (Steam, Epic or Game Pass), or anything playing from its soundtrack: Lorien Testard, Alice Duport-Percier, Une vie à t'aimer, or "Expedition 33" in the title.</sub>

### Kino

*Группа крови on the sleeve.*

<table>
  <tr>
    <td align="center" width="50%"><img src="docs/egg-kino.gif" width="240"><br><sub>On stage before a constructivist poster, a red guitar at the mic, the crowd holding up lighters. It's always snowing at this gig (or raining, or storming), never sunny or hot, and the scarf comes out</sub></td>
    <td align="center" width="50%"><img src="docs/egg-kino-work.gif" width="240"><br><sub>At work: the black jacket, the hair and the scarf, КИНО in the corner behind everything, and the snow keeps falling</sub></td>
  </tr>
</table>

<sub>Spotted from any song by Kino.</sub>

### And for everything else you play

<table>
  <tr>
    <td align="center" width="50%"><img src="docs/music-nap.gif" width="240"><br><sub>A now-playing card with the cover in chunky pixels; it sits up and nods along instead of napping</sub></td>
    <td align="center" width="50%"><img src="docs/music-work.gif" width="240"><br><sub>And keeps its headphones on while it works</sub></td>
  </tr>
</table>

**How they're spotted.** Music is whatever shows up in your computer's media controls (Spotify, YouTube in a
browser, anything), matched by artist and title; on Windows the installer adds a small package for this, on
Linux it uses `playerctl`, and macOS isn't supported yet. For videos the artist is taken from the title
("Artist - Song"), since the uploader is often just a channel. Games are spotted by their program name, or
by a window whose title starts with the game's name ("Yakuza 0", "Metro Exodus"); browsers, terminals,
editors, photo viewers and video players are skipped, and so are windows showing a file, so a YouTube tab
or `egg-yakuza.gif` open in Photos won't count. Something not caught? Add your own words (see below).
Everything stays on your computer: the song and the list of running programs are read locally and never
sent anywhere.

## Set it up

**You need:** a **GeekMagic SmallTV-Ultra** (the ESP8266 cube with a 240×240 screen, tested with firmware
Ultra-V9.0.31), **Claude Code** on Linux, macOS or Windows with **Python 3.8+**, and the screen and the
computer on the **same network** (Wi-Fi and Ethernet on one router is fine; a guest Wi-Fi is not).

> **Built and tested on Windows.** The code is written for macOS and Linux too (login autostart, `playerctl`
> for music), and the test suite runs on all three on every push, but nobody has used it day to day there yet. If something doesn't work on yours, ask Claude Code in this
> folder to fix it (CLAUDE.md maps out the code for it), or dig in yourself. Pull requests are welcome.

**1. Put the screen on your Wi-Fi** (once per network). Power it on. If it doesn't know a network, it
opens a hotspot called `GIFTV`. Join it from your phone, open `http://192.168.4.1`, choose your Wi-Fi and
enter the password. The screen restarts and shows its new address.

**2. Install on your computer** (once per computer):

```sh
git clone https://github.com/MihajloSremac/claude-desk-buddy
cd claude-desk-buddy
python3 install.py          # on Windows: py install.py
```

It asks one question: whether the screen should also start when you log in, so the napping clock and
weather are there even before you open Claude Code. Answer up front with `--autostart` or
`--no-autostart`, and change it any time with `claude_screen.py autostart on|off`. Or open Claude Code in
the cloned folder and say **"set this up"**: `CLAUDE.md` tells it what to do, including what to try if
something goes wrong.

**3. Start a new Claude Code session**, and the screen wakes up. There's no service to configure: the
first session starts a small background updater, the same way on every OS, and it finds the screen on your
network by itself.

<details>
<summary><b>Moved the screen to a different network?</b></summary>

It won't show a "connect me" picture. It says it's connecting to the old Wi-Fi a few times, then goes back
to the last Claude picture it was given (often "Done") and just stands there, because nothing on your
computer can reach it yet. That's expected: the `GIFTV` hotspot is still open even though the screen
doesn't say so. Look for it in your phone's Wi-Fi list and follow step 1. If your phone warns that the
hotspot has no internet, choose to stay connected, or the page won't load.

</details>

## Make it yours

All settings live in `~/.claude/claude-screen.json`, the file the installer keeps its own settings in. Keep
the keys that are already there and add any of these:

```json
{
  "birthday": "01-12",
  "weather": "Belgrade",
  "weather_units": "celsius",
  "egg_words": {"yakuza": ["Receive You", "For Faith"]},
  "dogs": ["blue", "pied", "red"],
  "music": true,
  "games": true,
  "breaks": true,
  "recap": true,
  "christmas": "orthodox"
}
```

- **`birthday`** (`"MM-DD"`): a birthday hat, and a "Happy birthday!" while it naps. Re-running the
  installer leaves it alone.
- **`weather`**: your town, or `"latitude, longitude"`, for the weather in the scene and under the napping
  clock. `weather_units` is optional (`"fahrenheit"` if you prefer). It comes from
  [Open-Meteo](https://open-meteo.com), free and without an account, checked every 30 minutes; only the town
  or coordinates are sent. Without it nothing is fetched and the sky stays clear.
- **`egg_words`**: your own words for any easter egg (`metro`, `blasphemous`, `yakuza`, `kino`, `expedition33`), matched in
  song titles, artists and game windows.
- **`dogs`**: your dogs, one coat each: `"blue"` (grey-blue with a white chest), `"pied"` (white with grey-blue
  patches) or `"red"` (red with a white blaze). Leave it out for no dogs.
- **`music`** / **`games`**: set to `false` to turn off the now-playing card or the game scenes.
- **`breaks`** / **`recap`** / **`ci`** / **`uncommitted`**: set to `false` to turn off the break every 30
  minutes, the evening recap, following CI after a push, or the pile of unpushed work.
- **`christmas`**: when the Christmas tree stands beside the nap. `"western"` (the default): 18 December to
  1 January, presents under it on the 24th and 25th. `"orthodox"`: 1 to 14 January, from the New Year's tree to
  the Orthodox New Year, presents on Badnje veče and Božić (6 and 7 January), and New Year's fireworks on the
  14th as well as the 1st, and Orthodox Easter. `false`: no tree. `"fireworks": false` / `"easter": false` skip
  the fireworks or the Easter eggs.
- **`pulse`** / **`off_with_pc`**: set to `false` to stop the screen flashing when Claude has waited on you
  for 2 minutes, or going dark when the computer shuts down or sleeps.

<details>
<summary><b>More about the weather</b></summary>

It only shows what's really happening: rain when it's raining in your town, snow when it snows. "It's
raining!" and "It's snowing!" play once, when the weather turns. Puddles grow the longer it rains and dry
up slowly afterwards. The forecast service works on a coarse grid, so a sudden shower can show up a little
late.

Rain and snow change every pixel of the scene, so on those days each picture is about twice as big and
takes a few seconds longer to reach the screen (while Claude works the rain is a little lighter to help).
While napping in that weather the loop is shorter (about 10 seconds, played smoothly at 10 fps while the
mascot keeps its sleepy pace).

In a storm, about half the pictures include a thunderclap, so the fright stays a surprise. The short
loops (thinking, waiting on you) skip it, or the mascot would jump every couple of seconds.

</details>

## Everyday use

```sh
python3 claude_screen.py status        # is it running, which screen, where's the log
python3 claude_screen.py off           # leave the screen alone (e.g. to use its clock)
python3 claude_screen.py on            # bring the mascot back
python3 claude_screen.py autostart on  # also start at login, so the napping clock shows without Claude Code
python3 claude_screen.py autostart off # back to starting with your first Claude Code session
python3 claude_screen.py find          # search the network for the screen again
python3 claude_screen.py set-ip 192.168.1.50   # if it can't be found automatically
python3 install.py --uninstall         # remove everything and restore your previous status line
```

**When does the updater run?** By default it starts with your first Claude Code session and keeps
running until you shut down, so after a reboot the screen keeps its last picture until you open Claude
Code. Turn on `autostart` if you'd like the napping clock (and weather) as soon as you log in. It adds a
per-user login entry (Windows: the Run key; macOS: a LaunchAgent; Linux: `~/.config/autostart`), needs no
admin rights, and `autostart off` or `install.py --uninstall` removes it again.

**Several computers?** Install it on each. The screen follows whichever one used Claude most recently.

<details>
<summary><b>The screen's own settings page</b></summary>

The built-in settings page still works: open `http://<screen-address>` from any phone or computer on
the same network. Type the `http://` yourself, because phone browsers like to switch to `https://`, which the
screen doesn't support. The address takes the project's place in the top right corner now and then: 5
seconds of every 15 while the mascot naps, and a few seconds of every loop while it works (not during quick
reactions or when it needs you, and not in very short animations on busy-weather days, where it would
flicker).

On Android, Chrome asks for permission to connect to nearby devices the first time. Allow it. If you
see `ERR_LOCAL_NETWORK_PERMISSION_MISSING`, enable it under Settings → Apps → Chrome → Permissions →
Nearby devices.

**Clicked a different theme by accident?** The Claude screen is the **Photo Album** theme. Select it
again and the mascot is back. To use the clock or weather themes on purpose, run `off` first so the
updater leaves the screen alone; `on` brings the mascot back.

</details>

## How it works

```
Claude Code ── hooks ─────────▶ ~/.cache/claude-screen/sessions/*.json   what each session is doing
            ── status line ───▶ ~/.cache/claude-screen/status.json        limits, context, model
                                             │
                              claude_screen.py daemon   one per computer, started automatically
                                             │          renders a 240×240 animated GIF on changes
                                             ▼
                             SmallTV-Ultra, stock firmware: upload, then display
```

- **Hooks** record what each session is doing, in one small file per session. They take
  milliseconds and never block Claude.
- **The status line** is the only place Claude Code exposes usage limits. The installer routes it
  through `claude_screen.py`, which saves a copy and then runs your previous status line unchanged,
  or prints a small default if you didn't have one.
- **Hooks used:** `SessionStart`, `UserPromptSubmit`, `PreToolUse`, `PostToolUse`, `PostToolUseFailure`,
  `SubagentStart`, `SubagentStop`, `PreCompact`, `Notification`, `Stop` and `SessionEnd`. After updating the project, run `install.py`
  again so new ones get registered.
- **The updater** redraws only when something changes and uploads the GIF: 40 to 80 KB at work, up to
  about 250 KB in rain or snow (350 KB for an easter egg in bad weather). The screen loops the animation on its own, so it stays smooth without any network traffic. The napping
  screen is a one-minute animation of about 135 KB, re-sent once a minute to keep the clock right, and
  not while the screen is dark at night.
- **Smooth hand-overs:** the screen starts every new picture from its first frame, so when only the text
  changes (the next file, the next command, the clock ticking over) or a detail like the tool or the
  weather, the new picture is cut to begin where the animation on screen is at that moment, so the mascot
  carries on mid-step instead of starting over. The screen pauses its animation while it receives a picture
  (a couple of seconds), so updates like that are spaced at least 15 seconds apart; a real change of scene
  (it needs you, it's done) still goes out right away.
- **Several computers:** each upload's filename carries the time of that computer's last activity.
  An updater only takes the screen if its computer was active more recently.
- **Colours** are tuned on the real panel, which washes out mid-tones and leans blue, so the palette is
  more saturated than it looks on a monitor.

### Running in the background

The updater is one small background program per computer. It's started by Claude Code's `SessionStart` hook, or
at login if you turned autostart on. It has no window. In Task Manager it's **pythonw.exe** under Background
processes (its command line ends in `claude_screen.py daemon`), and with autostart it's **ClaudeDeskBuddy** under
Startup apps. `claude_screen.py off` stops it, and so does ending it in Task Manager: the screen keeps its last
picture until the next Claude Code session starts it again.

What it costs, measured on a Windows desktop:

| | how often | cost |
|---|---|---|
| Drawing a picture | on changes: every 15 s or so at work, once a minute napping | 0.05 to 0.15 s of CPU |
| Uploading it | with each picture | 40 to 250 KB over your home Wi-Fi, never the internet |
| Is music playing? (asks Windows' media controls) | every 3 s, so a new song shows right away | ~2 ms of CPU |
| Is a game running? (Windows' list of programs, window titles) | every 10 s | ~3 ms of CPU |
| Weather (Open-Meteo) | every 30 min | one small web request |
| Unpushed work (`git status` in the project) | every 2 min | ~60 ms (a few quick `git` runs) |
| Memory | | about 60 MB |

A long day of heavy Claude use comes to about 2,000 pictures: around 4 minutes of CPU spread across the day, and
about 120 MB sent to the screen on your local network. At night, once the screen goes dark, it sends nothing.
On a laptop on battery, the checks every few seconds keep the CPU from resting completely; switch them off with
`"music": false` / `"games": false` if that matters to you.

**When the computer goes.** On shut down, restart, log off and sleep, the updater turns the screen dark (and
brings it back when the computer is back), so it doesn't stay frozen on an old picture. A power cut or a crash
gives no warning, so then the screen keeps its last picture; the "Napping since" time tells you how old it is.

**Limitations.** The screen can't keep time or draw anything by itself (the stock firmware only plays the
pictures it's sent), so the clock and the animations need the computer on. It also needs to be on the same local
network as the computer that drives it.

## Project layout

| | |
|---|---|
| `claude_screen.py` | The entry point: hooks, the status line, the updater and the command line all run it |
| `buddy/` | The code: hooks, the view, weather, music and games, the updater, the screen (`CLAUDE.md` has a map) |
| `buddy/render/` | Drawing: the mascot, the scenes, the weather, the header, putting a GIF together |
| `buddy/eggs/` | One file per easter egg, with everything about it: what triggers it, its outfit, its scenes |
| `install.py` | Adds or removes the hooks and status line in `~/.claude/settings.json`, with a backup |
| `fonts/` | DejaVu fonts, bundled so it looks the same on every OS |
| `tests/` | `python3 -m unittest discover -s tests`: detection, hooks, the status line, every scene rendering |
| `tools/make_docs.py` | Regenerates every image in this README, the showreel included, from the real renderer |
| `tools/render_check.py` | For refactors: proves 524 views still render to the same bytes |

To try a design change without the hardware, render it locally:
`python3 claude_screen.py preview working:pencil` writes `preview.gif` and a contact sheet. Add
`key=value` overrides to try the extras, for example
`python3 claude_screen.py preview idle hat=birthday clock=09:30 weather=rain:7`,
`preview working tired=2 agents=3 trail=Read,Edit,Bash` or `preview idle egg=yakuza eggscene=beach`.

## License

Code under the MIT license. DejaVu fonts under their own free license, see `fonts/LICENSE-DejaVu.txt`.
