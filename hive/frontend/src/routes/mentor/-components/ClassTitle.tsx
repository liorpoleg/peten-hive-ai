import Breadcrumbs from "@mui/material/Breadcrumbs";
import { grey } from "@mui/material/colors";
import Typography from "@mui/material/Typography";

import { Class } from "src/backend/api/core.schemas";
import { Link } from "src/components/Links";

export const ClassTitle = ({
  classroom,
  link = false,
}: {
  classroom: Class;
  link?: boolean;
}) => {
  const name = `${classroom.name}${classroom.description ? ` - ${classroom.description}` : ""}`;
  return (
    <Breadcrumbs>
      <Typography variant="body1" sx={{ color: grey[500], fontStyle: "italic" }}>
        {classroom.program__name}
      </Typography>
      {!link && (
        <Typography variant="body1" sx={{ color: grey[500], fontStyle: "italic" }}>
          {classroom.type}
        </Typography>
      )}
      {link ? (
        <Link to="/mentor/classes" search={{ id: classroom.id }}>
          {name}
        </Link>
      ) : (
        <Typography>{name}</Typography>
      )}
    </Breadcrumbs>
  );
};
