export interface MarketRevenueInput {
  averageDailySpreadEurMwh?: number;
  negativePriceHours?: number;
  highPriceHours?: number;
  volatilityIndex?: number;
}

export interface SiteScoringInput extends MarketRevenueInput {
  nearestSubstationDistanceKm?: number;
  possibleVoltageKv?: number;
  areaM2?: number;
  landUse?: "industrial" | "agricultural" | "brownfield" | "mixed";
  environmentalRestriction?: boolean;
  communitySentimentIndex?: number;
  permittingMonths?: number;
}

export interface ScoreObject {
  market_revenue_score: number;
  grid_connection_score: number;
  land_suitability_score: number;
  permitting_risk_score: number;
  community_sentiment_score: number;
  environmental_constraint_score: number;
  total_score: number;
}

export const DEFAULT_WEIGHTS = {
  market_revenue_score: 0.25,
  grid_connection_score: 0.25,
  land_suitability_score: 0.15,
  permitting_risk_score: 0.15,
  community_sentiment_score: 0.1,
  environmental_constraint_score: 0.1
} as const;

function clamp(value: number, min = 0, max = 100): number {
  return Math.min(max, Math.max(min, value));
}

function round(value: number, decimals = 2): number {
  const factor = 10 ** decimals;
  return Math.round((value + Number.EPSILON) * factor) / factor;
}

function scale(value: number, low: number, high: number): number {
  if (high === low) return 50;
  return clamp(((value - low) / (high - low)) * 100);
}

function inverseScale(value: number, low: number, high: number): number {
  return 100 - scale(value, low, high);
}

export function marketRevenueScore(input: MarketRevenueInput): number {
  const spread = scale(input.averageDailySpreadEurMwh ?? 0, 40, 180);
  const negative = scale(input.negativePriceHours ?? 0, 0, 450);
  const high = scale(input.highPriceHours ?? 0, 0, 450);
  const volatility = scale(input.volatilityIndex ?? 0, 20, 95);
  return round(0.45 * spread + 0.2 * negative + 0.15 * high + 0.2 * volatility);
}

export function gridConnectionScore(input: SiteScoringInput): number {
  const distance = inverseScale(input.nearestSubstationDistanceKm ?? 20, 0, 20);
  const voltage = scale(input.possibleVoltageKv ?? 50, 50, 380);
  return round(0.65 * distance + 0.35 * voltage);
}

export function landSuitabilityScore(input: SiteScoringInput): number {
  const areaHa = (input.areaM2 ?? 0) / 10000;
  const areaScore = scale(areaHa, 1, 6);
  const landUseScore = {
    industrial: 100,
    brownfield: 92,
    mixed: 68,
    agricultural: 45
  }[input.landUse ?? "mixed"];
  return round(0.45 * areaScore + 0.55 * landUseScore);
}

export function permittingRiskScore(input: SiteScoringInput): number {
  return round(inverseScale(input.permittingMonths ?? 18, 6, 30));
}

export function communitySentimentScore(input: SiteScoringInput): number {
  const normalized = ((input.communitySentimentIndex ?? 0) + 1) / 2;
  const landBonus = input.landUse === "industrial" || input.landUse === "brownfield" ? 8 : 0;
  return round(clamp(normalized * 100 + landBonus));
}

export function environmentalConstraintScore(input: SiteScoringInput): number {
  return input.environmentalRestriction ? 35 : 90;
}

export function bessSuitabilityScore(input: SiteScoringInput): {
  scores: ScoreObject;
  weights: typeof DEFAULT_WEIGHTS;
  explanations: string[];
  data_quality: "complete" | "partial";
} {
  const scoresWithoutTotal = {
    market_revenue_score: marketRevenueScore(input),
    grid_connection_score: gridConnectionScore(input),
    land_suitability_score: landSuitabilityScore(input),
    permitting_risk_score: permittingRiskScore(input),
    community_sentiment_score: communitySentimentScore(input),
    environmental_constraint_score: environmentalConstraintScore(input)
  };
  const total = round(
    scoresWithoutTotal.market_revenue_score * DEFAULT_WEIGHTS.market_revenue_score +
      scoresWithoutTotal.grid_connection_score * DEFAULT_WEIGHTS.grid_connection_score +
      scoresWithoutTotal.land_suitability_score * DEFAULT_WEIGHTS.land_suitability_score +
      scoresWithoutTotal.permitting_risk_score * DEFAULT_WEIGHTS.permitting_risk_score +
      scoresWithoutTotal.community_sentiment_score * DEFAULT_WEIGHTS.community_sentiment_score +
      scoresWithoutTotal.environmental_constraint_score * DEFAULT_WEIGHTS.environmental_constraint_score
  );
  const requiredKeys: Array<keyof SiteScoringInput> = [
    "averageDailySpreadEurMwh",
    "negativePriceHours",
    "highPriceHours",
    "volatilityIndex",
    "nearestSubstationDistanceKm",
    "possibleVoltageKv",
    "areaM2",
    "landUse",
    "environmentalRestriction",
    "communitySentimentIndex",
    "permittingMonths"
  ];
  const missing = requiredKeys.some((key) => input[key] === undefined);

  return {
    scores: { ...scoresWithoutTotal, total_score: total },
    weights: DEFAULT_WEIGHTS,
    explanations: [
      "Market score reflects day-ahead spread, negative/high price hours and volatility.",
      "Grid score reflects substation distance and possible voltage level.",
      "Environmental score is reduced when restrictions are flagged."
    ],
    data_quality: missing ? "partial" : "complete"
  };
}
