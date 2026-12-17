import { useSelector } from "react-redux";

import { useManagementUsersListSuspense } from "src/backend/api/core";
import { Clearance } from "src/backend/api/core.enums";
import { RootState } from "src/store";

export const useUsersFilteredByGlobalFilters = () => {
  const userProgramIds = useSelector(
    (state: RootState) => state.filters.userProgramIds,
  );

  const userClassIds = useSelector((state: RootState) => state.filters.userClassIds);
  const userMentorId = useSelector((state: RootState) => state.filters.userMentorId);

  const { data: users } = useManagementUsersListSuspense({
    program__id__in: userProgramIds,
    classes__id__in: userClassIds,
    ...(userMentorId ? { mentor__id: userMentorId } : {}),
    clearance__in: [Clearance.Hanich],
  });

  return users;
};
