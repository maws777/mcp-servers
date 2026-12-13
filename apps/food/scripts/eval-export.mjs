// Runs eval/summary/export.ts: bundles it with esbuild (the source imports
// without file extensions, which Node can't run as is), then calls main().
//   npm run eval:export -w apps/food

import { build } from "esbuild";
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const app = join(dirname(fileURLToPath(import.meta.url)), "..");
const outfile = join(app, "build", "eval-export.mjs");

await build({
  entryPoints: [join(app, "eval", "summary", "export.ts")],
  bundle: true,
  platform: "node",
  target: "node22",
  format: "esm",
  outfile,
  packages: "external",
  logLevel: "warning",
});

const { main } = await import(pathToFileURL(outfile).href);
main(join(app, "eval"));
