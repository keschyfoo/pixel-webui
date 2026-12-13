# Example GIFs

Five looping 64×64 animations, made for this project with [generate.py](generate.py). They are free to use under
the same license as the project (GPL-3.0).

| | | | | |
|:-:|:-:|:-:|:-:|:-:|
| <img src="fire.gif" width="128" alt="fire"> | <img src="starfield.gif" width="128" alt="starfield"> | <img src="digital-rain.gif" width="128" alt="digital rain"> | <img src="heartbeat.gif" width="128" alt="heartbeat"> | <img src="rainbow-plasma.gif" width="128" alt="rainbow plasma"> |
| `fire.gif` | `starfield.gif` | `digital-rain.gif` | `heartbeat.gif` | `rainbow-plasma.gif` |

On its first start, pixel-webui copies them into the media folder if that folder is empty, so the library is not
empty. Delete them in the UI like any other file; they do not come back. Set `SEED_EXAMPLES=false` to skip this.

To add them by hand:

```bash
cp examples/*.gif media/
```

To regenerate them (needs Pillow):

```bash
python examples/generate.py
```
