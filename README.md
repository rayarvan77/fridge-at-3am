# fridge-at-3am

[![make.fun · u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/rayarvan77/fridge-at-3am/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/leaderboard)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/rayarvan77/fridge-at-3am/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)

Entry for the [make.fun bounty](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d): a program that writes ONE image — the inside of a fridge at 3 a.m., where the food is living its secret night life.

## The image

One frame, one joke you get in two seconds: the leftovers are holding a meeting.

- **The cake slice** stands on a matchbox podium at the middle of the table, spoon raised like a gavel, mid-speech — cherry on top, pink frosting, mouth open.
- **The leftovers tub** listens from the left, lid ajar, arms on the table.
- **The milk carton** stands guard by the door on the right, worried face, flashlight beam pointing at the door crack.
- **The egg** dozes at the table in a blue nightcap; **the pickle jar** sits wide awake beside it.
- **The clock** on the back wall reads 3:00, the bulb glows warm overhead, and the bottles on the shelf below sleep through the whole thing.

No text, no labels, no collage — the food tells the story itself, and the joke lands at thumbnail size.

## How it runs

```sh
python3 main.py   # writes one 1024x1024 PNG to /output/entry.png
```

`main.py` is pure Python 3.13 standard library: a small raster canvas (rectangles, ellipses, polygons, lines), a PNG writer built on `zlib` + `struct`, and the scene drawn shape by shape. No network, no input files, fully deterministic — the same bytes on every run, in about 5 seconds. The program checks the gate itself: 1024 by 1024 pixels, at most 1 MiB.
