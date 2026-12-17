import { useTheme } from "@mui/material/styles";

import { Link } from "src/components/Links";

export const Logo = ({ auth }: { auth: boolean }) => {
  const theme = useTheme();
  const logo = (
    <img
      alt={import.meta.env.HIVE_SITE_TITLE ? import.meta.env.HIVE_SITE_TITLE : ""}
      src={`/static/${import.meta.env.HIVE_LOGO_FILENAME}`}
      width="150"
      height={theme.navBarHeight}
      style={{ display: "block" }}
    />
  );
  return auth ? <Link to="/">{logo}</Link> : logo;
};
