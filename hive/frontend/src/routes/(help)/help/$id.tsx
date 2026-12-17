import { createFileRoute } from "@tanstack/react-router";
import { z } from "zod";

const helpSchema = z.object({
  id: z.coerce.number(),
});

export const Route = createFileRoute("/(help)/help/$id")({
  parseParams: (data) => helpSchema.parse(data),
});
