import { UseMutationResult, useQueryClient } from "@tanstack/react-query";

import { Help, Assignment } from "src/backend/api/core.schemas";
import { useImmutableUserData } from "src/routes/login/-components/hooks";

export const useToggleEditing = <T extends Help | Assignment>(
  item: T | undefined,

  lockMutation: UseMutationResult<void, any, { id: number }>,
  unlockMutation: UseMutationResult<void, any, { id: number }>,
  invalidatePath: string[],
) => {
  const queryClient = useQueryClient();
  const { id } = useImmutableUserData();

  return () => {
    if (!item) return;
    const mutation = item.checker == id ? unlockMutation : lockMutation;
    mutation.mutate(
      { id: item.id },
      {
        onSuccess: () => {
          queryClient.invalidateQueries({ queryKey: invalidatePath });
        },
      },
    );
  };
};
