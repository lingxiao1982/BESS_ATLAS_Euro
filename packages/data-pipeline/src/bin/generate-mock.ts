import { join } from "node:path";
import { writeCsv, writeMockParquet } from "../export.js";
import { generateMockParcels, generateMockPrices } from "../mockData.js";
import { calculateMarketMetrics } from "../metrics.js";

const outputDir = join(process.cwd(), "output", "mock");
const prices = generateMockPrices();
const metrics = calculateMarketMetrics(prices);
const parcels = generateMockParcels();

await writeCsv(join(outputDir, "day_ahead_prices.csv"), prices);
await writeCsv(join(outputDir, "market_metrics.csv"), metrics);
await writeCsv(join(outputDir, "bess_candidate_parcels.csv"), parcels);
await writeMockParquet(join(outputDir, "day_ahead_prices.parquet"), prices);
await writeMockParquet(join(outputDir, "market_metrics.parquet"), metrics);
await writeMockParquet(join(outputDir, "bess_candidate_parcels.parquet"), parcels);

console.log(`Generated ${prices.length} prices, ${metrics.length} metric rows, ${parcels.length} parcels in ${outputDir}`);
