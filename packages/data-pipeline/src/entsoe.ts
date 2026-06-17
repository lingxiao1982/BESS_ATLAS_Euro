import type { CountryIso2, EntsoeBiddingZone, PricePoint } from "./types.js";

export const BIDDING_ZONES: Record<CountryIso2, EntsoeBiddingZone> = {
  DE: "10Y1001A1001A82H",
  NL: "10YNL----------L",
  BE: "10YBE----------2",
  AT: "10YAT-APG------L"
};

export interface FetchDayAheadPricesOptions {
  securityToken: string;
  countryIso2: CountryIso2;
  start: Date;
  end: Date;
  fetchImpl?: typeof fetch;
}

function entsoeDate(date: Date): string {
  return date.toISOString().replace(/[-:]/g, "").replace(/\.\d{3}Z$/, "Z");
}

export function buildDayAheadPricesUrl(options: FetchDayAheadPricesOptions): string {
  const zone = BIDDING_ZONES[options.countryIso2];
  const params = new URLSearchParams({
    securityToken: options.securityToken,
    documentType: "A44",
    in_Domain: zone,
    out_Domain: zone,
    periodStart: entsoeDate(options.start),
    periodEnd: entsoeDate(options.end)
  });

  return `https://web-api.tp.entsoe.eu/api?${params.toString()}`;
}

export async function fetchDayAheadPrices(
  options: FetchDayAheadPricesOptions
): Promise<PricePoint[]> {
  const fetcher = options.fetchImpl ?? fetch;
  const response = await fetcher(buildDayAheadPricesUrl(options));
  if (!response.ok) {
    throw new Error(`ENTSO-E request failed with HTTP ${response.status}`);
  }
  return parseEntsoeDayAheadXml(await response.text(), options.countryIso2);
}

export function parseEntsoeDayAheadXml(xml: string, countryIso2: CountryIso2): PricePoint[] {
  const zone = BIDDING_ZONES[countryIso2];
  const points: PricePoint[] = [];
  const periodMatches = xml.matchAll(/<Period>([\s\S]*?)<\/Period>/g);

  for (const periodMatch of periodMatches) {
    const period = periodMatch[1];
    const start = period.match(/<timeInterval>\s*<start>(.*?)<\/start>/)?.[1];
    const resolution = period.match(/<resolution>(.*?)<\/resolution>/)?.[1] ?? "PT60M";
    if (!start) continue;

    const minutes = resolution === "PT15M" ? 15 : resolution === "PT30M" ? 30 : 60;
    const pointMatches = period.matchAll(/<Point>([\s\S]*?)<\/Point>/g);

    for (const pointMatch of pointMatches) {
      const point = pointMatch[1];
      const position = Number(point.match(/<position>(.*?)<\/position>/)?.[1]);
      const price = Number(point.match(/<price\.amount>(.*?)<\/price\.amount>/)?.[1]);
      if (!Number.isFinite(position) || !Number.isFinite(price)) continue;

      const timestamp = new Date(start);
      timestamp.setUTCMinutes(timestamp.getUTCMinutes() + (position - 1) * minutes);
      points.push({
        timestamp: timestamp.toISOString(),
        countryIso2,
        biddingZone: zone,
        priceEurMwh: price
      });
    }
  }

  return points.sort((a, b) => a.timestamp.localeCompare(b.timestamp));
}
