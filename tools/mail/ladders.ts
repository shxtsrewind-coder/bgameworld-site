// Writes src/dailyladders.json: Wordezy Ladder's daily ladder for every day ahead, for the daily
// puzzle email (src/dailymail.js shows today's start and target, and yesterday's shortest route).
// It uses the game's own generator, so the email always matches the game. Needs the wordezy-ladder
// repo next to this one. Run from this repo's root (any esbuild works):
//   npx esbuild tools/mail/ladders.ts --bundle --platform=node --outfile=/tmp/ladders.cjs && node /tmp/ladders.cjs 2027-12-31
// The admin page warns 30 days before the list runs out.
import { writeFileSync } from "node:fs";
import { getDailyPuzzle } from "../../../wordezy-ladder/src/lib/ladder.ts";

const from = Date.parse(new Date().toISOString().slice(0, 10)) - 2 * 86400000; // keep yesterday's for its answer
const until = Date.parse(process.argv[2] || "2027-12-31");
const out: { d: string; s: string; t: string; p: number; r: string[] }[] = [];
for (let t = from; t <= until; t += 86400000) {
  const d = new Date(t).toISOString().slice(0, 10);
  const z = getDailyPuzzle(d);
  out.push({ d, s: z.start, t: z.target, p: z.par, r: z.route });
}
writeFileSync("src/dailyladders.json", JSON.stringify(out));
console.log(`${out.length} days, ${out[0].d} to ${out[out.length - 1].d}`);
