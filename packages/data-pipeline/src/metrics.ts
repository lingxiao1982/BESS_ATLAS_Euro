import { mean, round, standardDeviation } from "./utils.js";
import type { MarketMetrics, PricePoint } from "./types.js";

export interface MetricOptions {
  highPriceThresholdEurMwh?: number;
}

function monthKey(timestamp: string): string {
  return timestamp.slice(0, 7);
}

function dateKey(timestamp: string): string {
  return timestamp.slice(0, 10);
}

export function calculateMarketMetrics(
  prices: PricePoint[],
  options: MetricOptions = {}
): MarketMetrics[] {
  const threshold = options.highPriceThresholdEurMwh ?? 150;
  const byCountryMonth = new Map<string, PricePoint[]>();

  for (const point of prices) {
    const key = `${point.countryIso2}-${monthKey(point.timestamp)}`;
    byCountryMonth.set(key, [...(byCountryMonth.get(key) ?? []), point]);
  }

  const monthlySpread = new Map<string, number>();
  for (const [key, points] of byCountryMonth.entries()) {
    const values = points.map((point) => point.priceEurMwh);
    monthlySpread.set(key, Math.max(...values) - Math.min(...values));
  }

  const byCountryDay = new Map<string, PricePoint[]>();
  for (const point of prices) {
    const key = `${point.countryIso2}-${dateKey(point.timestamp)}`;
    byCountryDay.set(key, [...(byCountryDay.get(key) ?? []), point]);
  }

  return [...byCountryDay.entries()]
    .map(([key, points]) => {
      const [countryIso2, date] = key.split(/-(?=\d{4}-\d{2}-\d{2}$)/) as [
        MarketMetrics["countryIso2"],
        string
      ];
      const values = points.map((point) => point.priceEurMwh);
      const avg = mean(values);
      const volatility = avg === 0 ? standardDeviation(values) : standardDeviation(values) / Math.abs(avg);

      return {
        countryIso2,
        biddingZone: points[0].biddingZone,
        date,
        dailySpreadEurMwh: round(Math.max(...values) - Math.min(...values)),
        monthlySpreadEurMwh: round(monthlySpread.get(`${countryIso2}-${date.slice(0, 7)}`) ?? 0),
        negativePriceHours: points.filter((point) => point.priceEurMwh < 0).length,
        highPriceHours: points.filter((point) => point.priceEurMwh >= threshold).length,
        volatilityIndex: round(volatility * 100),
        averagePriceEurMwh: round(avg)
      };
    })
    .sort((a, b) => `${a.countryIso2}-${a.date}`.localeCompare(`${b.countryIso2}-${b.date}`));
}
