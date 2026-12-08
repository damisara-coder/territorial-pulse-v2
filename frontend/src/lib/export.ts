/**
 * Export des résultats affichés : CSV (données exactes servies par l'API) et PNG (image du graphique).
 */

export type CsvValue = string | number | boolean | null | undefined;

/** CSV au format attendu par Excel en français : séparateur « ; », virgule décimale, BOM UTF-8. */
export function toCsv(headers: readonly string[], rows: ReadonlyArray<ReadonlyArray<CsvValue>>): string {
  const cell = (value: CsvValue): string => {
    if (value === null || value === undefined) return "";
    const text = typeof value === "number" ? String(value).replace(".", ",") : String(value);
    return /[";\n\r]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
  };
  const lines = [headers, ...rows].map((line) => line.map(cell).join(";"));
  return `﻿${lines.join("\r\n")}\r\n`;
}

export function slugify(text: string): string {
  return text
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "");
}

function download(href: string, filename: string): void {
  const link = document.createElement("a");
  link.href = href;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
}

export function downloadCsv(filename: string, csv: string): void {
  const url = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }));
  download(url, filename);
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/** Image PNG d'un élément de la page (graphique et sa légende), sur le fond de l'application. */
export async function downloadPng(node: HTMLElement, filename: string): Promise<void> {
  const { toPng } = await import("html-to-image");
  const background = getComputedStyle(document.documentElement).getPropertyValue("--color-paper").trim() || "#101827";
  const dataUrl = await toPng(node, {
    backgroundColor: background,
    pixelRatio: 2,
    cacheBust: true,
    // Les boutons d'export ne figurent pas sur l'image.
    filter: (element: HTMLElement) => !(element instanceof HTMLElement && element.dataset.exportIgnore !== undefined),
  });
  download(dataUrl, filename);
}
