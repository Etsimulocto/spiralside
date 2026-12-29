# ACT IV · Round Table tab

The Round Table is a normal SpiralSide view. It reuses the current parent Supabase
client and authenticated session (same-origin iframe), not a second auth client.
The invite URL points to `/?tab=roundtable#rtinvite=<opaque-token>`. The fragment
is scrubbed and temporarily retained only in this tab's session storage, through
ordinary SpiralSide sign-in. After login the guest clicks **Take your seat**.
The server verifies the invited email, single-use token and membership.
The room does not load while another tab is in use and its DOM is removed on signout.

The paired backend review branch must be released first and configured with an
explicit production host allowlist. Human chat is enabled first; AI crew buttons
remain disabled pending shared billing concurrency review. No production changes
are included here; never use the old isolated stage login or temporary password.

The browser test `tests/roundtable_ui.py` expects the source files at the repo root;
run it with Python, Playwright and a Chromium executable. The test loads the real
tab module and room client with a synthetic shell/auth/API. Verify actual site
navigation and two real existing accounts after controlled deployment.
