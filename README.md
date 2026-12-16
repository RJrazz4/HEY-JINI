<p align="center">
  <img src="branding/jini-icon-512.png" width="180" alt="HEY JINI" />
</p>

<h1 align="center">HEY JINI</h1>

<p align="center"><b>Listen · Think · Act · Explore</b><br/>
Your personal AI assistant — voice brain, coding factory and a real Linux
terminal, all in one Android app. Hinglish-first.</p>

<p align="center">
  <img alt="Kotlin" src="https://img.shields.io/badge/Kotlin-2.3-7F52FF" />
  <img alt="Compose" src="https://img.shields.io/badge/Jetpack%20Compose-UI-4285F4" />
  <img alt="Bridge" src="https://img.shields.io/badge/Bridge-Go-00ADD8" />
  <img alt="Private" src="https://img.shields.io/badge/Repo-Private-red" />
</p>

<p align="center">
  <img src="branding/jini-banner.jpg" alt="HEY JINI" />
</p>

## What it is

HEY JINI merges two proven halves into one professional app:

- **The brain** — voice (listen/speak), persistent notebook memory, task
  planning and phone control.
- **The factory** — a mobile IDE wrapping Antigravity, Claude Code,
  OpenCode, Codex and DeepSeek Harness, with a code editor, Git client and
  full Termux terminal access.

Say *"Hey Jini, ek chhota app banao"* — Jini plans it, a coding agent builds
it in the terminal, and the result comes back by voice and into the notebook.

## Screenshots

_Coming with the Phase 1 build — Home/Chat, IDE, Terminal, Agents, Notebook._

## Languages

Hinglish is the default voice of the app. Hindi, English and more languages
live in `i18n/` — adding a language is one file, no code change.

## Approval, the Jini way

Reading, searching, writing code, building and testing run automatically,
with a full log and undo where possible. Only destructive steps — delete,
git push, payments, sending messages, system changes — ask for one tap.
Rules you approve once stay approved until you switch them off.

## Structure

```
HEY-JINI/
├── app/                        # Unified UI (IDE/Pages + Jini voice overlay)
├── core-jini/                  # Brain: voice, memory notebook, planning
├── jini-tools/                 # Phone automation & system actions
├── jini-ipc/                   # Boss–worker event bus + Ask-First gate
├── agy_ide_bridge/             # Go bridge for coding harnesses
├── termux-terminal-emulator/   # 16 KB-aligned Linux terminal
├── branding/                   # Jini identity layer (logo, colours, voice)
├── i18n/                       # Hinglish-first language strings
└── docs/                       # Audit, action plan, UX details
```

## Status

Phase 1 — foundation. See `docs/` for the full audit and action plan.

_Private project. Built on open-source foundations; see licence notes in
the audit before any distribution._
