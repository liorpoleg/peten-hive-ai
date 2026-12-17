import { AssignmentResponseTypeEnum } from "src/backend/api/core.schemas";

export const hanichAssignmentResponseTypeNames = [
  AssignmentResponseTypeEnum.Work_In_Progress,
  AssignmentResponseTypeEnum.Submission,
  AssignmentResponseTypeEnum.Comment,
];

export const segelAssignmentResponseTypeNames = [
  AssignmentResponseTypeEnum.Done,
  AssignmentResponseTypeEnum.Redo,
  AssignmentResponseTypeEnum.Comment,
];

export const checkAssignmentResponseTypeNames = [
  AssignmentResponseTypeEnum.AutoCheck,
  AssignmentResponseTypeEnum.Done,
  AssignmentResponseTypeEnum.Redo,
  AssignmentResponseTypeEnum.Comment,
];

const pad2 = (n: number) => String(n).padStart(2, "0");

export const formatTime = (seconds: number): string => {
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  return `${pad2(hours)}:${pad2(minutes)}`;
};
