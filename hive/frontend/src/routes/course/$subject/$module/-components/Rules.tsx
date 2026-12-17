import CardContent from "@mui/material/CardContent";
import { useMemo } from "react";

import { useScheduleLessonsRulesListSuspense } from "src/backend/api/core";
import { Lesson as LessonType, LessonRule } from "src/backend/api/core.schemas";

import { Rule } from "./Rule";

export type HierarchicalRule = LessonRule & { children: HierarchicalRule[] };

const buildRuleHierarchy = (rules: LessonRule[]): HierarchicalRule[] => {
  const map: Record<string, HierarchicalRule> = {};
  const roots: HierarchicalRule[] = [];

  // Create a map of rules by id
  rules.forEach((rule) => {
    map[rule.id] = { ...rule, children: [] };
  });

  // Build the hierarchy by linking children to their parents
  rules.forEach((rule) => {
    if (rule.parent_rule) {
      map[rule.parent_rule].children.push(map[rule.id]);
    } else {
      roots.push(map[rule.id]);
    }
  });

  return roots;
};

export const Rules = ({
  lesson,
  flexDirection,
}: {
  lesson: LessonType;
  flexDirection: string;
}) => {
  const { data: rules } = useScheduleLessonsRulesListSuspense(lesson.id);
  const hierarchicalRules = useMemo(() => buildRuleHierarchy(rules), [rules]);
  return (
    <CardContent sx={{ "&.MuiCardContent-root:last-child": { pb: 1 } }}>
      {hierarchicalRules.map((rule) => (
        <Rule
          lesson={lesson.id}
          key={rule.id}
          rule={rule}
          flexDirection={flexDirection}
        />
      ))}
    </CardContent>
  );
};
