import axios from "axios";

const client = axios.create({ baseURL: "/api" });

/** Convert UI filters into API query params, dropping empty values. */
export function buildFilterParams({ priceRange, minRating, minReviews, search }) {
  const params = {};
  if (priceRange) {
    params.min_price = priceRange[0];
    params.max_price = priceRange[1];
  }
  if (minRating > 0) params.min_rating = minRating;
  if (minReviews > 0) params.min_reviews = minReviews;
  if (search.trim()) params.search = search.trim();
  return params;
}

export async function fetchProducts(params, signal) {
  const { data } = await client.get("/products/", { params, signal });
  return data;
}

export async function fetchStats(params, signal) {
  const { data } = await client.get("/products/stats/", { params, signal });
  return data;
}

export const isCancel = axios.isCancel;
