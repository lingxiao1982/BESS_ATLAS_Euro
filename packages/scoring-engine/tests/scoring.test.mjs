import assert from "node:assert/strict";
import test from "node:test";
import { bessSuitabilityScore, DEFAULT_WEIGHTS, marketRevenueScore } from "../dist/index.js";

test("marketRevenueScore is bounded and rewards spreads", () => {
  const low = marketRevenueScore({ averageDailySpreadEurMwh: 50, volatilityIndex: 20 });
  const high = marketRevenueScore({
    averageDailySpreadEurMwh: 160,
    negativePriceHours: 400,
    highPriceHours: 300,
    volatilityIndex: 90
  });
  assert.ok(low >= 0 && low <= 100);
  assert.ok(high > low);
  assert.ok(high <= 100);
});

test("bessSuitabilityScore uses acceptance weights exactly", () => {
  const result = bessSuitabilityScore({
    averageDailySpreadEurMwh: 120,
    negativePriceHours: 200,
    highPriceHours: 150,
    volatilityIndex: 70,
    nearestSubstationDistanceKm: 2,
    possibleVoltageKv: 220,
    areaM2: 42000,
    landUse: "industrial",
    environmentalRestriction: false,
    communitySentimentIndex: 0.2,
    permittingMonths: 12
  });
  const s = result.scores;
  const expected =
    0.25 * s.market_revenue_score +
    0.25 * s.grid_connection_score +
    0.15 * s.land_suitability_score +
    0.15 * s.permitting_risk_score +
    0.1 * s.community_sentiment_score +
    0.1 * s.environmental_constraint_score;

  assert.deepEqual(result.weights, DEFAULT_WEIGHTS);
  assert.equal(s.total_score, Math.round((expected + Number.EPSILON) * 100) / 100);
  assert.ok(result.explanations.length >= 3);
});

test("missing input is deterministic and marked partial", () => {
  const result = bessSuitabilityScore({ averageDailySpreadEurMwh: 95 });
  assert.equal(result.data_quality, "partial");
  for (const value of Object.values(result.scores)) assert.ok(value >= 0 && value <= 100);
});
