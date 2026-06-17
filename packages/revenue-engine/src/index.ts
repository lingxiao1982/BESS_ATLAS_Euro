export interface RevenueInput {
  country_code: string;
  power_mw: number;
  capacity_mwh: number;
  capex_eur_mwh: number;
  grid_connection_cost_eur?: number;
  opex_eur_mw_year: number;
  round_trip_efficiency?: number;
  annual_degradation?: number;
  operating_years?: number;
  debt_ratio?: number;
  interest_rate?: number;
  loan_tenor_years?: number;
  merchant_revenue_eur_mw_year: number;
  tolling_revenue_eur_mw_year?: number;
  discount_rate?: number;
}

export interface RevenueResult {
  power_mw: number;
  capacity_mwh: number;
  total_capex_eur: number;
  annual_revenue_eur: number;
  annual_opex_eur: number;
  ebitda_eur: number;
  npv_eur: number;
  project_irr: number | null;
  equity_irr: number | null;
  payback_years: number | null;
  simplified_dscr: number | null;
  disclaimer: string;
}

function round(value: number, decimals = 2): number {
  const factor = 10 ** decimals;
  return Math.round((value + Number.EPSILON) * factor) / factor;
}

export function validateRevenueInput(input: RevenueInput): void {
  if (input.power_mw <= 0) throw new Error("Power must be greater than zero.");
  if (input.capacity_mwh <= 0) throw new Error("Capacity must be greater than zero.");
  if (input.capex_eur_mwh <= 0) throw new Error("CAPEX must be greater than zero.");
  if (input.opex_eur_mw_year < 0) throw new Error("OPEX cannot be negative.");
  const rte = input.round_trip_efficiency ?? 0.86;
  if (rte <= 0 || rte > 1) throw new Error("RTE must be between 0 and 100%.");
  const debt = input.debt_ratio ?? 0.7;
  if (debt < 0 || debt > 1) throw new Error("Debt ratio must be between 0 and 100%.");
}

function npv(rate: number, cashflows: number[]): number {
  return cashflows.reduce((sum, cf, year) => sum + cf / (1 + rate) ** year, 0);
}

export function irr(cashflows: number[]): number | null {
  if (!(Math.min(...cashflows) < 0 && Math.max(...cashflows) > 0)) return null;
  let low = -0.9;
  let high = 2;
  for (let i = 0; i < 160; i += 1) {
    const mid = (low + high) / 2;
    const value = npv(mid, cashflows);
    if (Math.abs(value) < 1e-7) return round(mid, 4);
    if (npv(low, cashflows) * value <= 0) high = mid;
    else low = mid;
  }
  return round((low + high) / 2, 4);
}

export function calculateRevenue(input: RevenueInput): RevenueResult {
  validateRevenueInput(input);
  const years = input.operating_years ?? 15;
  const degradation = input.annual_degradation ?? 0.025;
  const discount = input.discount_rate ?? 0.08;
  const debtRatio = input.debt_ratio ?? 0.7;
  const interest = input.interest_rate ?? 0.055;
  const tenor = input.loan_tenor_years ?? 12;
  const totalCapex = input.capacity_mwh * input.capex_eur_mwh + (input.grid_connection_cost_eur ?? 0);
  const annualRevenue = input.power_mw * (input.merchant_revenue_eur_mw_year + (input.tolling_revenue_eur_mw_year ?? 0));
  const annualOpex = input.power_mw * input.opex_eur_mw_year;
  const yearOneEbitda = annualRevenue - annualOpex;
  const projectCashflows = [-totalCapex];

  for (let year = 1; year <= years; year += 1) {
    const revenue = annualRevenue * (1 - degradation) ** (year - 1);
    projectCashflows.push(revenue - annualOpex);
  }

  const projectIrr = irr(projectCashflows);
  const projectNpv = npv(discount, projectCashflows);
  const debtPrincipal = totalCapex * debtRatio;
  const annualDebtService = tenor > 0 ? (debtPrincipal * interest) / (1 - (1 + interest) ** -tenor) : 0;
  const equityCashflows = [-totalCapex * (1 - debtRatio)];
  for (let year = 1; year <= years; year += 1) {
    const debtService = year <= tenor ? annualDebtService : 0;
    equityCashflows.push(projectCashflows[year] - debtService);
  }

  let cumulative = -totalCapex;
  let payback: number | null = null;
  for (let year = 1; year < projectCashflows.length; year += 1) {
    const previous = cumulative;
    cumulative += projectCashflows[year];
    if (payback === null && cumulative >= 0) {
      payback = round(year - 1 + -previous / projectCashflows[year], 2);
    }
  }

  return {
    power_mw: input.power_mw,
    capacity_mwh: input.capacity_mwh,
    total_capex_eur: round(totalCapex, 0),
    annual_revenue_eur: round(annualRevenue, 0),
    annual_opex_eur: round(annualOpex, 0),
    ebitda_eur: round(yearOneEbitda, 0),
    npv_eur: round(projectNpv, 0),
    project_irr: projectIrr,
    equity_irr: irr(equityCashflows),
    payback_years: payback,
    simplified_dscr: annualDebtService > 0 ? round(yearOneEbitda / annualDebtService, 2) : null,
    disclaimer: "Preliminary screening estimate only. Not investment advice."
  };
}

export function compareDuration(input: Omit<RevenueInput, "capacity_mwh"> & { durations_h: number[] }): Array<{
  duration_h: number;
  capacity_mwh: number;
  annual_revenue_eur: number;
  project_irr: number | null;
}> {
  return input.durations_h.map((duration) => {
    const result = calculateRevenue({ ...input, capacity_mwh: input.power_mw * duration });
    return {
      duration_h: duration,
      capacity_mwh: result.capacity_mwh,
      annual_revenue_eur: result.annual_revenue_eur,
      project_irr: result.project_irr
    };
  });
}
