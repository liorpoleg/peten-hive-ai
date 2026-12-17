import ReplyAllIcon from "@mui/icons-material/ReplyAll";

import { HelpBulkRespondCreateParams } from "src/backend/api/core.schemas";
import { ObjectButton } from "src/backend/components/ObjectButton";
import { BulkHelpResponseCreate } from "src/backend/forms/HelpResponse";
export const CloseAllHelps = ({
  params,
}: {
  params: HelpBulkRespondCreateParams;
}) => (
  <ObjectButton
    edit={false}
    icon
    name="Bulk Respond"
    customTitle="Bulk Respond"
    customIcon={<ReplyAllIcon />}
  >
    {(closeCallback) => (
      <BulkHelpResponseCreate
        params={params}
        onCreate={closeCallback}
        onCancel={closeCallback}
      />
    )}
  </ObjectButton>
);
