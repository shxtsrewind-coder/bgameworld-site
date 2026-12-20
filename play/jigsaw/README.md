# Christmas Jigsaw

BGameWorld's daily jigsaw, served at https://bgameworld.com/play/jigsaw/ as plain
static files from this repo (no Worker of its own).

- `index.html`: page and styles
- `game.js`: the game (cutting, dragging, snapping, saving)
- Pictures: Unsplash photos and illustrations listed in `/play/pictures.js`,
  shared with the Christmas Slider (`/play/slider/`). They load from
  images.unsplash.com, cropped to 1500 x 1000, with the photographer credited.
  The list repeats in order, one picture a day, starting 20 December 2026.

The puzzle engine is adapted from
[swing_puzzles](https://github.com/wikapar/swing_puzzles) by Wiktoria Parzych,
a Java Swing jigsaw app, used with permission: the grid and diagonal cuts, the
three sizes, the reference picture and puzzles from your own image. It was
rewritten for the browser.
