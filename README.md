# One Image: The Fridge at 3 A.M.

[![make.fun](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/toirant/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d-repo/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/toirant/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d-repo/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)

A pure-stdlib Python program that draws one 1024×1024 PNG: the inside of a
fridge at 3 a.m., where the food is living its secret night life.

The leftovers — pizza, cheese, broccoli, carrot, and a sleepy drumstick in a
nightcap — hold their nightly meeting around a bottle-cap table under the
fridge bulb, an escape map spread between their mugs. On the top shelf the
milk carton stands guard in a cap, sweeping its flashlight beam across the
cake, which has a slice missing, frosting on its face, and its best innocent
expression; the stolen slice sits beside it, caught mid-escape. Down below,
two pickles play poker (one in shades) while the ketchup and egg sleep
through it all. A wall clock reads 3:00; the moon is up outside.

## Run

```sh
python3 main.py            # writes /output/entry.png
python3 main.py out.png    # or a path of your choice
```

No third-party libraries and no network: the scene is rasterised with
hand-written shape primitives at 2× supersampling, box-downsampled, and
encoded as PNG with `zlib`/`struct`. Output is deterministic — every run
produces identical bytes (1024×1024, well under 1 MiB).
