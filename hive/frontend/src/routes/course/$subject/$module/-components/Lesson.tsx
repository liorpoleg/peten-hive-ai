import Breadcrumbs from "@mui/material/Breadcrumbs";
import CardHeader from "@mui/material/CardHeader";
import Typography from "@mui/material/Typography";
import { useEffect, useRef, useState } from "react";

import { Lesson as LessonType } from "src/backend/api/core.schemas";
import { ObjectButton } from "src/backend/components/ObjectButton";
import { LessonEdit } from "src/backend/forms/Lesson";
import { LessonRuleCreate } from "src/backend/forms/LessonRule";
import { Boundary } from "src/components/Boundary";
import { CardGridItem } from "src/components/CardGrid";

import { LessonEvents } from "./LessonEvents";
import { Rules } from "./Rules";

export const Lesson = ({ lesson }: { lesson: LessonType }) => {
  const [flexDirection, setFlexDirection] = useState("row");
  const cardRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const ref = cardRef.current;
    const updateFlexDirection = () => {
      if (ref) {
        const cardWidth = ref.offsetWidth;
        setFlexDirection(cardWidth > 750 ? "row" : "column");
      }
    };

    // Initial check
    updateFlexDirection();

    // Set up a ResizeObserver to update on resize
    const resizeObserver = new ResizeObserver(updateFlexDirection);
    if (ref) {
      resizeObserver.observe(ref);
    }

    return () => {
      if (ref) {
        resizeObserver.unobserve(ref);
      }
      resizeObserver.disconnect();
    };
  }, []);

  return (
    <CardGridItem ref={cardRef}>
      <CardHeader
        title={
          <Breadcrumbs>
            <Typography variant="h5">{lesson.subject_name}</Typography>
            <Typography variant="h5">{lesson.name}</Typography>
          </Breadcrumbs>
        }
        subheader={lesson.description}
        slotProps={{
          title: { dir: "ltr" },
        }}
        action={
          <>
            <LessonEvents id={lesson.id} />
            <ObjectButton edit icon name="Lesson">
              {(closeCallback) => (
                <LessonEdit
                  id={lesson.id}
                  onDestroy={closeCallback}
                  onCancel={closeCallback}
                  onUpdate={closeCallback}
                />
              )}
            </ObjectButton>
            <ObjectButton edit={false} icon name="Rule">
              {(closeCallback) => (
                <LessonRuleCreate
                  lessonId={lesson.id}
                  onCancel={closeCallback}
                  onCreate={closeCallback}
                />
              )}
            </ObjectButton>
          </>
        }
        sx={{ pb: 0, "& .MuiCardHeader-subheader": { textAlign: "left" } }}
      />

      <Boundary skeleton>
        <Rules lesson={lesson} flexDirection={flexDirection} />
      </Boundary>
    </CardGridItem>
  );
};
