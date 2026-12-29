import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { PriceHistogram, toHistogramData } from "./PriceHistogram";

describe("PriceHistogram", () => {
  it("labels bins with formatted price ranges", () => {
    const data = toHistogramData([
      { range_start: "0.00", range_end: "1000.00", count: 3 },
      { range_start: "1000.00", range_end: "2000.00", count: 0 },
    ]);

    expect(data.map((d) => d.name.replace(/\s/g, " "))).toEqual([
      "0–1 000",
      "1 000–2 000",
    ]);
    expect(data.map((d) => d.count)).toEqual([3, 0]);
  });

  it("shows a placeholder without data", () => {
    render(<PriceHistogram bins={[]} />);

    expect(screen.getByText("Распределение цен")).toBeInTheDocument();
    expect(screen.getByText("Нет данных")).toBeInTheDocument();
  });
});
