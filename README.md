# absolute-flutter

A Claude Code plugin (one skill + granular commands) that scaffolds and refactors
Flutter / Dart mobile apps into a **production-grade layered clean architecture**.

It teaches Claude to produce Flutter code in a consistent, batteries-included shape:

- **MVVM with `rx_notifier`** — `Controller` view models exposing `RxNotifier`
  state, observed by `RxBuilder` views.
- **Use cases** — `AbstractUseCase<PARAM, RESULT>` with a single
  `Either<AppError, T>` error funnel (via `dartz`).
- **Repositories** — `I*Repository` interface/impl pairs with DTO mappers and a
  `ResponseDTO<T>` envelope.
- **Models (freezed)** — immutable `@freezed` + `json_serializable` DTOs
  (req/res), `@JsonValue` enums, sealed/union types, custom `JsonConverter`s, and
  plain domain entities with a `toEntity()` mapper.
- **Gateway / backend calls** — a tiered `dio` client (logged / non-logged),
  interceptor stack (auth, refresh-on-401, retry, logging), HTTP/2 + SSL pinning,
  and a gRPC variant.
- **Dependency injection** — modular `get_it` bindings, one `AbstractBinding`
  per layer/feature, ordered two-phase bootstrap.
- **Cache / persistence** — `drift` with TTL, a cache-aside decorator, and
  `flutter_secure_storage`.
- **Navigation** — `go_router` driven by an `enum` route table with typed push
  extensions and auth-guarded routes.
- **Push notifications + deep links** — FCM + local notifications across the
  three app lifecycles, plus a deferred-navigation deep-link pipeline.
- **Design system** — `ThemeExtension` token palettes accessed through a single
  `BuildContext` extension (`context.colors`, `context.text`, `context.icons`).
- **i18n** — localization via `intl_utils`: ARB sources compiled to a typed
  `AppLocalizations` class, a `context.s` accessor, and a runtime
  `LocaleChangeService`.

## How it works

The skill uses **progressive disclosure** to stay token-efficient: a thin
`SKILL.md` router points to one reference doc per concern, loaded only when
needed. Copy-paste-ready Dart skeletons live under
`skills/absolute-flutter/assets/templates/` so Claude renames anchors instead of
regenerating code from scratch.

## Libraries used

The skill builds on a fixed set of packages, each mapped to the concern it
powers:

| Library | Concern it powers |
|---|---|
| `rx_notifier` | MVVM `Controller` view models / reactive state observed by `RxBuilder`. |
| `dartz` | `Either<AppError, T>` result funnel in use cases. |
| `dio` + `dio_http2_adapter` | Gateway / backend calls over HTTP/2. |
| `get_it` | Dependency injection (modular `AbstractBinding`s). |
| `drift` | Cache / persistence with TTL. |
| `flutter_secure_storage` | Secure storage of tokens and secrets. |
| `go_router` | Navigation via the enum route table. |
| `freezed` + `freezed_annotation` | Immutable models, sealed/union types. |
| `json_serializable` + `json_annotation` | JSON (de)serialization for DTOs. |
| `equatable` | Value equality (e.g. deep-link data classes). |
| `intl` + `intl_utils` | i18n — ARB sources and `AppLocalizations` codegen. |
| `flutter_localizations` | Localization delegates (Material / Widgets / Cupertino). |
| `firebase_messaging` + `firebase_core` | Push notifications (FCM). |
| `flutter_local_notifications` | Rendering local / foreground notifications. |
| `flutter_branch_sdk` | Deep links. |
| `build_runner` | Codegen runner for freezed / json_serializable. |

Exact pinned versions for the codegen-relevant subset (freezed, json,
rx_notifier, drift, intl, go_router, dio, get_it, dartz, build_runner) live in
the pubspec template (`assets/templates/config/pubspec.partial.yaml`); the
remaining packages are standard pub deps added per app. `flutter_localizations`
ships with the Flutter SDK (no version pin).

## Commands

| Command | What it does |
|---|---|
| `/af-bootstrap` | Scaffold a new app from zero (folders, DI, codegen config, `main.dart`). |
| `/af-feature` | Generate a full vertical slice: Page + Controller + State + UseCase + Repository + gateway call + DI + route. |
| `/af-usecase` | Add a single use case wired into a Controller + DI. |
| `/af-gateway` | Set up / extend the dio gateway, clients, interceptors, endpoints. |
| `/af-repository` | Add a repository (interface + impl + DTO mapper + binding). |
| `/af-di` | Wire a `get_it` binding for a layer or feature. |
| `/af-navigation` | Add a `go_router` route via the enum route table. |
| `/af-push-deeplink` | Set up the full push notifications + deep-link stack. |
| `/af-design-system` | Set up theme token palettes and `BuildContext` accessors. |
| `/af-map-project` | Map an **existing** Flutter project and report Present / Partial / Missing per concern, with an adoption plan. |

## Install

The repo works two ways: as a portable **skill** (auto-triggers on Flutter work;
bundles the reference docs + Dart templates) via the cross-agent `skills` CLI, or
as a full **Claude Code plugin** (the skill **plus** the `/af-*` slash commands).

### Skill — any agent (`npx skills`: Claude Code / Codex / opencode)

[`npx skills`](https://github.com/vercel-labs/skills) installs the skill into any
supported agent. Pass `-a` once per agent; add `-g` to install globally.

```bash
# see what's in the repo
npx skills add FelipeOFF/absolute-flutter --list

# Claude Code
npx skills add FelipeOFF/absolute-flutter --skill absolute-flutter -a claude-code

# Codex
npx skills add FelipeOFF/absolute-flutter --skill absolute-flutter -a codex

# opencode
npx skills add FelipeOFF/absolute-flutter --skill absolute-flutter -a opencode

# all three at once, globally
npx skills add FelipeOFF/absolute-flutter --skill absolute-flutter -g \
  -a claude-code -a codex -a opencode
```

Install locations: `.claude/skills/` (Claude Code), `.agents/skills/` (Codex &
opencode, project scope), `~/.codex/skills/` and `~/.config/opencode/skills/`
(their globals).

> `npx skills` installs the **skill** (the auto-triggering references + templates).
> It does **not** install the `/af-*` slash commands — those are Claude Code
> plugin commands. Use the plugin install below to get them.

### Plugin — Claude Code (skill + `/af-*` commands)

Add the repo as a plugin marketplace, then install the plugin:

```bash
/plugin marketplace add FelipeOFF/absolute-flutter
/plugin install absolute-flutter@absolute-flutter
```

This enables the skill **and** the ten `/af-*` commands. Slash commands are a
Claude Code feature; on Codex / opencode the skill alone applies the same
architecture, just without the command shortcuts.

## Structure

```
absolute-flutter/
├── .claude-plugin/plugin.json
├── commands/                       # 10 granular slash commands
└── skills/absolute-flutter/
    ├── SKILL.md                    # thin router (when to use + concern/command index)
    ├── references/                 # one doc per concern (loaded on demand)
    └── assets/templates/           # copy-paste Dart skeletons per concern
```

The Dart templates are generic skeletons: imports are `package:app/...` and
example entities use neutral names (`Example`, `Item`, `Feature`, `User`) meant
to be renamed to your real domain.
