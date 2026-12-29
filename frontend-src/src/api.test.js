import { describe, expect, it } from "vitest";

import { buildFilterParams } from "./api";

const EMPTY = { priceRange: null, minRating: 0, minReviews: 0, search: "" };

describe("buildFilterParams", () => {
  it("omits unset filters", () => {
    expect(buildFilterParams(EMPTY)).toEqual({});
  });

  it("maps every filter to API params", () => {
    expect(
      buildFilterParams({
        priceRange: [100, 900],
        minRating: 4.5,
        minReviews: 10,
        search: "  ноутбук ",
      }),
    ).toEqual({
      min_price: 100,
      max_price: 900,
      min_rating: 4.5,
      min_reviews: 10,
      search: "ноутбук",
    });
  });
});
