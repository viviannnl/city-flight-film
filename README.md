# city-flight-film

A Claude Code skill for making a short realistic film (10–30 s, 1080p60) of a real city street, built in three.js from real building data. The film opens as a flat telephoto "2D" frame, snaps open into 3D, dives into the street, flies down it and ends on a landmark view.

It was written up from one film: a rainy-night flight down Nathan Road in Mong Kok, Hong Kong.

## Status

This is a first draft. It records what worked on that one film. It has not been tested on a second city from a clean start, and it ships no scene template of its own.

## What is in it

- `SKILL.md`: how the work goes, from getting building data to the final render.
- `references/`: notes on data sources, the render engine and scene detail.
- `scripts/`: still grids, preview and final renderers, and checks for flashes, bad pixel values, depth and geometry.

## Install

```sh
git clone https://github.com/viviannnl/city-flight-film ~/.claude/skills/city-flight-film
```

It builds on the `perspective-illusion` skill (the dolly-zoom camera rig and the fast preview renderer), from [dotslashsimran/simcraft](https://github.com/dotslashsimran/simcraft) (MIT). Install that one too.

## Data

The Hong Kong scripts read a map API key from the `HK_MAP_KEY` environment variable; no key is included. Building data for Hong Kong comes from the Lands Department, HKSAR Government (CSDI Portal). Keep the data credit on screen in anything you publish.

## License

MIT
