import CalendarMonthIcon from "@mui/icons-material/CalendarMonth";
import PanTool from "@mui/icons-material/PanTool";
import WcIcon from "@mui/icons-material/Wc";
import Box from "@mui/material/Box";
import CardHeader from "@mui/material/CardHeader";
import IconButton from "@mui/material/IconButton";
import Tooltip from "@mui/material/Tooltip";
import Typography from "@mui/material/Typography";
import { useQueryClient } from "@tanstack/react-query";
import { createLazyFileRoute } from "@tanstack/react-router";
import { useEffect } from "react";

import {
  useCourseProgramsListSuspense,
  useCourseProgramsPartialUpdate,
  useManagementUsersListSuspense,
} from "src/backend/api/core";
import { CourseUser, Program } from "src/backend/api/core.schemas";
import { ObjectButton } from "src/backend/components/ObjectButton";
import { ProgramCreate, ProgramEdit } from "src/backend/forms/Program";
import { CardAvatar } from "src/components/Avatar";
import { BaseCardGrid, CardGridItem } from "src/components/CardGrid";
import { TitleStack } from "src/components/TitleStack";
import { SyncStatus } from "src/routes/course/-components/layout/SyncStatus";
import { useImmutableUserData } from "src/routes/login/-components/hooks";
import { getTitle } from "src/utils/getTitle";

const ProgramPage = ({
  program,
  checker,
}: {
  program: Program;
  checker: CourseUser | undefined;
}) => {
  const mutation = useCourseProgramsPartialUpdate();
  const queryClient = useQueryClient();

  const update = () => {
    queryClient.invalidateQueries({
      queryKey: ["api", "core", "course", "programs"],
    });
  };

  const { isAdmin } = useImmutableUserData();

  return (
    <CardHeader
      title={program.name}
      slotProps={{
        title: { dir: "ltr" },
      }}
      avatar={checker && <CardAvatar tooltip user={checker} />}
      action={
        <>
          <Tooltip
            title={`Auto toilet is ${program.auto_toilet ? "enabled" : "disabled"}`}
          >
            <IconButton
              onClick={() => {
                mutation.mutate(
                  {
                    id: program.id,
                    data: { auto_toilet: !program.auto_toilet },
                  },
                  { onSuccess: update },
                );
              }}
            >
              <WcIcon color={program.auto_toilet ? "primary" : "disabled"} />
            </IconButton>
          </Tooltip>
          <Tooltip
            title={`Auto schedule is ${
              program.auto_schedule ? "enabled" : "disabled"
            }`}
          >
            <IconButton
              onClick={() => {
                mutation.mutate(
                  {
                    id: program.id,
                    data: { auto_schedule: !program.auto_schedule },
                  },
                  { onSuccess: update },
                );
              }}
            >
              <CalendarMonthIcon
                color={program.auto_schedule ? "primary" : "disabled"}
              />
            </IconButton>
          </Tooltip>
          <Tooltip
            title={`Raise hand in program is ${
              program.hanich_raise_hand ? "enabled" : "disabled"
            }`}
          >
            <IconButton
              onClick={() => {
                mutation.mutate(
                  {
                    id: program.id,
                    data: { hanich_raise_hand: !program.hanich_raise_hand },
                  },
                  { onSuccess: update },
                );
              }}
            >
              <PanTool
                sx={{ ml: "-2px" }}
                color={program.hanich_raise_hand ? "primary" : "disabled"}
              />
            </IconButton>
          </Tooltip>
          {isAdmin && (
            <ObjectButton edit icon name="Program">
              {(closeCallback) => (
                <ProgramEdit
                  id={program.id}
                  onUpdate={closeCallback}
                  onDestroy={closeCallback}
                  onCancel={closeCallback}
                />
              )}
            </ObjectButton>
          )}
        </>
      }
    />
  );
};

const Programs = () => {
  const { data: programs } = useCourseProgramsListSuspense();

  const { data: users } = useManagementUsersListSuspense({
    program_checker__id__in: programs.map((program) => program.id),
  });

  const { isAdmin } = useImmutableUserData();

  useEffect(() => {
    document.title = getTitle("Programs");
  }, []);

  return (
    <>
      <TitleStack>
        <Typography variant="h3">Programs</Typography>
        {isAdmin && (
          <ObjectButton edit={false} icon name="Program">
            {(closeCallback) => (
              <ProgramCreate onCreate={closeCallback} onCancel={closeCallback} />
            )}
          </ObjectButton>
        )}
      </TitleStack>
      <Box sx={{ m: 2 }} />

      <BaseCardGrid>
        {programs.map((program) => (
          <CardGridItem key={program.id}>
            <ProgramPage
              program={program}
              checker={users.find((u) => u.id == program.checker)}
            />
            <SyncStatus courseObject={program} />
          </CardGridItem>
        ))}
      </BaseCardGrid>
    </>
  );
};

export const Route = createLazyFileRoute("/mentor/programs")({
  component: Programs,
});
