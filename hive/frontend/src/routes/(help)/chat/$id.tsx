import { createFileRoute } from "@tanstack/react-router";
import { z } from "zod";

const chatSchema = z.object({
  id: z.coerce.number(),
});

export const Route = createFileRoute("/(help)/chat/$id")({
  parseParams: (data) => chatSchema.parse(data),
});
