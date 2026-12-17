import Typography from "@mui/material/Typography";

import { useManagementUsersRetrieveSuspense } from "src/backend/api/core";
import { GenderEnum } from "src/backend/api/core.schemas";

export const DearStudent = ({ userId }: { userId: number }) => {
  const { data: user } = useManagementUsersRetrieveSuspense(userId);
  return (
    <Typography>
      {user.gender == GenderEnum.Female
        ? "חניכה יקרה,"
        : user.gender == GenderEnum.NonBinary
          ? "חניכ.ה יקר.ה,"
          : "חניך יקר,"}
    </Typography>
  );
};
