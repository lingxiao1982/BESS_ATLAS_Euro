import assert from "node:assert/strict";
import test from "node:test";
import { bessSuitabilityScore, marketRevenueScore } from "../dist/index.js";

const marketMetrics = {
  countryIso2: "DE",
  biddingZone: "10Y1001A1001A82H",
  date: "2026-01-01",
  dailySpreadEurMwh: 160,
  monthlySpreadEurMwh: 240,
  negativePriceHours: 2,
  highPriceHours: 3,
  volatilityIndex: 90,
  averagePriceEurMwh: 75
};

test("marketRevenueScore stays inside 0-100 and rewards volatile spread", () => {
  const score = marketRevenueScore(marketMetrics);
  assert.ok(score > 70);
  assert.ok(score <= 100);
});

test("bessSuitabilityScore returns all score dimensions", () => {
  const scores = bessSuitabilityScore({
    id: "DE-BB-001",
    name: "Test",
    countryIso2: "DE",
    region: "Brandenburg",
    lat: 52,
    lng: 13,
    areaHa: 18,
    landUse: "brownfield",
    nearestSubstationKm: 1.5,
    substationVoltageKv: 380,
    availableCapacityMw: 80,
    gridCongestion: "low",
    slopePercent: 1,
    floodRisk: "low",
    permittingMonths: 14,
    zoningFit: "strong",
    localSupportIndex: 70,
    protectedAreaKm: 5,
    environmentalSeverity: "low",
    marketMetrics
  });

  for (const value of Object.values(scores)) {
    assert.ok(value >= 0);
    assert.ok(value <= 100);
  }
  assert.ok(scores.overall > 70);
});
