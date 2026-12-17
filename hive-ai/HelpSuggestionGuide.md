# Testing Draft help-thread replies

This guide exercises the **Draft with AI** feature end to end. The feature prepares a reply for a
checker to review; it never sends a help response, changes a thread status, or decides whether an
exercise is resolved.

## Before you begin

Use a disposable course or a known test thread. Drafting is a staff-triggered convenience and does
not consume the student's AI-autocheck budget.

1. Update and start the AI-enabled Hive stack from `hive`:

   ```bash
   python3 manage_hive.py --ai start
   ```

2. Sign in as a Segel or Admin and open **AI Settings** (`/ai/settings`).
3. Under **Model provider**, configure a working provider within the selected egress ceiling.
   Saving the provider does not call the model.
4. Under **Features**, enable **Draft help-thread replies**, then save.

For a private off-host provider, such as a trusted Azure AI Foundry endpoint, you may also enable
**Include checker notes with off-host providers** in the egress section. Without that explicit
setting, `checkers_brief` is omitted for every off-host provider. It is included automatically for
an in-cluster provider.

## Happy-path check

1. Sign in as a Checker (or higher), not as Segel.
2. Open an existing **exercise** help thread and take ownership of its lock.
3. Start a reply. The reply box must be empty.
4. Confirm **Draft with AI** appears below the Comment field, then click it.
5. Wait for the loading state to finish.

Expected result:

- Editable Markdown appears only in the Comment field.
- The response type, Dear Student, visibility controls, and attachment selection remain unchanged.
- No new help response is posted and the thread remains in its previous state.
- The checker can edit the text and explicitly click Hive's existing **Open** or **Resolve** action
  to send it.

## Safety and access checks

Run these checks before accepting the feature:

| Check | Expected result |
|---|---|
| Feature flag is off | No Draft with AI action is rendered. |
| Provider is missing or Hive context is unavailable | The action is disabled with a useful explanation. |
| Hanich opens a thread | The action is absent; the checker API is blocked. |
| Checker visits `/ai/` | The settings UI is still forbidden; only `/ai/api/` is checker-accessible. |
| Thread is not an exercise thread | The action is absent. |
| Thread is owned by a different checker | The API refuses the request and asks the checker to lock it first. |
| Reply box already has text | The action is disabled and does not overwrite typed or locally restored work. |
| Model call fails | Existing form contents are retained and no Hive response is created. |

## Idempotency check

1. With an empty reply box, request a draft and note the generated text.
2. Clear the unsent text from the reply box.
3. Request another draft without changing the thread, its attachments, prompt, persona, provider,
   or checker brief.

Expected result: the same stored draft is returned. It does not make another provider call.

Then add a new response to the thread, take the lock again if needed, and request a draft. This is
a changed context, so it may produce a new draft. Neither draft affects the student's AI budget.

## Audit check

As Segel or Admin, open `/ai/audit`. A successful flow records `help_reply.generated`; reuse of an
unchanged context records `help_reply.cached`. Refusals and provider failures are also recorded
with a safe reason only. The audit log must not contain thread text, checker briefs, attachment
contents, tokens, or draft text.

## Resetting after a test

Disable **Draft help-thread replies** in `/ai/settings` to hide the action immediately. Remove the
provider there if the test endpoint should no longer be reachable. Drafts already stored are only
used for matching unchanged contexts; they are never posted automatically.
