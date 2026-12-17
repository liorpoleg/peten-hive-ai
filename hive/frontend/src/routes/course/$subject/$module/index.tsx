import { createFileRoute } from "@tanstack/react-router";
import { z } from "zod";

const moduleSchema = z.object({
  subject: z.coerce.number(),
  module: z.coerce.number(),
});

export const Route = createFileRoute("/course/$subject/$module/")({
  parseParams: (data) => moduleSchema.parse(data),
});
