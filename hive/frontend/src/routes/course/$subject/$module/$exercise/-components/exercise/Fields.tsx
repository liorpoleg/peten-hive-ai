import {
  DndContext,
  PointerSensor,
  useSensor,
  useSensors,
  KeyboardSensor,
  DragEndEvent,
} from "@dnd-kit/core";
import { restrictToParentElement } from "@dnd-kit/modifiers";
import {
  sortableKeyboardCoordinates,
  SortableContext,
  arrayMove,
  verticalListSortingStrategy,
} from "@dnd-kit/sortable";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { useQueryClient } from "@tanstack/react-query";
import { useCallback, useEffect, useMemo, useState } from "react";
import { useDebouncedCallback } from "use-debounce";

import {
  useCourseExercisesFieldsListSuspense,
  useCourseExercisesFieldsPartialUpdate,
} from "src/backend/api/core";
import { CourseUser, FormField } from "src/backend/api/core.schemas";
import { ObjectButton } from "src/backend/components/ObjectButton";
import { FieldCreate } from "src/backend/forms/Field";
import { Boundary } from "src/components/Boundary";
import { TitleStack } from "src/components/TitleStack";
import { SpecificClassIdFilter } from "src/filters/ClassFilter";
import { UserFilter } from "src/filters/UserFilter";
import { useUsersFilteredByGlobalFilters } from "src/filters/useUsersFilteredByGlobalFilters";

import { Field } from "./Field";

export const Fields = ({ exerciseId }: { exerciseId: number }) => {
  const { data: fields } = useCourseExercisesFieldsListSuspense(exerciseId);

  const [indexes, setIndexes] = useState(fields.map((field) => field.id));
  const [selectedGroups, setSelectedGroups] = useState<number[]>([]);

  const possibleUsers = useUsersFilteredByGlobalFilters();
  const [selectedUsers, setSelectedUsers] = useState<CourseUser[]>([]);
  const selectedUsersGroups = useMemo(
    () => selectedUsers.flatMap((user) => user.classes ?? []),
    [selectedUsers],
  );

  const queryClient = useQueryClient();

  const update = useCallback(() => {
    queryClient.invalidateQueries({
      queryKey: ["api", "core", "course", "exercises", exerciseId, "fields"],
    });
    queryClient.invalidateQueries({ queryKey: ["api", "core", "assignments"] });
  }, [queryClient, exerciseId]);

  const mutation = useCourseExercisesFieldsPartialUpdate();

  const minimizeIndexes = useDebouncedCallback(() => {
    const indexes = fields.map((field) => field.id);
    indexes.map((fieldId, index) => {
      const field = fields.find((field) => field.id == fieldId);
      if (field && field.order != index) {
        mutation.mutate(
          {
            parentId: exerciseId,
            id: fieldId,
            data: { order: index },
          },
          { onSuccess: update },
        );
      }
    });
  }, 1000);

  useEffect(() => {
    setIndexes(fields.map((field) => field.id));
    minimizeIndexes();
  }, [fields, minimizeIndexes]);

  const sensors = useSensors(
    useSensor(PointerSensor, {
      activationConstraint: {
        distance: 1,
      },
    }),
    useSensor(KeyboardSensor, {
      coordinateGetter: sortableKeyboardCoordinates,
    }),
  );

  const updateOrder = (newIndexes: number[]) => {
    newIndexes.map((itemId, index) => {
      if (index != indexes.indexOf(itemId)) {
        mutation.mutate(
          {
            parentId: exerciseId,
            id: itemId,
            data: { order: index },
          },
          { onSuccess: update },
        );
      }
    });
    setIndexes(newIndexes);
  };

  const handleDragEnd = (event: DragEndEvent) => {
    const { active, over } = event;

    if (over && active.id !== over.id) {
      const oldIndex = indexes.indexOf(active.id as number);
      const newIndex = indexes.indexOf(over.id as number);
      updateOrder(arrayMove(indexes, oldIndex, newIndex));
    }
  };

  const isFieldFilteredOut = (field: FormField) =>
    field.groups != null &&
    field.groups.length > 0 &&
    (selectedGroups.length > 0 || selectedUsersGroups.length > 0) &&
    !field.groups.some(
      (group) =>
        selectedGroups.includes(group) || selectedUsersGroups.includes(group),
    );

  const groupIds = fields.flatMap((field) => field.groups ?? []);
  return (
    <Stack direction="row">
      <Stack flexGrow={1}>
        <TitleStack sx={{ py: 1 }}>
          <Typography variant="h4">Fields</Typography>
          <ObjectButton edit={false} icon name="Field">
            {(closeCallback) => (
              <FieldCreate
                parentId={exerciseId}
                onCreate={closeCallback}
                onCancel={closeCallback}
              />
            )}
          </ObjectButton>
        </TitleStack>

        <DndContext
          modifiers={[restrictToParentElement]}
          sensors={sensors}
          onDragEnd={handleDragEnd}
        >
          <SortableContext items={indexes} strategy={verticalListSortingStrategy}>
            {indexes.map((fieldId) => {
              const field = fields.find((field) => field.id == fieldId);
              return (
                field && (
                  <Field
                    key={field.id}
                    id={field.id}
                    name={field.name}
                    exerciseId={exerciseId}
                    faded={isFieldFilteredOut(field)}
                  />
                )
              );
            })}
          </SortableContext>
        </DndContext>
      </Stack>

      {groupIds.length > 0 && (
        <Boundary ui>
          <Stack direction="row" spacing={2} flexGrow={1} flexBasis="40%">
            <SpecificClassIdFilter
              value={selectedGroups}
              setValue={setSelectedGroups}
              groupIds={groupIds}
            />
            <UserFilter
              setValue={setSelectedUsers}
              value={selectedUsers}
              users={possibleUsers}
              label="Filter Users"
              multiple
            />
          </Stack>
        </Boundary>
      )}
    </Stack>
  );
};
