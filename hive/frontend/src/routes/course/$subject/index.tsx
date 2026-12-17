import { createFileRoute } from "@tanstack/react-router";
import { z } from "zod";

const subjectSchema = z.object({
  subject: z.coerce.number(),
});

export const Route = createFileRoute("/course/$subject/")({
  parseParams: (data) => subjectSchema.parse(data),
});
