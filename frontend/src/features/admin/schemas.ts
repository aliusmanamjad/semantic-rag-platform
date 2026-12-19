import { z } from "zod";

export const configPatchSchema = z
  .object({
    chunk_size_chars: z.number().int().positive(),
    chunk_overlap_chars: z.number().int().nonnegative(),
    retrieval_top_k: z.number().int().positive(),
  })
  .refine((data) => data.chunk_overlap_chars < data.chunk_size_chars, {
    message: "Overlap size must be smaller than chunk size",
    path: ["chunk_overlap_chars"],
  });

export type ConfigPatchValues = z.infer<typeof configPatchSchema>;
