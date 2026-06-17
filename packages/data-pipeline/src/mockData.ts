import { BIDDING_ZONES } from "./entsoe.js";
import { calculateMarketMetrics } from "./metrics.js";
import { calculateBessRevenue } from "./revenueModel.js";
import { bessSuitabilityScore } from "./scores.js";
import type { CountryIso2, ParcelOutput, PricePoint, SiteInputs } from "./types.js";

const countries: CountryIso2[] = ["DE", "NL", "BE", "AT"];

export function generateMockPrices(): PricePoint[] {
  const start = new Date("2026-01-01T00:00:00.000Z");
  const result: PricePoint[] = [];

  countries.forEach((country, countryIndex) => {
    for (let day = 0; day < 31; day += 1) {
      for (let hour = 0; hour < 24; hour += 1) {
        const timestamp = new Date(start);
        timestamp.setUTCDate(start.getUTCDate() + day);
        timestamp.setUTCHours(hour);
        const solarDip = hour >= 11 && hour <= 15 ? -45 - countryIndex * 3 : 0;
        const eveningPeak = hour >= 18 && hour <= 21 ? 80 + countryIndex * 8 : 0;
        const weekly = day % 7 === 6 ? -15 : 0;
        const base = 72 + countryIndex * 5 + Math.sin((hour / 24) * Math.PI * 2) * 18;
        result.push({
          timestamp: timestamp.toISOString(),
          countryIso2: country,
          biddingZone: BIDDING_ZONES[country],
          priceEurMwh: Math.round(base + solarDip + eveningPeak + weekly)
        });
      }
    }
  });

  return result;
}

export function generateMockSites(): SiteInputs[] {
  const metrics = calculateMarketMetrics(generateMockPrices());
  const latestMetric = (country: CountryIso2) => metrics.find((metric) => metric.countryIso2 === country)!;

  return [
    {
      id: "DE-BB-001",
      name: "Brandenburg Grid Edge",
      countryIso2: "DE",
      region: "Brandenburg",
      lat: 52.412,
      lng: 13.92,
      areaHa: 18,
      landUse: "brownfield",
      nearestSubstationKm: 1.8,
      substationVoltageKv: 380,
      availableCapacityMw: 85,
      gridCongestion: "medium",
      slopePercent: 1.5,
      floodRisk: "low",
      permittingMonths: 18,
      zoningFit: "strong",
      localSupportIndex: 66,
      protectedAreaKm: 5.4,
      environmentalSeverity: "low",
      marketMetrics: latestMetric("DE")
    },
    {
      id: "NL-GE-001",
      name: "Gelderland Flex Hub",
      countryIso2: "NL",
      region: "Gelderland",
      lat: 51.984,
      lng: 5.912,
      areaHa: 12,
      landUse: "industrial",
      nearestSubstationKm: 2.4,
      substationVoltageKv: 150,
      availableCapacityMw: 55,
      gridCongestion: "high",
      slopePercent: 0.8,
      floodRisk: "medium",
      permittingMonths: 16,
      zoningFit: "moderate",
      localSupportIndex: 58,
      protectedAreaKm: 3.2,
      environmentalSeverity: "medium",
      marketMetrics: latestMetric("NL")
    },
    {
      id: "BE-FL-001",
      name: "Flanders Brownfield",
      countryIso2: "BE",
      region: "Flanders",
      lat: 51.092,
      lng: 4.35,
      areaHa: 9,
      landUse: "brownfield",
      nearestSubstationKm: 1.1,
      substationVoltageKv: 220,
      availableCapacityMw: 45,
      gridCongestion: "medium",
      slopePercent: 1.2,
      floodRisk: "low",
      permittingMonths: 20,
      zoningFit: "moderate",
      localSupportIndex: 61,
      protectedAreaKm: 4.1,
      environmentalSeverity: "low",
      marketMetrics: latestMetric("BE")
    },
    {
      id: "AT-NO-001",
      name: "Lower Austria Storage Site",
      countryIso2: "AT",
      region: "Lower Austria",
      lat: 48.174,
      lng: 15.62,
      areaHa: 16,
      landUse: "mixed",
      nearestSubstationKm: 3.8,
      substationVoltageKv: 220,
      availableCapacityMw: 62,
      gridCongestion: "low",
      slopePercent: 3.1,
      floodRisk: "low",
      permittingMonths: 14,
      zoningFit: "strong",
      localSupportIndex: 69,
      protectedAreaKm: 6.8,
      environmentalSeverity: "low",
      marketMetrics: latestMetric("AT")
    }
  ];
}

export function generateMockParcels(): ParcelOutput[] {
  return generateMockSites().map((site) => {
    const scores = bessSuitabilityScore(site);
    const common = {
      countryIso2: site.countryIso2,
      powerMw: Math.max(10, Math.round(site.areaHa * 4)),
      roundTripEfficiency: 0.88,
      cycleAvailability: 0.78,
      capexEurPerMw: 620000,
      opexEurPerMwY: 17000,
      projectLifeYears: 15,
      discountRatePercent: 8,
      degradationPercentY: 1.5,
      marketMetrics: site.marketMetrics
    };
    const revenue2h = calculateBessRevenue({ ...common, durationHours: 2 });
    const revenue4h = calculateBessRevenue({ ...common, durationHours: 4 });

    return {
      id: site.id,
      name: site.name,
      countryIso2: site.countryIso2,
      region: site.region,
      centroid: { lat: site.lat, lng: site.lng },
      areaHa: site.areaHa,
      landUse: site.landUse,
      scores,
      nearestSubstationKm: site.nearestSubstationKm,
      substationVoltageKv: site.substationVoltageKv,
      gridOperator: site.countryIso2 === "DE" ? "50Hertz" : site.countryIso2 === "NL" ? "TenneT NL" : site.countryIso2 === "BE" ? "Elia" : "APG",
      status: scores.overall >= 70 ? "screening" : scores.overall >= 58 ? "candidate" : "rejected",
      estimatedPowerMw: common.powerMw,
      estimatedEnergyMwh: common.powerMw * 4,
      revenue2h,
      revenue4h
    };
  });
}
