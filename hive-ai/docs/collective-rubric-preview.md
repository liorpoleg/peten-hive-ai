# Collective AI rubric preview

The exercise page's **Bulk AI rubric review** action is a Segel-only, two-step workflow:

1. Hive AI loads each assigned student's latest submitted response and the exercise's numeric
   staff rubric fields through the acting staff member's permission-filtered Hive API.
2. The configured provider returns separate absolute and cohort-relative scores with evidence.
3. Hive AI validates that every assignment and rubric is present and every score is in range.
4. The selected cohort influence is blended in code. Changing only the weight reuses the cached
   model result.
5. Nothing is written until staff inspect the preview, tick the confirmation box, and post it.

Posting creates one staff-only `Comment` response per assignment. It does not notify students and
does not change assignment status. Retries skip assignments already posted, and a preview is
rejected if a latest submission or rubric changed after generation.

The `collective_rubric_review` staff feature defaults on. It remains unavailable until a model
provider is configured within the course's egress ceiling. Automated/student-visible AI checks
remain controlled independently by `ai_autocheck`, which defaults off.
