import { CourseUser, Queue } from "src/backend/api/core.schemas";
import {
  ExpandableMatrix,
  ExpandableMatrixProps,
} from "src/routes/course/-components/matrixes/ExpandableMatrix";
import {
  FilterableMatrix,
  FilterableMatrixProps,
} from "src/routes/course/-components/matrixes/FilterableMatrix";

import { QueueTitle } from "./QueueTitles";

export const FilterableQueueMatrix = ({
  queue,
  ...props
}: { queue: Queue } & FilterableMatrixProps) => (
  <FilterableMatrix
    queueId={queue.id}
    title={
      <QueueTitle
        queue={queue}
        sx={{
          fontSize: (theme) => theme.typography.h5.fontSize,
        }}
      />
    }
    {...props}
  />
);

export const QueueMatrix = ({
  users,
  queue,
  noTitle = false,
  ...props
}: {
  users: CourseUser[];
  queue: Queue;
  noTitle?: boolean;
} & ExpandableMatrixProps) => (
  <ExpandableMatrix
    title={
      noTitle ? undefined : (
        <QueueTitle
          queue={queue}
          sx={{
            fontSize: (theme) => theme.typography.h5.fontSize,
          }}
        />
      )
    }
    users={users}
    exerciseParams={{ queue__id: queue.id }}
    assignmentParams={{
      user__id__in: users.map((u) => u.id),
      queue__id: queue.id,
    }}
    {...props}
  />
);
