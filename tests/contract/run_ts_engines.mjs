/**
 * 调用 TS scoring/revenue 引擎，输出 JSON 供 Python 契约测试比对。
 *
 * 用法：node tests/contract/run_ts_engines.mjs tests/contract/fixtures/engines.json
 */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { bessSuitabilityScore } from "../../packages/scoring-engine/dist/index.js";
import { calculateRevenue } from "../../packages/revenue-engine/dist/index.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const fixturePath = process.argv[2] ?? path.join(__dirname, "fixtures/engines.json");
const raw = JSON.parse(fs.readFileSync(fixturePath, "utf8"));

const scoring = (raw.scoring ?? []).map((input) => bessSuitabilityScore(input));
const revenue = (raw.revenue ?? []).map((input) => calculateRevenue(input));

process.stdout.write(JSON.stringify({ scoring, revenue }));
