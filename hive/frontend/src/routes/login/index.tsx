import { createFileRoute } from "@tanstack/react-router";
import { z } from "zod";

const loginSearchSchema = z.object({
  returnUrl: z.string().optional(),
  registered: z.string().optional(),
});

export const Route = createFileRoute("/login/")({
  validateSearch: loginSearchSchema,
});
