import {
  DndContext,
  PointerSensor,
  useSensor,
  useSensors,
  KeyboardSensor,
  DragOverlay,
  DragEndEvent,
  DragStartEvent,
} from "@dnd-kit/core";
import { restrictToParentElement } from "@dnd-kit/modifiers";
import {
  sortableKeyboardCoordinates,
  horizontalListSortingStrategy,
  SortableContext,
  arrayMove,
} from "@dnd-kit/sortable";
import Box from "@mui/material/Box";
import { useQueryClient } from "@tanstack/react-query";
import { Fragment, useCallback, useEffect, useState } from "react";

import {
  useQueuesItemsListSuspense,
  useQueuesItemsMoveCreate,
} from "src/backend/api/core";
import { QueueItem as QueueItemType } from "src/backend/api/core.schemas";

import { QueueAddButton } from "./QueueAddButton";
import { DraggableQueueItem, QueueItem } from "./QueueItem";
export const QueueItems = ({
  id,
  nested = 0,
  color,
}: {
  id: number;
  nested?: number;
  color?: string;
}) => {
  const { data: items } = useQueuesItemsListSuspense(id);

  const [indexes, setIndexes] = useState(items.map((item) => item.id));
  const [dragging, setDragging] = useState(false);

  const queryClient = useQueryClient();

  const update = useCallback(() => {
    queryClient.invalidateQueries({
      queryKey: ["api", "core", "queues", `${id}`],
    });
    queryClient.invalidateQueries({
      queryKey: ["api", "core", "course", "exercises"],
    });
  }, [queryClient, id]);

  const mutation = useQueuesItemsMoveCreate();

  useEffect(() => {
    setIndexes(items.map((item) => item.id));
  }, [items]);

  const [activeItem, setActiveItem] = useState<QueueItemType | undefined>(undefined);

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

  const handleDragStart = (event: DragStartEvent) => {
    const { active } = event;
    setActiveItem(items.find((item) => item.id == active.id));
    setDragging(true);
  };
  const handleDragEnd = (event: DragEndEvent) => {
    const { active, over } = event;

    if (over && active.id !== over.id) {
      const activeId = active.id as number;
      const overId = over.id as number;
      const oldIndex = indexes.indexOf(activeId);
      const newIndex = indexes.indexOf(overId);
      mutation.mutate(
        {
          parentId: id,
          id: activeId,
          data: { new_order: newIndex },
        },
        {
          onSettled: update,
        },
      );
      setIndexes(arrayMove(indexes, oldIndex, newIndex));
    }

    setActiveItem(undefined);
    setDragging(false);
  };

  return (
    <Box
      sx={{
        display: "flex",
        flexDirection: "row",
        width: "fit-content",
        alignItems: "center",
        minHeight: 100,
        flexGrow: indexes.length == 0 ? 1000 : 0,
      }}
    >
      {nested && indexes.length == 0 ? (
        <Box sx={{ pl: 1, width: "100%" }}> No items...</Box>
      ) : (
        ""
      )}

      <DndContext
        modifiers={[restrictToParentElement]}
        sensors={sensors}
        onDragEnd={(e) => {
          handleDragEnd(e);
        }}
        onDragStart={(e) => {
          handleDragStart(e);
        }}
      >
        {!nested && (
          <QueueAddButton
            order={0}
            parentId={id}
            color={color}
            dragging={dragging}
          />
        )}
        <SortableContext items={indexes} strategy={horizontalListSortingStrategy}>
          {indexes.map((itemId) => {
            const item = items.find((item) => item.id == itemId);
            return (
              item && (
                <Fragment key={item.id}>
                  <DraggableQueueItem
                    parentId={id}
                    queueItem={item}
                    nested={nested}
                    collapsed
                    active={item == activeItem}
                    color={color}
                  />
                  {!nested && (
                    <QueueAddButton
                      order={item.order + 1}
                      parentId={id}
                      color={color}
                      dragging={dragging}
                    />
                  )}
                </Fragment>
              )
            );
          })}
        </SortableContext>
        <DragOverlay
          dropAnimation={{
            duration: 100,
            easing: "cubic-bezier(.25,.75,.5,1.25)",
          }}
        >
          {activeItem ? (
            <QueueItem
              parentId={id}
              key={activeItem.id}
              queueItem={activeItem}
              nested={nested}
              collapsed
              overlay
              color={color}
            />
          ) : null}
        </DragOverlay>
      </DndContext>
    </Box>
  );
};
