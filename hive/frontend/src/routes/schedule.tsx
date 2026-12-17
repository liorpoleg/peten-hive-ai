import { createFileRoute, redirect } from "@tanstack/react-router";
import z from "zod";

import { Clearance } from "src/backend/api/core.enums";

const scheduleSearchSchema = z.object({
  date: z
    .string()
    .regex(/^\d{4}-\d{2}-\d{2}$/, { error: "Date must be of the format YYYY-MM-DD" })
    .optional(),
});

export const Route = createFileRoute("/schedule")({
  validateSearch: scheduleSearchSchema,
  beforeLoad: ({ search, context }) => {
    if (
      context.clearance !== undefined &&
      context.clearance <= Clearance.Hanich &&
      search.date
    ) {
      // hanich shouldn't be allowed to use the `date` parameter, only for segel.
      throw redirect({
        to: ".",
        replace: true,
      });
    }
  },
});
