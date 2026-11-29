export const mockModeEnabled =
  process.env.NODE_ENV !== "production" &&
  ["1", "true"].includes(process.env.NEXT_PUBLIC_API_MOCKING ?? "");
