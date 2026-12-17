import Autocomplete from "@mui/material/Autocomplete";
import Box from "@mui/material/Box";
import CardHeader from "@mui/material/CardHeader";
import Chip from "@mui/material/Chip";
import Stack from "@mui/material/Stack";
import TextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import { createLazyFileRoute } from "@tanstack/react-router";
import { useEffect, useState } from "react";

import {
  useCourseProgramsListSuspense,
  useManagementUsersListSuspense,
} from "src/backend/api/core";
import { Clearance, clearanceName } from "src/backend/api/core.enums";
import { CourseUser } from "src/backend/api/core.schemas";
import { ObjectButton } from "src/backend/components/ObjectButton";
import { UserEdit, UserCreate } from "src/backend/forms/User";
import { CardAvatar } from "src/components/Avatar";
import { BaseCardGrid, CardGridItem } from "src/components/CardGrid";
import { Protector } from "src/routes/login/-components/Protector";
import { getTitle } from "src/utils/getTitle";

const StaffCard = ({ user }: { user: CourseUser }) => {
  const { data: programs } = useCourseProgramsListSuspense();

  const programChecker = programs.find((p) => p.checker == user.id);
  const clearance = clearanceName(user.clearance);
  return (
    <CardHeader
      title={user.display_name}
      avatar={<CardAvatar user={user} ignoreClearance />}
      subheader={
        programChecker
          ? `${clearance as string} (${programChecker.name})`
          : clearance
      }
      action={
        <ObjectButton edit icon name="Staff Member">
          {(closeCallback) => (
            <UserEdit
              id={user.id}
              onUpdate={closeCallback}
              onDestroy={closeCallback}
              onCancel={closeCallback}
            />
          )}
        </ObjectButton>
      }
    />
  );
};

const StaffClearances = [Clearance.Checker, Clearance.Segel, Clearance.Admin];

const Staff = () => {
  const [clearances, setClearances] = useState(StaffClearances);

  useEffect(() => {
    document.title = getTitle("Staff");
  }, []);

  const { data: users } = useManagementUsersListSuspense({
    clearance__in: clearances,
  });

  return (
    <Protector requiredClearance={Clearance.Admin}>
      <Stack direction="row" justifyContent="space-between" alignItems="center">
        <Stack justifyContent="start" alignItems="center" direction="row">
          <Typography variant="h3">Staff</Typography>
          <ObjectButton edit={false} icon name="Staff Member">
            {(closeCallback) => (
              <UserCreate
                hanich={false}
                onCreate={closeCallback}
                onCancel={closeCallback}
              />
            )}
          </ObjectButton>
        </Stack>
        <Box sx={{ minWidth: "35em" }}>
          <Autocomplete
            options={StaffClearances}
            getOptionLabel={(option) => clearanceName(option) as string}
            value={clearances}
            onChange={(_, option) => {
              if (option.length) setClearances(option);
            }}
            multiple
            renderInput={(params) => (
              <TextField label="Clearance" sx={{ width: "100%" }} {...params} />
            )}
            renderValue={(value, getTagProps) => (
              <>
                {value.map((option, index: number) => {
                  const { key, ...props } = getTagProps({ index });
                  return (
                    <Chip
                      key={key}
                      variant="outlined"
                      label={clearanceName(option)}
                      {...props}
                    />
                  );
                })}
              </>
            )}
          />
        </Box>
      </Stack>
      <Box sx={{ m: 2 }} />
      <BaseCardGrid>
        {users.map((user) => (
          <CardGridItem key={user.id}>
            <StaffCard user={user} />
          </CardGridItem>
        ))}
      </BaseCardGrid>
    </Protector>
  );
};

export const Route = createLazyFileRoute("/mentor/staff")({
  component: Staff,
});
