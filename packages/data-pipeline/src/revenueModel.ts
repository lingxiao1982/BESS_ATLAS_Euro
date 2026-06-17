import { round } from "./utils.js";
import type { RevenueModelInput, RevenueModelResult } from "./types.js";

export function calculateBessRevenue(input: RevenueModelInput): RevenueModelResult {
  const energyMwh = input.powerMw * input.durationHours;
  const usableDailySpread = Math.max(0, input.marketMetrics.dailySpreadEurMwh * input.roundTripEfficiency);
  const cycleCount = 365 * input.cycleAvailability;
  const annualArbitrageRevenueEur = usableDailySpread * energyMwh * cycleCount;
  const annualOpexEur = input.opexEurPerMwY * input.powerMw;
  const annualGrossMarginEur = annualArbitrageRevenueEur - annualOpexEur;
  const totalCapexEur = input.capexEurPerMw * input.powerMw;
  const discountRate = input.discountRatePercent / 100;
  const degradation = input.degradationPercentY / 100;

  let npv = -totalCapexEur;
  let cumulative = -totalCapexEur;
  let paybackYears: number | null = null;
  let discountedEnergy = 0;

  for (let year = 1; year <= input.projectLifeYears; year += 1) {
    const degradationFactor = (1 - degradation) ** (year - 1);
    const revenue = annualArbitrageRevenueEur * degradationFactor;
    const net = revenue - annualOpexEur;
    const discounted = net / (1 + discountRate) ** year;
    npv += discounted;
    cumulative += net;
    discountedEnergy += (energyMwh * cycleCount * degradationFactor) / (1 + discountRate) ** year;
    if (paybackYears === null && cumulative >= 0) paybackYears = year;
  }

  return {
    durationHours: input.durationHours,
    energyMwh: round(energyMwh),
    annualArbitrageRevenueEur: round(annualArbitrageRevenueEur, 0),
    annualGrossMarginEur: round(annualGrossMarginEur, 0),
    annualOpexEur: round(annualOpexEur, 0),
    totalCapexEur: round(totalCapexEur, 0),
    npvEur: round(npv, 0),
    paybackYears,
    lcoeEurMwh: round(totalCapexEur / Math.max(1, discountedEnergy))
  };
}
