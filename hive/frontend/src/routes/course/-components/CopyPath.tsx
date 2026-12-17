import FolderIcon from "@mui/icons-material/Folder";
import IconButton from "@mui/material/IconButton";
import Tooltip from "@mui/material/Tooltip";
export const CopyPath = ({ path }: { path: string }) => {
  const handleCopy = () => {
    navigator.clipboard.writeText(path);
  };

  return (
    <Tooltip title="Copy path to clipboard">
      <IconButton color="secondary" onClick={handleCopy}>
        <FolderIcon />
      </IconButton>
    </Tooltip>
  );
};
