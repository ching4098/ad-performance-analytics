import { readFileSync, writeFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { compile } from "json-schema-to-typescript";

const here = dirname(fileURLToPath(import.meta.url));
const schemaPath = resolve(here, "../../docs/contract/v1.schema.json");
const outPath = resolve(here, "../generated/contract.ts");
const limitsPath = resolve(here, "../generated/limits.ts");

const schema = JSON.parse(readFileSync(schemaPath, "utf8"));
const LIMIT_KEYWORDS = ["minLength", "maxLength", "minimum", "maximum", "maxBytes", "formatMinimum", "pattern"];
const screaming = (name) => name.replace(/(?<!^)([A-Z])/g, "_$1").toUpperCase();

function limitsText(defs) {
  const lines = [];
  for (const [name, def] of Object.entries(defs)) {
    if (def.properties) continue;
    for (const keyword of LIMIT_KEYWORDS) {
      if (!(keyword in def)) continue;
      const value = def[keyword];
      if (typeof value !== "number" && typeof value !== "string") {
        throw new Error(`${name}.${keyword} is not a limit gen-contract can write`);
      }
      lines.push(`export const ${screaming(name)}_${screaming(keyword)} = ${JSON.stringify(value)};`);
    }
  }
  return `${lines.join("\n")}\n`;
}
const limits = limitsText(schema.$defs);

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

const outputs = [
  [outPath, text, "app/generated/contract.ts"],
  [limitsPath, limits, "app/generated/limits.ts"],
];

if (process.argv.includes("--check")) {
  let stale = false;
  for (const [path, wanted, shown] of outputs) {
    let current = "";
    try {
      current = readFileSync(path, "utf8");
    } catch {
      current = "";
    }
    if (current !== wanted) {
      console.error(`${shown} is stale. Run: pnpm gen:contract`);
      stale = true;
    } else {
      console.log(`${shown} is current`);
    }
  }
  if (stale) process.exit(1);
} else {
  for (const [path, wanted] of outputs) {
    writeFileSync(path, wanted, "utf8");
    console.log(`wrote ${path}`);
  }
}
