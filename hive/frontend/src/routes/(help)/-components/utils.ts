import {
  HelpResponseTypeEnum,
  HelpStatusEnum,
  HelpTypeEnum,
} from "src/backend/api/core.schemas";

export const helpRespondTypeNames = [
  HelpResponseTypeEnum.Resolve,
  HelpResponseTypeEnum.Open,
  HelpResponseTypeEnum.Comment,
];
export const helpStatusNames = [HelpStatusEnum.Resolved, HelpStatusEnum.Open];
export const helpTypeNames = [
  HelpTypeEnum.Exercise,
  HelpTypeEnum.Error,
  HelpTypeEnum.Music,
  HelpTypeEnum.Request,
  HelpTypeEnum.Other,
  HelpTypeEnum.Medical,
];
