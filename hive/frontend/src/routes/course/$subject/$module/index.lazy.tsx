import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import { createLazyFileRoute, useNavigate } from "@tanstack/react-router";
import { useEffect } from "react";

import { useCourseModulesRetrieveSuspense } from "src/backend/api/core";
import { Clearance } from "src/backend/api/core.enums";
import { HelpTypeEnum } from "src/backend/api/core.schemas";
import { ObjectButton } from "src/backend/components/ObjectButton";
import { ModuleEdit } from "src/backend/forms/Module";
import { Markdown } from "src/components/Markdown";
import { TitleStack } from "src/components/TitleStack";
import { HelpList } from "src/routes/(help)/help/-components/HelpList";
import { CopyPath } from "src/routes/course/-components/CopyPath";
import { SyncStatus } from "src/routes/course/-components/layout/SyncStatus";
import { FilterableMatrix } from "src/routes/course/-components/matrixes/FilterableMatrix";
import { QueueList } from "src/routes/course/-components/queues/QueueList";
import { useImmutableUserData } from "src/routes/login/-components/hooks";
import { Protector } from "src/routes/login/-components/Protector";
import { getTitle } from "src/utils/getTitle";

import { Lessons } from "./-components/Lessons";

const Module = () => {
  const { isSegel } = useImmutableUserData();

  const navigate = useNavigate();

  const { subject: currentSubject, module: currentModule } = Route.useParams();

  const { data: module } = useCourseModulesRetrieveSuspense(currentModule);

  useEffect(() => {
    document.title = getTitle(module.name);
  }, [module.name]);

  return (
    <Protector requiredClearance={Clearance.Checker}>
      <TitleStack>
        <Typography variant="h3">
          {module.order} - {module.name}
        </Typography>

        {isSegel && (
          <ObjectButton edit icon name="Module">
            {(closeCallback) => (
              <ModuleEdit
                parentSubject={currentSubject}
                id={currentModule}
                onDestroy={() => {
                  closeCallback();
                  navigate({
                    to: "/course/$subject",
                    params: {
                      subject: currentSubject,
                    },
                    replace: true,
                  });
                }}
                onCancel={closeCallback}
                onUpdate={(data) => {
                  closeCallback();
                  if (data.parent_subject != currentSubject) {
                    setTimeout(
                      () =>
                        navigate({
                          to: "/course/$subject/$module",
                          params: {
                            subject: data.parent_subject,
                            module: data.id,
                          },
                          replace: true,
                        }),
                      100,
                    );
                  }
                }}
              />
            )}
          </ObjectButton>
        )}
        {isSegel && <CopyPath path={module.segel_path} />}
      </TitleStack>
      <SyncStatus courseObject={module}>
        <Box sx={{ m: 2 }} />
        {isSegel && (
          <>
            {module.segel_brief && (
              <>
                <Typography variant="h4">Brief</Typography>
                <Markdown>{module.segel_brief}</Markdown>
                <Box sx={{ m: 2 }} />
              </>
            )}
            <Lessons moduleId={module.id} />
            <Box sx={{ m: 2 }} />
          </>
        )}
        <QueueList module={currentModule} />
        <Box sx={{ m: 2 }} />
        <FilterableMatrix
          title={<Typography variant="h4">Assignments</Typography>}
          moduleId={currentModule}
          hideModule
          hideSubject
        />
        <Box sx={{ m: 2 }} />
        <HelpList module={currentModule} type={[HelpTypeEnum.Exercise]} />
      </SyncStatus>
    </Protector>
  );
};

export const Route = createLazyFileRoute("/course/$subject/$module/")({
  component: Module,
});
