# Scrolled

A LED sign for the Tufty 2350. The screen becomes a matrix of round or square LEDs, with
scrolling or static text in colours and gradients, effects, a clock, a countdown, a counter,
pixel art and live text from the internet. It runs at about 30 fps.

![Scrolled: an icon in a text sign, the wave effect, a countdown](https://raw.githubusercontent.com/carlopug/tufty2350-apps/main/docs/images/scrolled.png)

The interface is in **English** or **Italian**, chosen in the signs file or from the menu.

## Buttons

| Button | Action |
|---|---|
| A / C | previous / next sign |
| UP / DOWN | faster / slower (scrolling text) |
| B | pause and play. Countdown and counter: start and stop |
| B (hold) | settings menu: direction, effect, colours, LED shape and size, rear lights, language, WiFi |
| HOME | back to the launcher |

Changes made on the badge last until you leave the app. To keep them, write them in the
signs file.

## Setup

1. Copy this folder to `apps/scrolled` on the badge (Disk Mode).
2. It starts with the signs in `scrolled.example.json`. For your own, put a `scrolled.json`
   next to it: it takes precedence and is not tracked by git.

The easiest way to write `scrolled.json` is the
**[Scrolled Editor](https://carlopug.github.io/tufty2350-apps/apps/scrolled/editor/)**: a
single web page with an animated preview of the LED matrix and the same checks and error
messages as the badge. In Chrome or Edge it saves straight into `apps/scrolled` on the badge
connected over USB.

```json
{
  "language": "en",
  "defaults": {"font": "yesterday", "led": {"shape": "round", "pitch": 5}},
  "slots": [
    {"mode": "text", "text": "HELLO MAKERS! [smile]", "colors": ["#7dffb0", "#4dd6ff"], "effect": "wave"},
    {"mode": "clock", "h24": true, "seconds": false},
    {"mode": "countdown", "duration": "05:00", "end_message": "ZERO!"}
  ]
}
```

The check is strict: a broken file shows the line and the reason on the badge, for example
`JSON, line 7: missing a comma or '}'`.

## Sign types

- `text`: right-to-left, left-to-right or static, with icons such as `[heart]` or `[coffee]`
  (26 of them) inside the text;
- `clock`, `countdown` (a duration, or a date and time), `count`;
- `pixelart`: rows of characters and a palette;
- `feed`: live text from the internet: weather (Open-Meteo), exchange rates (Frankfurter) or
  text and JSON from your own web address.

A whole list of signs can also be downloaded from a web address (`remote`).

## WiFi

Only signs that need it use the network: feeds, `remote`, or a clock when the badge time is
not set (the time then comes from the internet). Without them the app never turns WiFi on.
It uses the networks in `/secrets.py`, plus the list of
[WiFi Config](../wifi_config/README.md) if you have it, and never blocks while it connects
or downloads.

## More

Every key of the signs file, the live data and how to serve your own:
[docs/scrolled.md](https://github.com/carlopug/tufty2350-apps/blob/main/docs/scrolled.md) and
[docs/scrolled-feed.md](https://github.com/carlopug/tufty2350-apps/blob/main/docs/scrolled-feed.md)
in [tufty2350-apps](https://github.com/carlopug/tufty2350-apps), where the editor and the
desktop tests live too.
