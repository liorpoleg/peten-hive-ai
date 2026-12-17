import Button, { ButtonProps } from "@mui/material/Button";
import Tooltip from "@mui/material/Tooltip";
import { useState } from "react";

import { ErrorPrompt } from "src/components/MessagePrompt";
import { openAttachment } from "src/utils/openAttachment";
import { parseErrorMessage } from "src/utils/parseErrorMessage";

export const DownloadButton = ({
  callback,
  filename,
  tooltip,
  forceDownload = false,
  ...props
}: {
  callback: () => Promise<Blob>;
  filename: string;
  tooltip: string;
  forceDownload?: boolean;
} & ButtonProps) => {
  const [downloading, setDownloading] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");

  const onClick = () => {
    setDownloading(true);

    callback()
      .then((data) => {
        openAttachment(data, filename, forceDownload);
      })
      .catch((error: unknown) => {
        setErrorMessage(parseErrorMessage(error));
      })
      .finally(() => {
        setDownloading(false);
      });
  };

  return (
    <>
      <Tooltip title={tooltip}>
        <Button onClick={onClick} loading={downloading} {...props} />
      </Tooltip>
      <ErrorPrompt
        message={errorMessage}
        onClose={() => {
          setErrorMessage("");
        }}
      />
    </>
  );
};
