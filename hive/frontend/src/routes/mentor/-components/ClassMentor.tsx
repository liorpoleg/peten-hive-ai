import {
  useManagementUsersListSuspense,
  useQueuesListSuspense,
} from "src/backend/api/core";
import { Clearance } from "src/backend/api/core.enums";
import { Boundary } from "src/components/Boundary";
import { MentorNotifications } from "src/routes/mentor/-components/MentorNotifications";

import { UserQueueMatrixes } from "./UserQueueMatrixes";

export const ClassMentor = ({ currentClass }: { currentClass: number }) => {
  const { data: students } = useManagementUsersListSuspense(
    {
      clearance__in: [Clearance.Hanich],
      classes__id__in: [currentClass],
    },
    { query: { refetchInterval: 5000 } },
  );

  const { data: queues } = useQueuesListSuspense(
    {
      class__id: currentClass,
    },
    { query: { refetchInterval: 5000 } },
  );

  return (
    <>
      <Boundary>
        <MentorNotifications key={currentClass} classroom={currentClass} />
      </Boundary>
      <UserQueueMatrixes queues={queues} users={students} />
    </>
  );
};
