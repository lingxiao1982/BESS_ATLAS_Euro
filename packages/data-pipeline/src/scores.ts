import { clamp, round } from "./utils.js";
import type { MarketMetrics, ScoreBreakdown, SiteInputs } from "./types.js";

export function marketRevenueScore(metrics: MarketMetrics): number {
  const spreadScore = clamp((metrics.dailySpreadEurMwh / 180) * 45);
  const monthlySpreadScore = clamp((metrics.monthlySpreadEurMwh / 260) * 20);
  const scarcityScore = clamp(metrics.highPriceHours * 4, 0, 15);
  const negativeScore = clamp(metrics.negativePriceHours * 3, 0, 10);
  const volatilityScore = clamp((metrics.volatilityIndex / 120) * 10);
  return round(spreadScore + monthlySpreadScore + scarcityScore + negativeScore + volatilityScore);
}

export function gridConnectionScore(site: SiteInputs): number {
  const distanceScore = clamp(45 - site.nearestSubstationKm * 7);
  const voltageScore = clamp((site.substationVoltageKv / 380) * 20, 5, 20);
  const capacityScore = clamp((site.availableCapacityMw / 100) * 25);
  const congestionPenalty = site.gridCongestion === "high" ? 20 : site.gridCongestion === "medium" ? 10 : 0;
  return round(clamp(distanceScore + voltageScore + capacityScore + 10 - congestionPenalty));
}

export function landSuitabilityScore(site: SiteInputs): number {
  const landUseBase = {
    brownfield: 38,
    industrial: 34,
    mixed: 26,
    agricultural: 18
  }[site.landUse];
  const areaScore = clamp((site.areaHa / 20) * 25);
  const slopeScore = clamp(20 - site.slopePercent * 2);
  const floodPenalty = site.floodRisk === "high" ? 18 : site.floodRisk === "medium" ? 8 : 0;
  return round(clamp(landUseBase + areaScore + slopeScore + 17 - floodPenalty));
}

export function permittingRiskScore(site: SiteInputs): number {
  const timelineScore = clamp(45 - site.permittingMonths * 1.8);
  const zoningScore = site.zoningFit === "strong" ? 30 : site.zoningFit === "moderate" ? 18 : 6;
  const countryAdjustment = site.countryIso2 === "DE" ? 8 : site.countryIso2 === "NL" ? 5 : 3;
  return round(clamp(timelineScore + zoningScore + countryAdjustment + 12));
}

export function communitySentimentScore(site: SiteInputs): number {
  const support = clamp(site.localSupportIndex);
  const landUseBonus = site.landUse === "brownfield" || site.landUse === "industrial" ? 8 : 0;
  const densityProxyPenalty = site.region.toLowerCase().includes("randstad") ? 8 : 0;
  return round(clamp(support + landUseBonus - densityProxyPenalty));
}

export function environmentalConstraintScore(site: SiteInputs): number {
  const severityPenalty = site.environmentalSeverity === "high" ? 35 : site.environmentalSeverity === "medium" ? 18 : 4;
  const protectedAreaPenalty = clamp((3 - site.protectedAreaKm) * 8, 0, 24);
  const floodPenalty = site.floodRisk === "high" ? 18 : site.floodRisk === "medium" ? 8 : 0;
  return round(clamp(100 - severityPenalty - protectedAreaPenalty - floodPenalty));
}

export function bessSuitabilityScore(site: SiteInputs): ScoreBreakdown {
  const grid = gridConnectionScore(site);
  const land = landSuitabilityScore(site);
  const regulatory = permittingRiskScore(site);
  const market = marketRevenueScore(site.marketMetrics);
  const community = communitySentimentScore(site);
  const environmental = environmentalConstraintScore(site);
  const overall = round(
    grid * 0.24 +
      land * 0.16 +
      regulatory * 0.14 +
      market * 0.24 +
      community * 0.08 +
      environmental * 0.14
  );

  return { grid, land, regulatory, market, community, environmental, overall };
}
