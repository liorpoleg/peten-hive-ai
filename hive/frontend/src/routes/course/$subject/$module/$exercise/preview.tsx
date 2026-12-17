import { createFileRoute } from "@tanstack/react-router";
import { z } from "zod";

const exerciseSchema = z.object({
  subject: z.coerce.number(),
  module: z.coerce.number(),
  exercise: z.coerce.number(),
});

export const Route = createFileRoute("/course/$subject/$module/$exercise/preview")({
  parseParams: (data) => exerciseSchema.parse(data),
});
