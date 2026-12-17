import BadgeIcon from "@mui/icons-material/Badge";
import ManIcon from "@mui/icons-material/Man";
import PersonIcon from "@mui/icons-material/Person";
import WomanIcon from "@mui/icons-material/Woman";
import Avatar from "@mui/material/Avatar";
import Tooltip from "@mui/material/Tooltip";
import { useEffect, useState } from "react";

import { useManagementUsersAvatarRetrieveSuspense } from "src/backend/api/core";
import { Clearance } from "src/backend/api/core.enums";
import { CourseUser, GenderEnum } from "src/backend/api/core.schemas";
import { genderColor, avatarColor } from "src/utils/userColors";

import { Boundary } from "./Boundary";

export const ImageAvatar = ({
  image,
  size = 40,
}: {
  image: string;
  size?: number;
}) => <img src={image} alt="Profile Photo" width={size} height={size} />;
export const CustomAvatar = ({ id, size }: { id: number; size?: number }) => {
  const { data: avatar } = useManagementUsersAvatarRetrieveSuspense(id);
  const [image, setImage] = useState(URL.createObjectURL(avatar));
  useEffect(() => {
    setImage(URL.createObjectURL(avatar));
  }, [avatar]);
  return <ImageAvatar image={image} size={size} />;
};

export const DefaultAvatar = ({
  gender,
  clearance,
}: {
  gender: GenderEnum;
  clearance: Clearance;
}) =>
  clearance >= Clearance.Checker ? (
    <BadgeIcon htmlColor="white" fontSize="large" />
  ) : gender == GenderEnum.Female ? (
    <WomanIcon htmlColor="white" fontSize="large" />
  ) : gender == GenderEnum.Male ? (
    <ManIcon htmlColor="white" fontSize="large" />
  ) : (
    // non-binary or undefined
    <PersonIcon htmlColor="white" fontSize="large" />
  );

export const UserAvatar = ({ user, size }: { user: CourseUser; size?: number }) =>
  user.avatar_filename ? (
    <CustomAvatar id={user.id} size={size} />
  ) : (
    <DefaultAvatar gender={user.gender} clearance={user.clearance} />
  );

export const CardAvatar = ({
  user,
  ignoreClearance = false,
  tooltip = false,
  border = "",
}: {
  user: CourseUser;
  ignoreClearance?: boolean;
  tooltip?: boolean;
  border?: string;
}) => (
  <Tooltip title={tooltip ? user.display_name : ""}>
    <Avatar
      sx={{
        backgroundColor: ignoreClearance
          ? genderColor(user.gender)
          : avatarColor(user.gender, user.clearance),
        width: 50,
        height: 50,
        boxShadow: (theme) => theme.shadows[3],
        border: border ? `3px solid ${border}` : undefined,
      }}
    >
      <Boundary>
        <UserAvatar user={user} size={50} />
      </Boundary>
    </Avatar>
  </Tooltip>
);

export const BlankAvatar = () => (
  <Avatar
    sx={{
      width: 50,
      height: 50,
      boxShadow: (theme) => theme.shadows[3],
      opacity: 0.2,
    }}
  >
    <PersonIcon htmlColor="white" fontSize="large" />
  </Avatar>
);
