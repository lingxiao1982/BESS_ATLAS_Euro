import assert from "node:assert/strict";
import test from "node:test";
import { calculateMarketMetrics } from "../dist/index.js";

test("calculateMarketMetrics computes spreads and threshold counts", () => {
  const prices = [10, -5, 30, 150].map((priceEurMwh, hour) => ({
    timestamp: `2026-01-01T0${hour}:00:00.000Z`,
    countryIso2: "DE",
    biddingZone: "10Y1001A1001A82H",
    priceEurMwh
  }));

  const [metrics] = calculateMarketMetrics(prices, { highPriceThresholdEurMwh: 100 });

  assert.equal(metrics.dailySpreadEurMwh, 155);
  assert.equal(metrics.monthlySpreadEurMwh, 155);
  assert.equal(metrics.negativePriceHours, 1);
  assert.equal(metrics.highPriceHours, 1);
  assert.equal(metrics.averagePriceEurMwh, 46.25);
});
