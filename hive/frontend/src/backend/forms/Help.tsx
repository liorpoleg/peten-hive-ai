import { Help } from "src/backend//api/core.schemas";
import {
  useHelpDestroy,
  useHelpPartialUpdate,
  useHelpRetrieveSuspense,
} from "src/backend/api/core";
import { ObjectEdit, ObjectEditParams } from "src/backend/components/ObjectEdit";

import { HelpForm } from "./HelpForm";

export const HelpEdit = ({ id, ...props }: ObjectEditParams<Help>) => {
  const updateMutation = useHelpPartialUpdate();
  const destroyMutation = useHelpDestroy();

  const { data } = useHelpRetrieveSuspense(id);

  return (
    <ObjectEdit
      queryPath={["api", "core", "help"]}
      id={id}
      data={data}
      updateMutation={updateMutation}
      destroyMutation={destroyMutation}
      Form={HelpForm}
      extra={undefined}
      {...props}
    />
  );
};
