export type CountryIso2 = "DE" | "NL" | "BE" | "AT";

export type EntsoeBiddingZone =
  | "10Y1001A1001A82H"
  | "10YNL----------L"
  | "10YBE----------2"
  | "10YAT-APG------L";

export interface PricePoint {
  timestamp: string;
  countryIso2: CountryIso2;
  biddingZone: EntsoeBiddingZone;
  priceEurMwh: number;
}

export interface MarketMetrics {
  countryIso2: CountryIso2;
  biddingZone: EntsoeBiddingZone;
  date: string;
  dailySpreadEurMwh: number;
  monthlySpreadEurMwh: number;
  negativePriceHours: number;
  highPriceHours: number;
  volatilityIndex: number;
  averagePriceEurMwh: number;
}

export interface SiteInputs {
  id: string;
  name: string;
  countryIso2: CountryIso2;
  region: string;
  lat: number;
  lng: number;
  areaHa: number;
  landUse: "industrial" | "agricultural" | "brownfield" | "mixed";
  nearestSubstationKm: number;
  substationVoltageKv: number;
  availableCapacityMw: number;
  gridCongestion: "low" | "medium" | "high";
  slopePercent: number;
  floodRisk: "low" | "medium" | "high";
  permittingMonths: number;
  zoningFit: "strong" | "moderate" | "weak";
  localSupportIndex: number;
  protectedAreaKm: number;
  environmentalSeverity: "low" | "medium" | "high";
  marketMetrics: MarketMetrics;
}

export interface ScoreBreakdown {
  grid: number;
  land: number;
  regulatory: number;
  market: number;
  community: number;
  environmental: number;
  overall: number;
}

export interface RevenueModelInput {
  countryIso2: CountryIso2;
  powerMw: number;
  durationHours: 2 | 4;
  roundTripEfficiency: number;
  cycleAvailability: number;
  capexEurPerMw: number;
  opexEurPerMwY: number;
  projectLifeYears: number;
  discountRatePercent: number;
  degradationPercentY: number;
  marketMetrics: MarketMetrics;
}

export interface RevenueModelResult {
  durationHours: 2 | 4;
  energyMwh: number;
  annualArbitrageRevenueEur: number;
  annualGrossMarginEur: number;
  annualOpexEur: number;
  totalCapexEur: number;
  npvEur: number;
  paybackYears: number | null;
  lcoeEurMwh: number;
}

export interface ParcelOutput {
  id: string;
  name: string;
  countryIso2: CountryIso2;
  region: string;
  centroid: { lat: number; lng: number };
  areaHa: number;
  landUse: SiteInputs["landUse"];
  scores: ScoreBreakdown;
  nearestSubstationKm: number;
  substationVoltageKv: number;
  gridOperator: string;
  status: "candidate" | "screening" | "due_diligence" | "rejected";
  estimatedPowerMw: number;
  estimatedEnergyMwh: number;
  revenue2h: RevenueModelResult;
  revenue4h: RevenueModelResult;
}
