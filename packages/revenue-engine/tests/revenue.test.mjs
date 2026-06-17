import assert from "node:assert/strict";
import test from "node:test";
import { calculateRevenue, compareDuration, irr, validateRevenueInput } from "../dist/index.js";

const base = {
  country_code: "DE",
  power_mw: 50,
  capacity_mwh: 100,
  capex_eur_mwh: 350000,
  grid_connection_cost_eur: 5000000,
  opex_eur_mw_year: 25000,
  round_trip_efficiency: 0.86,
  annual_degradation: 0.025,
  operating_years: 15,
  debt_ratio: 0.7,
  interest_rate: 0.055,
  loan_tenor_years: 12,
  merchant_revenue_eur_mw_year: 85000,
  tolling_revenue_eur_mw_year: 0,
  discount_rate: 0.08
};

test("valid input produces required outputs", () => {
  const result = calculateRevenue(base);
  assert.equal(result.power_mw, 50);
  assert.equal(result.capacity_mwh, 100);
  assert.ok(result.total_capex_eur > 0);
  assert.ok(result.annual_revenue_eur > 0);
  assert.ok("Preliminary screening estimate only. Not investment advice." === result.disclaimer);
});

test("invalid input raises validation errors", () => {
  assert.throws(() => validateRevenueInput({ ...base, power_mw: 0 }), /Power/);
  assert.throws(() => validateRevenueInput({ ...base, round_trip_efficiency: 1.2 }), /RTE/);
});

test("IRR is deterministic for fixed cashflows", () => {
  assert.equal(irr([-100, 40, 40, 40]), 0.097);
});

test("2h and 4h comparison works", () => {
  const rows = compareDuration({ ...base, durations_h: [2, 4] });
  assert.equal(rows.length, 2);
  assert.equal(rows[0].capacity_mwh, 100);
  assert.equal(rows[1].capacity_mwh, 200);
});
