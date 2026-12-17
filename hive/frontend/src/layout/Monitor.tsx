import ApiIcon from "@mui/icons-material/Api";
import Brightness7Icon from "@mui/icons-material/Brightness7";
import BuildIcon from "@mui/icons-material/Build";
import InsightsIcon from "@mui/icons-material/Insights";
import LocalFloristIcon from "@mui/icons-material/LocalFlorist";
import PetsIcon from "@mui/icons-material/Pets";
import RemoveRedEyeIcon from "@mui/icons-material/RemoveRedEye";
import WhatshotIcon from "@mui/icons-material/Whatshot";
import Link from "@mui/material/Link";
import ListItemIcon from "@mui/material/ListItemIcon";
import ListItemText from "@mui/material/ListItemText";
import MenuItem from "@mui/material/MenuItem";

import { useImmutableUserData } from "src/routes/login/-components/hooks";

import { AppBarMenu } from "./Menu";

export const Monitor = () => {
  const { isAdmin } = useImmutableUserData();
  return (
    <AppBarMenu
      title={`Monitor${!isAdmin ? " ↗" : ""}`}
      icon={<InsightsIcon />}
      onClick={
        !isAdmin
          ? () => {
              window.open("/grafana", "_blank");
            }
          : undefined
      }
    >
      {(onClose) =>
        [
          { name: "Grafana", icon: <Brightness7Icon fontSize="small" /> },
          { name: "PGAdmin", icon: <PetsIcon fontSize="small" /> },
          { name: "RedisCommander", icon: <BuildIcon fontSize="small" /> },
          { name: "Flower", icon: <LocalFloristIcon fontSize="small" /> },
          { name: "cAdvisor", icon: <RemoveRedEyeIcon fontSize="small" /> },
          { name: "Prometheus", icon: <WhatshotIcon fontSize="small" /> },
          {
            name: "api/core",
            title: "Core API",
            icon: <ApiIcon fontSize="small" />,
          },
        ].map((link) => (
          <MenuItem
            key={link.name}
            component={Link}
            onClick={onClose}
            href={`/${link.name.toLowerCase()}`}
            target="_blank"
          >
            <ListItemIcon>{link.icon}</ListItemIcon>
            <ListItemText>{link.title ?? link.name}</ListItemText>
          </MenuItem>
        ))
      }
    </AppBarMenu>
  );
};
