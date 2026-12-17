import EditIcon from "@mui/icons-material/Edit";
import GroupAddIcon from "@mui/icons-material/GroupAdd";
import Grid from "@mui/material/Grid";
import { createLazyFileRoute, useNavigate } from "@tanstack/react-router";
import { useEffect, useMemo } from "react";
import { useSelector } from "react-redux";

import {
  useManagementClassesListSuspense,
  useManagementUsersListSuspense,
} from "src/backend/api/core";
import { Clearance } from "src/backend/api/core.enums";
import { ClassTypeEnum } from "src/backend/api/core.schemas";
import { ObjectButton } from "src/backend/components/ObjectButton";
import { ClassCreate, ClassEdit } from "src/backend/forms/Class";
import { Boundary } from "src/components/Boundary";
import { ClassSelect } from "src/filters/ClassFilter";
import { HelpList } from "src/routes/(help)/help/-components/HelpList";
import { ClassMentor } from "src/routes/mentor/-components/ClassMentor";
import { ClassQueueButton } from "src/routes/mentor/-components/ClassQueueButton";
import { Seating } from "src/routes/mentor/-components/Seating";
import { Students } from "src/routes/mentor/-components/StudentGroupStudents";
import { RootState } from "src/store";
import { getTitle } from "src/utils/getTitle";

import { ClassLessonButton } from "./-components/ClassLessonButton";
import { ClassUnassignOverrideButton } from "./-components/ClassUnassignOverrideButton";

export const Classes = () => {
  const { id: currentClass } = Route.useSearch();

  const navigate = useNavigate();

  const userPrograms = useSelector((state: RootState) => state.filters.userPrograms);

  const { data: classes } = useManagementClassesListSuspense();

  const currentClassObject = useMemo(
    () => classes.find((c) => c.id == currentClass),
    [classes, currentClass],
  );

  useEffect(() => {
    if (
      !currentClass &&
      userPrograms.length > 0 &&
      userPrograms[0].default_class &&
      classes.find((c) => c.id == userPrograms[0].default_class)
    ) {
      navigate({
        to: "/mentor/classes",
        search: { id: userPrograms[0].default_class },
        replace: true,
      });
    }
  }, [currentClass, classes, userPrograms, navigate]);

  useEffect(() => {
    if (currentClassObject) {
      const typeLabel =
        currentClassObject.type === ClassTypeEnum.Student_Group ? "Group" : "Class";
      document.title = getTitle(`${typeLabel} - ${currentClassObject.name}`);
    } else {
      document.title = getTitle("Classes");
    }
  }, [currentClassObject]);

  const { data: students = [] } = useManagementUsersListSuspense({
    clearance__in: [Clearance.Hanich],
    classes__id__in: currentClass !== undefined ? [currentClass] : [],
  });

  const anyStudentHasOverride = useMemo(
    () => students.some((student) => student.override_queue),
    [students],
  );

  return (
    <>
      <Grid container spacing={2} sx={{ mb: 3 }}>
        <Grid size={{ xs: 12, md: "grow" }}>
          <ClassSelect
            objects={classes}
            value={classes.find((c) => c.id == currentClass) ?? null}
            setValue={(value) =>
              value
                ? navigate({
                    to: "/mentor/classes",
                    search: { id: value.id },
                  })
                : navigate({ to: "/mentor/classes" })
            }
            name="classes"
            label="Class"
          />
        </Grid>
        <Grid size={{ xs: 3, md: 1 }}>
          <ClassQueueButton classroom={currentClass} />
        </Grid>
        <Grid size={{ xs: 3, md: 1 }}>
          <ClassUnassignOverrideButton
            classroom={currentClass}
            disabled={!anyStudentHasOverride}
            students={students}
          />
        </Grid>
        <Grid size={{ xs: 3, md: 1 }}>
          <ClassLessonButton classroom={currentClass} />
        </Grid>

        <Grid size={{ xs: 3, md: 1 }}>
          <ObjectButton
            edit
            icon={false}
            disabled={!currentClassObject}
            name={currentClassObject?.type ?? "Class"}
            sx={{ width: "100%", height: "100%", minHeight: "4em" }}
            customIcon={<EditIcon />}
          >
            {(closeCallback) =>
              currentClassObject && (
                <ClassEdit
                  id={currentClassObject.id}
                  onUpdate={closeCallback}
                  onDestroy={closeCallback}
                  onCancel={closeCallback}
                />
              )
            }
          </ObjectButton>
        </Grid>

        <Grid size={{ xs: 3, md: 1 }}>
          <ObjectButton
            edit={false}
            icon={false}
            name="Class"
            sx={{ width: "100%", height: "100%" }}
            customIcon={<GroupAddIcon />}
          >
            {(closeCallback) => (
              <ClassCreate
                onCreate={(object) => {
                  closeCallback();
                  navigate({ to: "/mentor/classes", search: { id: object.id } });
                }}
                onCancel={closeCallback}
              />
            )}
          </ObjectButton>
        </Grid>
      </Grid>
      <Grid container spacing={2}>
        {currentClass && currentClassObject && (
          <Boundary>
            {currentClassObject.type == ClassTypeEnum.Room && (
              <Grid size={12}>
                <Seating
                  classroom={currentClass}
                  programId={currentClassObject.program}
                />
              </Grid>
            )}
            {currentClassObject.type == ClassTypeEnum.Student_Group && (
              <Students currentClass={currentClass} />
            )}
            <Grid size={12}>
              <HelpList
                classroom={currentClass}
                initialOrder="last_response"
                current
                expandedByDefault
                alwaysExpanded
                rows={1}
                small={currentClassObject.type === ClassTypeEnum.Room}
              />
            </Grid>
            <ClassMentor currentClass={currentClass} />
          </Boundary>
        )}
      </Grid>
    </>
  );
};

export const Route = createLazyFileRoute("/mentor/classes")({
  component: Classes,
});
