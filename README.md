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

## How it works

The skill uses **progressive disclosure** to stay token-efficient: a thin
`SKILL.md` router points to one reference doc per concern, loaded only when
needed. Copy-paste-ready Dart skeletons live under
`skills/absolute-flutter/assets/templates/` so Claude renames anchors instead of
regenerating code from scratch.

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

Clone into your Claude Code plugins directory, or add it as a plugin in your own
marketplace, then enable the `absolute-flutter` plugin. Once enabled, the skill
triggers automatically on Flutter app-structure work, and the `/af-*` commands
become available.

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
