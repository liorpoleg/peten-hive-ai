import ExpandMoreIcon from "@mui/icons-material/ExpandMore";
import KeyboardDoubleArrowDownIcon from "@mui/icons-material/KeyboardDoubleArrowDown";
import { useTheme } from "@mui/material/styles";

export const ExpandIcon = ({
  expanded,
  side = false,
  fontSize = "medium",
  double = false,
}: {
  expanded: boolean;
  side?: boolean;
  fontSize?: "small" | "inherit" | "large" | "medium";
  double?: boolean;
}) => {
  const Icon = double ? KeyboardDoubleArrowDownIcon : ExpandMoreIcon;
  const theme = useTheme();
  const transform = side
    ? !expanded
      ? "rotate(270deg)"
      : "rotate(90deg)"
    : !expanded
      ? "rotate(0deg)"
      : "rotate(180deg)";
  return (
    <Icon
      sx={{
        transform,
        marginLeft: "auto",
        transition: theme.transitions.create("transform", {
          duration: theme.transitions.duration.shortest,
        }),
      }}
      fontSize={fontSize}
    />
  );
};
