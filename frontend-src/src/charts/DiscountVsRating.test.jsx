import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { DiscountVsRating, toDiscountData } from "./DiscountVsRating";

describe("DiscountVsRating", () => {
  it("converts API rows to numeric chart points", () => {
    expect(
      toDiscountData([
        { rating: 4.5, avg_discount_percent: "20.50", count: 2 },
        { rating: 4.9, avg_discount_percent: "35.00", count: 7 },
      ]),
    ).toEqual([
      { rating: 4.5, discount: 20.5, count: 2 },
      { rating: 4.9, discount: 35, count: 7 },
    ]);
  });

  it("shows a placeholder without data", () => {
    render(<DiscountVsRating rows={[]} />);

    expect(screen.getByText("Нет данных")).toBeInTheDocument();
  });
});
