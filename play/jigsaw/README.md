# Christmas Jigsaw

BGameWorld's daily jigsaw, served at https://bgameworld.com/play/jigsaw/ as plain
static files from this repo (no Worker of its own).

- `index.html`: page and styles
- `game.js`: the game (cutting, dragging, snapping, saving)
- `pictures/`: the daily pictures (1500 x 1000) and thumbnails. To add one, drop
  `<slug>.jpg` and `<slug>-thumb.jpg` here and add it to `PICTURES` in `game.js`.
  The list repeats in order, one picture a day, starting 20 December 2026.

The puzzle engine is adapted from
[swing_puzzles](https://github.com/wikapar/swing_puzzles) by Wiktoria Parzych,
a Java Swing jigsaw app, used with permission: the grid and diagonal cuts, the
three sizes, the reference picture and puzzles from your own image. It was
rewritten for the browser.
