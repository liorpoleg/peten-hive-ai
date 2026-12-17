import { createFileRoute } from "@tanstack/react-router";
import { z } from "zod";

const studentsSearchSchema = z.object({
  id: z.number().optional(),
});

export const Route = createFileRoute("/mentor/students")({
  validateSearch: studentsSearchSchema,
});
