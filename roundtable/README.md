# Act IV · The Round Table — v0.1 private pilot
**Status: staging candidate; do not apply to live Supabase/Railway until the checks below pass.** No production changes or live model calls were performed in this build.

## What is included
- Standalone same-origin `/roundtable/` page for desktop and mobile, reusing the current SpiralSide session and waiver.
- Architect and Cat seats. Owner creates one active room, creates a 24-hour single-use code bound to the guest's verified SpiralSide email, and shares it privately. No email is sent by the feature.
- Shared room messages refreshed every 3.5 seconds while visible. Clicking a crew seat or typing an @mention at the start summons exactly one Luna response. Human-only messages do not spend AI credits. @RoundTable asks for one combined response.
- Sky, Cold, Monday and G.R.I.T. use existing public persona data from the site backend; Adytum uses a brief descriptive fallback until the team supplies his full public character dataset. No private account canon, vault data, conversation history or credentials are loaded.
- Four owner-selected modes; owner-approved shared note; close/leave prevents any new guest inheriting old transcripts.
- Existing Luna credit estimate (17.55 credits per paid call) or existing free-message allowance, reserved before provider request; failed replies refund. Ten AI attempts per room per UTC day. No automated follow-up calls.
- Authentication required for every endpoint; DB role grants and row-level security deny direct browser access; service-backed transactions enforce membership, invitation, and one active crew turn.

## Installation (STAGING FIRST)
1. On the **backend** repo checkout (`spiralside-api`), put `backend/roundtable.py` at the repository root and copy the SQL migration to `migrations/001_roundtable.sql`. The backend branch includes the registration block in main.py, gated by `ROUNDTABLE_ENABLED=1`.
2. In a nonproduction Supabase project, verify `public.user_usage` columns and a unique `user_id` constraint, then run migration in SQL editor. The migration is additive and wrapped in a transaction. Do not grant browser roles access to rt_* or the RPC. Never expose service-role credentials.
3. On a staging Railway API environment, configure the existing provider/Supabase environment variables, set `ROUNDTABLE_ENABLED=1`, and set `ROUNDTABLE_CREATOR_IDS` to the comma-separated UUID(s) of approved host account(s) from that project's Auth users UI. No host identity or email belongs in source code. Deploy only the staging branch.
4. In the frontend staging checkout (`spiralside`), copy `frontend/roundtable/` to the repo-root `roundtable/`. Its existing `/js/app/state.js` RAIL value must point to the *staging* API for the staging build. Do not change production endpoint configuration for a test. Use same-origin session on the preview domain; sign in there with a staging account. Nav integration can follow after this isolated URL works.
5. Test with separate browser profiles and **test** accounts. Invite the guest's verified email; confirm wrong account cannot join or read. Send a human-only message, see it in both windows, then request one Luna reply after checking credit/free-count balance. Verify room note, modes, wrong-account read, sign-out, re-open, and close/leave/new room.
6. Review the real usage schema and legacy chat's non-atomic usage writes. This pilot reserves usage atomically within Round Table but does not change the existing chat/billing endpoints. Verify competing existing-chat and Round Table calls before broad release. Confirm privacy and quota behavior on staging before any production DB migration or merge.

## Test commands
- `python tests/api.py`: FastAPI HTTP route tests with a fake Supabase RPC and fake provider, no external calls.
- `npm install --no-save @electric-sql/pglite`, then `node tests/database.mjs`: actual PostgreSQL-compatible WASM database, synthetic auth/users/usage schema, verifies migration and room access/permissions/credits.
- `python tests/ui.py`: browser smoke test with mocked login and local API, desktop+mobile. Tests do not access live data.

Actual production Supabase migration/auth, paid balance and real Luna end-to-end response are unverified. No background AI loops or public room listing. Closed room transcripts remain in DB for retention; a later management UI may offer export/deletion. Do not expose contents by changing roles or disabling RLS.

## Pilot acceptance
- Architect signs in and creates one table; Cat signs into her own account and uses the email-bound code.
- Both see each other's chat, latest crew reply and approved room note. A third account cannot read or join it.
- @Monday calls Monday, @RoundTable calls the whole crew in one request; human-only chat never calls the API model.
- Host/guest roles and credit limits hold; test failed provider response and duplicate send.
- Both devices work after refresh; mobile layout remains readable. Keep preview private. Only promote after both humans confirm.
