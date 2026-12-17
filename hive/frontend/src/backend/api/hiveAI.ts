import { useMutation, useQuery } from "@tanstack/react-query";

import { useFetcher } from "./useFetcher";

export interface AICapabilities {
  help_reply: {
    enabled: boolean;
    available: boolean;
    reason?: string;
  };
  collective_autocheck?: {
    enabled: boolean;
    available: boolean;
    reason?: string;
  };
}

export type AIHelpCapabilities = AICapabilities;

export interface HelpReplyDraft {
  draft: string;
  cached: boolean;
}

export const useAIHelpCapabilities = (enabled: boolean) => {
  const fetcher = useFetcher<AICapabilities>();
  return useQuery({
    queryKey: ["ai", "capabilities"],
    queryFn: () => fetcher({ url: "/ai/api/capabilities", method: "GET" }),
    enabled,
    retry: false,
    staleTime: 30_000,
    refetchOnWindowFocus: false,
  });
};

export interface CollectiveRubric {
  field_id: number;
  name: string;
  type: string;
  lower_limit?: number | null;
  upper_limit?: number | null;
}

export interface CollectiveRubricGrade {
  field_id: number;
  content: string;
  absolute_score?: number | null;
  cohort_score?: number | null;
  explanation: string;
}

export interface CollectiveSubmissionGrade {
  assignment_id: number;
  hanich_id: number;
  response_id: number;
  key: string;
  rubrics: CollectiveRubricGrade[];
}

export interface CollectiveReviewPreview {
  preview_id: string;
  exercise_id: number;
  relative_weight: number;
  rubrics: CollectiveRubric[];
  results: CollectiveSubmissionGrade[];
  warnings: string[];
  model: string;
  egress_class: string;
  input_tokens?: number | null;
  output_tokens?: number | null;
  reused_generation?: boolean;
  cached: boolean;
  applied: boolean;
}

export interface CollectiveReviewApplyResult {
  preview_id: string;
  applied: boolean;
  applied_count: number;
  cached: boolean;
}

export const useCollectiveReviewPreview = () => {
  const fetcher = useFetcher<CollectiveReviewPreview>();
  return useMutation({
    mutationFn: ({
      exerciseId,
      relativeWeight,
    }: {
      exerciseId: number;
      relativeWeight: number;
    }) =>
      fetcher({
        url: "/ai/api/collective-reviews/preview",
        method: "POST",
        headers: { "content-type": "application/json" },
        data: {
          exercise_id: exerciseId,
          relative_weight: relativeWeight,
        },
      }),
  });
};

export const useApplyCollectiveReview = () => {
  const fetcher = useFetcher<CollectiveReviewApplyResult>();
  return useMutation({
    mutationFn: (previewId: string) =>
      fetcher({
        url: "/ai/api/collective-reviews/apply",
        method: "POST",
        headers: { "content-type": "application/json" },
        data: { preview_id: previewId },
      }),
  });
};

export const useDraftHelpReply = () => {
  const fetcher = useFetcher<HelpReplyDraft>();
  return useMutation({
    mutationFn: (helpId: number) =>
      fetcher({
        url: "/ai/api/help-replies/draft",
        method: "POST",
        headers: { "content-type": "application/json" },
        data: { help_id: helpId },
      }),
  });
};
