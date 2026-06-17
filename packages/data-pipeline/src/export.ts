import { mkdir, writeFile } from "node:fs/promises";
import { dirname } from "node:path";

type Row = Record<string, unknown>;
type ExportableRow = object;

function flatten(row: Row, prefix = ""): Row {
  return Object.entries(row).reduce<Row>((acc, [key, value]) => {
    const nextKey = prefix ? `${prefix}.${key}` : key;
    if (value && typeof value === "object" && !Array.isArray(value)) {
      Object.assign(acc, flatten(value as Row, nextKey));
    } else {
      acc[nextKey] = value;
    }
    return acc;
  }, {});
}

function escapeCsv(value: unknown): string {
  if (value === null || value === undefined) return "";
  const text = String(value);
  return /[",\n\r]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
}

export async function writeCsv(path: string, rows: ExportableRow[]): Promise<void> {
  await mkdir(dirname(path), { recursive: true });
  const flattened = rows.map((row) => flatten(row as Row));
  const headers = [...new Set(flattened.flatMap((row) => Object.keys(row)))];
  const lines = [headers.join(","), ...flattened.map((row) => headers.map((header) => escapeCsv(row[header])).join(","))];
  await writeFile(path, `${lines.join("\n")}\n`, "utf8");
}

export async function writeMockParquet(path: string, rows: ExportableRow[]): Promise<void> {
  await mkdir(dirname(path), { recursive: true });
  const payload = {
    format: "mock-parquet",
    note: "Schema-stable mock artifact for frontend/backend integration. Replace with Apache Parquet writer when a parquet dependency is added.",
    rowCount: rows.length,
    rows
  };
  await writeFile(path, JSON.stringify(payload, null, 2), "utf8");
}
