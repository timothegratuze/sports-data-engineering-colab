// Prépare les entrées du dashboard Evidence (aucune n'est versionnée) :
//  1. la base DuckDB des marts exportée par l'asset Dagster `marts_export` -> sources/endurance/ ;
//  2. la documentation dbt (dbt docs generate) -> static/dbt/, publiée avec le site.
// MARTS_DIR (défaut ../data/marts) et DBT_TARGET_DIR (défaut ../dbt/target) sont relatifs au dashboard.
import { copyFileSync, existsSync, mkdirSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const martsDir = resolve(process.env.MARTS_DIR ?? join(root, "..", "data", "marts"));
const dbtTarget = resolve(process.env.DBT_TARGET_DIR ?? join(root, "..", "dbt", "target"));

// 1. Marts
const martsDb = join(martsDir, "endurance.duckdb");
if (!existsSync(martsDb)) {
  console.error(`Base des marts introuvable : ${martsDb}`);
  console.error("Lancer d'abord le pipeline (job Dagster endurance_pipeline) pour produire les marts.");
  process.exit(1);
}
const sourceDb = join(root, "sources", "endurance", "endurance.duckdb");
copyFileSync(martsDb, sourceDb);
console.log(`Marts : ${martsDb} -> ${sourceDb}`);

// 2. Documentation dbt (site statique : index.html + manifest.json + catalog.json)
const docsDir = join(root, "static", "dbt");
mkdirSync(docsDir, { recursive: true });
const docFiles = ["index.html", "manifest.json", "catalog.json"];
if (docFiles.every((f) => existsSync(join(dbtTarget, f)))) {
  for (const f of docFiles) copyFileSync(join(dbtTarget, f), join(docsDir, f));
  console.log(`Documentation dbt : ${dbtTarget} -> ${docsDir}`);
} else {
  writeFileSync(
    join(docsDir, "index.html"),
    "<!doctype html><meta charset=utf-8><title>Documentation dbt</title>" +
      "<p>Documentation non générée : lancer <code>dbt docs generate</code> dans le dossier dbt du projet 05.</p>",
  );
  console.log("Documentation dbt absente : page provisoire écrite dans static/dbt/");
}
