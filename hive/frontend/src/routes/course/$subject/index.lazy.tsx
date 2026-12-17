import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import { createLazyFileRoute, useNavigate } from "@tanstack/react-router";
import { useEffect } from "react";

import { useCourseSubjectsRetrieveSuspense } from "src/backend/api/core";
import { HelpTypeEnum } from "src/backend/api/core.schemas";
import { ObjectButton } from "src/backend/components/ObjectButton";
import { SubjectEdit } from "src/backend/forms/Subject";
import { Markdown } from "src/components/Markdown";
import { TitleStack } from "src/components/TitleStack";
import { HelpList } from "src/routes/(help)/help/-components/HelpList";
import { CopyPath } from "src/routes/course/-components/CopyPath";
import { SyncStatus } from "src/routes/course/-components/layout/SyncStatus";
import { FilterableMatrix } from "src/routes/course/-components/matrixes/FilterableMatrix";
import { useImmutableUserData } from "src/routes/login/-components/hooks";
import { getTitle } from "src/utils/getTitle";

const Subject = () => {
  const { isChecker, isSegel } = useImmutableUserData();
  const { subject: currentSubject } = Route.useParams();
  const navigate = useNavigate();

  const { data: subject } = useCourseSubjectsRetrieveSuspense(currentSubject);

  useEffect(() => {
    document.title = getTitle(subject.symbol);
  }, [subject.symbol]);

  return (
    <>
      <TitleStack>
        {isChecker && (
          <Typography variant="h3">
            {subject.symbol}. {subject.name}
          </Typography>
        )}
        {isSegel && (
          <ObjectButton edit icon name="Subject">
            {(closeCallback) => (
              <SubjectEdit
                id={currentSubject}
                onDestroy={() => {
                  closeCallback();
                  navigate({ to: "/course", replace: true });
                }}
                onCancel={closeCallback}
                onUpdate={closeCallback}
              />
            )}
          </ObjectButton>
        )}
        {isSegel && <CopyPath path={subject.segel_path} />}
      </TitleStack>
      <SyncStatus courseObject={subject}>
        {isChecker && (
          <>
            <Box sx={{ m: 2 }} />
            {isSegel && subject.segel_brief && (
              <>
                <Typography variant="h4">Brief</Typography>
                <Markdown>{subject.segel_brief}</Markdown>
                <Box sx={{ m: 2 }} />
              </>
            )}
            <FilterableMatrix
              title={<Typography variant="h4">Assignments</Typography>}
              subjectId={currentSubject}
              hideSubject
            />
            <Box sx={{ m: 2 }} />
            <HelpList subject={currentSubject} type={[HelpTypeEnum.Exercise]} />
          </>
        )}
      </SyncStatus>
    </>
  );
};

export const Route = createLazyFileRoute("/course/$subject/")({
  component: Subject,
});
