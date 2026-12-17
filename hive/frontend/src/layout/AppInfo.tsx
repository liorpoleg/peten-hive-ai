import InfoIconOutlined from "@mui/icons-material/InfoOutlined";
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";

import { AppBarMenu } from "./Menu";

export const AppInfo = () => (
  <AppBarMenu title="App Info" icon={<InfoIconOutlined />}>
    {() =>
      [{ title: "version", content: __APP_VERSION__ }].map((infoItem) => (
        <Box key={infoItem.title} p={1}>
          <Typography fontFamily="monospace" fontSize="0.8rem">
            {`${infoItem.title}: ${infoItem.content}`}
          </Typography>
        </Box>
      ))
    }
  </AppBarMenu>
);
