import assert from "node:assert/strict";
import test from "node:test";
import { calculateBessRevenue } from "../dist/index.js";

const marketMetrics = {
  countryIso2: "NL",
  biddingZone: "10YNL----------L",
  date: "2026-01-01",
  dailySpreadEurMwh: 120,
  monthlySpreadEurMwh: 220,
  negativePriceHours: 1,
  highPriceHours: 2,
  volatilityIndex: 85,
  averagePriceEurMwh: 68
};

test("4h BESS model produces higher energy and revenue than 2h for same MW", () => {
  const base = {
    countryIso2: "NL",
    powerMw: 50,
    roundTripEfficiency: 0.88,
    cycleAvailability: 0.8,
    capexEurPerMw: 600000,
    opexEurPerMwY: 15000,
    projectLifeYears: 15,
    discountRatePercent: 8,
    degradationPercentY: 1.5,
    marketMetrics
  };
  const twoHour = calculateBessRevenue({ ...base, durationHours: 2 });
  const fourHour = calculateBessRevenue({ ...base, durationHours: 4 });

  assert.equal(twoHour.energyMwh, 100);
  assert.equal(fourHour.energyMwh, 200);
  assert.ok(fourHour.annualArbitrageRevenueEur > twoHour.annualArbitrageRevenueEur);
});
