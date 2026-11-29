import { z } from "zod";
import { acceptedUploadExtensions, maxUploadBytes } from "@/lib/config";

export const uploadSchema = z
  .object({
    kb_id: z.string().min(1, "Choose a knowledge base"),
    file: z.instanceof(File, { message: "Choose a PDF file" }),
  })
  .superRefine((values, context) => {
    const name = values.file.name.toLowerCase();
    if (!acceptedUploadExtensions.some((extension) => name.endsWith(extension))) {
      context.addIssue({
        code: "custom",
        path: ["file"],
        message: "Only PDF files are supported.",
      });
    }
    if (values.file.size > maxUploadBytes) {
      context.addIssue({
        code: "custom",
        path: ["file"],
        message: "The file is larger than the upload limit.",
      });
    }
  });

export type UploadFormValues = z.infer<typeof uploadSchema>;
