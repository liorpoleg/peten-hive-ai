import Typography from "@mui/material/Typography";

import { useScheduleLessonsListSuspense } from "src/backend/api/core";
import { ObjectButton } from "src/backend/components/ObjectButton";
import { LessonCreate } from "src/backend/forms/Lesson";
import { Boundary } from "src/components/Boundary";
import { BaseCardGrid } from "src/components/CardGrid";
import { TitleStack } from "src/components/TitleStack";

import { Lesson } from "./Lesson";

const LessonContent = ({ moduleId }: { moduleId: number }) => {
  const { data: lessons } = useScheduleLessonsListSuspense({ module__id: moduleId });
  return (
    <>
      {lessons.map((lesson) => (
        <Lesson lesson={lesson} key={lesson.id} />
      ))}
    </>
  );
};

export const Lessons = ({ moduleId }: { moduleId: number }) => (
  <>
    <TitleStack sx={{ pb: 1 }}>
      <Typography variant="h4">Lessons</Typography>
      <ObjectButton edit={false} icon name="Lesson">
        {(closeCallback) => (
          <LessonCreate
            moduleId={moduleId}
            onCancel={closeCallback}
            onCreate={closeCallback}
          />
        )}
      </ObjectButton>
    </TitleStack>
    <BaseCardGrid min={550}>
      <Boundary>
        <LessonContent moduleId={moduleId} />
      </Boundary>
    </BaseCardGrid>
  </>
);
