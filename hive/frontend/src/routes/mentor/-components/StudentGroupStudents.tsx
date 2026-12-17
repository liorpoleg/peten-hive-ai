import Grid from "@mui/material/Grid";

import { useManagementUsersListSuspense } from "src/backend/api/core";
import { Clearance } from "src/backend/api/core.enums";

import { MentorUser } from "./User";

export const Students = ({ currentClass }: { currentClass: number }) => {
  const { data: students } = useManagementUsersListSuspense(
    {
      clearance__in: [Clearance.Hanich],
      classes__id__in: [currentClass],
    },
    { query: { refetchInterval: 5000 } },
  );
  return (
    <Grid size={12} container spacing={2} sx={{ my: 1 }}>
      {students.map((s) => (
        <Grid key={s.id}>
          <MentorUser student={s} />
        </Grid>
      ))}
    </Grid>
  );
};
