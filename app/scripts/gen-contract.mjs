import { readFileSync, writeFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { compile } from "json-schema-to-typescript";

const here = dirname(fileURLToPath(import.meta.url));
const schemaPath = resolve(here, "../../docs/contract/v1.schema.json");
const outPath = resolve(here, "../generated/contract.ts");

const schema = JSON.parse(readFileSync(schemaPath, "utf8"));

function dropPropertyTitles(node) {
  if (Array.isArray(node)) {
    node.forEach(dropPropertyTitles);
  } else if (node && typeof node === "object") {
    if (node.properties) {
      for (const property of Object.values(node.properties)) {
        delete property.title;
      }
    }
    if (node.items) delete node.items.title;
    Object.values(node).forEach(dropPropertyTitles);
  }
}
dropPropertyTitles(schema);
const generated = await compile(schema, "AdperfContract", {
  bannerComment: "",
  additionalProperties: false,
  format: true,
  strictIndexSignatures: true,
});
const text = generated.replace(/^\s*\/\*\*[\s\S]*?\*\/\n/gm, "");

if (process.argv.includes("--check")) {
  let current = "";
  try {
    current = readFileSync(outPath, "utf8");
  } catch {
    current = "";
  }
  if (current !== text) {
    console.error("app/generated/contract.ts is stale. Run: pnpm gen:contract");
    process.exit(1);
  }
  console.log("app/generated/contract.ts is current");
} else {
  writeFileSync(outPath, text, "utf8");
  console.log(`wrote ${outPath}`);
}
