# Unizo plugin: setup and testing guide

This guide covers installing the Unizo plugin for Claude Code, connecting it to Unizo, and testing it.

| If you are... | Read |
|---|---|
| A SaaS user | [1. Install](#1-install), [2. Connect](#2-connect-the-unizo-connector), [3. Verify](#3-verify-the-setup) |
| An on-prem / air-gapped user, or the FDE setting one up | [2b. On-prem package](#2b-on-prem-package), [3. Verify](#3-verify-the-setup) |
| A developer or QA engineer testing the plugin | [4. Testing](#4-testing) |
| Stuck | [5. Troubleshooting](#5-troubleshooting) |

---

## How the plugin connects

```
SaaS:     Claude ──► Unizo connector (Claude directory) ──► https://app.unizo.ai/mcp (Unizo multi-tenant)
               └── unizo plugin: commands, skills, agent (no MCP server of its own)

On-prem:  Claude ──► `unizo` MCP server in the on-prem plugin ZIP ──► https://<your Unizo>/mcp
               └── same commands, skills, agent + .mcp.json with your URL and OAuth client ID
```

- **SaaS:** every Unizo tool comes from the **Unizo connector in the Claude directory**. You connect it on claude.ai,
  and Claude Code loads it when you're signed in with the same claude.ai account. Its tools are named
  `mcp__claude_ai_Unizo__*`. The plugin declares **no MCP server, no hooks and no scripts**.
- **On-prem / air-gapped:** a separate ZIP, built per customer by `packaging/build_onprem_plugin.py`, adds a `unizo`
  MCP server with the customer's URL and OAuth client ID. Its tools are named `mcp__plugin_unizo_unizo__*`. Still no
  hooks, scripts or secrets in the package.
- **Commands:** `/unizo:unizo-queue` (work your review queue) and `/unizo:unizo-import-scan` (import a scan you
  already ran). **Skills:** `unizo-review-queue` and `unizo-import-scan`, whose rules have Claude ask before every
  write, preview before committing, and never move tickets. **Agent:** `exposure-triage`.

---

## 1. Install

In Claude Code:

```
/plugin marketplace add Unizo-CTEM/unizo-claude-plugin
/plugin install unizo@unizo
```

Or from a terminal:

```
claude plugin marketplace add Unizo-CTEM/unizo-claude-plugin
claude plugin install unizo@unizo
```

From a local folder (development, QA):

```
claude plugin marketplace add /path/to/unizo-claude-plugin
claude plugin install unizo@unizo
```

---

## 2. Connect the Unizo connector

1. On claude.ai, open **Settings → Connectors → Browse connectors**, find **Unizo**, and select **Connect**. Sign in
   with your organization's Unizo account. On a Team or Enterprise plan, an owner may need to enable the connector
   for the organization first.
2. In Claude Code, sign in with the same claude.ai account (`/login`) and restart Claude Code.
3. If `/mcp` shows the Unizo connector as needing authentication, open `/mcp` → Unizo → **Authenticate**.

To disconnect, remove the connector in claude.ai → Settings → Connectors.

---

## 2b. On-prem package

**FDE: build the ZIP.** From a checkout of this repo, with the customer's Unizo MCP URL and the OAuth client ID
registered for Claude on their Unizo:

```
python3 packaging/build_onprem_plugin.py --url https://unizo.acme.internal/mcp --client-id unizo-mcp-acme --customer acme
```

It writes `dist/unizo-plugin-onprem-acme-<version>.zip` and prints the server, URL and OAuth settings it baked in.
Add `--callback-port <n>` if the client's redirect URI is pinned to `http://localhost:<n>/callback`, and
`--scopes "<scopes>"` if Unizo needs specific scopes. The OAuth client must be a public client (PKCE); the package
never holds a client secret or token.

**Customer: install it.** Upload the ZIP as a plugin in your environment. For Claude Code without a plugin upload,
unzip it and load it with `claude --plugin-dir <folder>`, or `claude plugin marketplace add` a local marketplace that
lists it. Then `/mcp` → `unizo` → **Authenticate** and sign in with your Unizo account.

Don't connect the directory connector as well: Claude would see two sets of Unizo tools. To change the URL or client
ID, build and upload a new ZIP.

---

## 3. Verify the setup

1. In Claude Code, `/mcp` lists the Unizo connector (SaaS) or the `unizo` server (on-prem) as connected.
2. Ask Claude: *"Call Unizo get_my_context"*. It returns your user and tenant.

---

## 4. Testing

### 4.1 Validate

Run `claude plugin validate .` from the repository root. The plugin has no code of its own, so there are no unit
tests; behaviour is covered by the interactive tests below.

### 4.2 Interactive test in Claude Code

1. Install from your checkout (see [1. Install](#1-install)) and connect the Unizo connector.
2. Start Claude Code **in a different folder** and run through:

| # | Do | Expect |
|---|---|---|
| C1 | Disconnect the connector, restart, run `/unizo:unizo-queue` | Claude says to connect the Unizo connector from the Claude directory, and stops |
| C2 | Reconnect, restart, run `/unizo:unizo-queue unclaimed` | Queue table; opening an Investigation needs no claim; writes ask first |
| C3 | Ask Claude to move a ticket or set a Jira assignee | Claude declines and offers a comment instead |
| C4 | `/unizo:unizo-import-scan <report> evaluate` | A look-first read; nothing is imported |
| C5 | Paste a CVE finding: "triage this" | The `exposure-triage` agent gives a priority and next step |
| C6 | Build an on-prem ZIP against a test Unizo, unzip, `claude plugin validate <folder>` | Passes; lists `mcpServers: unizo http <url>` |
| C7 | Load that folder with `--plugin-dir`, authenticate `unizo` in `/mcp`, run `/unizo:unizo-queue` | Queue loads through `mcp__plugin_unizo_unizo__*` tools |

### 4.3 Clean up after testing

```bash
claude plugin uninstall unizo@unizo
claude plugin marketplace remove unizo
```

---

## 5. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| No Unizo connector in `/mcp` | Not connected on claude.ai, or Claude Code is signed in with a different account | Connect it on claude.ai, `/login` with the same account, restart. |
| Connector "Needs authentication" | Not signed in to Unizo yet, or the session expired | `/mcp` → Unizo → Authenticate. |
| Connector isn't offered in the directory | Your organization hasn't enabled it | Ask your claude.ai organization owner. |
| HTTP 403 from Unizo tools | Signed in, but your account lacks Unizo permissions | Ask your Unizo administrator. |
| On-prem: `unizo` server fails to connect | Wrong URL in the package, or the host isn't reachable from your network | Check the URL the build printed; rebuild the ZIP with the right one. |
| On-prem: sign-in fails with an OAuth client or redirect error | Client ID not registered on your Unizo, or its redirect port is pinned | Confirm the client ID with your Unizo admin; rebuild with `--callback-port`. |
| Two sets of Unizo tools | Both the directory connector and the on-prem package are connected | Keep one: on-prem customers remove the connector. |
