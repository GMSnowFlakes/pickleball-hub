# Pickleball Hub

A demo website for an indoor pickleball club, told as one rally: scrolling follows the ball through a floodlit hall with 8 courts, then the camera rises over the courts, lounge, event space and pro shop. It has a filterable events board with a demo sign-up, a 3D paddle you can spin that changes with each membership tier (demo prices), a community wall and a contact form. Sign-ups and forms are demos: they charge nothing and send nothing.

Live: https://www.cramscreative.com/demos/pickleball/index.html

## What's here

- `index.html` and `assets/`: the built site, served as is. `assets/d` holds the desktop frames and `assets/p` the phone frames, two frames per file.
- `source/`: what the site is built from. `src/parts` holds the page, styles and scripts, `src/*.json` the club content, events and tiers, `vendor/` the inlined libraries, and `art-src/` the Blender scripts that render the frames (`court.py`) and pack them (`pack.py`).

## Build

```
cd source
mkdir -p dist && node build.mjs
```

This writes `source/dist/index.html`. Copy it to the repository root to publish it.
