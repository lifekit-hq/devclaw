# Changelog

All notable changes to devclaw. Newest first. One release candidate tagged (`v0.1.0-rc.1`); every section is dated by the day its work landed on `main`.

## [2.12.0](https://github.com/lifekit-hq/devclaw/compare/v2.11.0...v2.12.0) (2026-12-28)


### Features

* **frontend:** move the console to lifekit-common 7.2.0 and its Warm look ([acd0f2d](https://github.com/lifekit-hq/devclaw/commit/acd0f2d96ec35505b9f6ab7d661d5a06a0318e78))


### Bug Fixes

* **engine:** clear dead git locks on recovery and keep partial snapshots ([#1160](https://github.com/lifekit-hq/devclaw/issues/1160)) ([7ddf7c9](https://github.com/lifekit-hq/devclaw/commit/7ddf7c9f0c8b25c308d133db07773ce09a69bf0a))
* **engine:** keep unpushed commits on merged-PR reseed; never reseed on review ([#1161](https://github.com/lifekit-hq/devclaw/issues/1161)) ([fc353c4](https://github.com/lifekit-hq/devclaw/commit/fc353c428a4fe293bdccde697e3e15efe02996b1))
* **engine:** start the next session from the goal branch's unpushed work ([#1158](https://github.com/lifekit-hq/devclaw/issues/1158)) ([db9b401](https://github.com/lifekit-hq/devclaw/commit/db9b4017c8b24f5ef46d72cbb9af899113e96f22))
* **goal:** a goal whose branch cannot be placed stops with the fact ([#1162](https://github.com/lifekit-hq/devclaw/issues/1162)) ([b9ee6fb](https://github.com/lifekit-hq/devclaw/commit/b9ee6fb6d7e40f5eec1cab7dae99df82558690ee))
* **goal:** do nothing when a tick cannot read an issue or its thread ([#1153](https://github.com/lifekit-hq/devclaw/issues/1153)) ([cd3a67e](https://github.com/lifekit-hq/devclaw/commit/cd3a67eb846d0356b9eb89ff5926e1f1cc1b4b22))

## [2.11.0](https://github.com/lifekit-hq/devclaw/compare/v2.10.0...v2.11.0) (2026-12-10)


### Features

* **frontend:** move the console to lifekit-common 6 with the Lifekit look and shared account ([#1150](https://github.com/lifekit-hq/devclaw/issues/1150)) ([8181d51](https://github.com/lifekit-hq/devclaw/commit/8181d5138726eb11bf6c8cc62f9c19484f83855a))
* **goal:** file goal stops with fleet-policy decide through the kit-relay ([#1140](https://github.com/lifekit-hq/devclaw/issues/1140)) ([4568069](https://github.com/lifekit-hq/devclaw/commit/4568069a9d6fa7a2a31fa2d90eb950d344b1a46c))
* **goal:** honour H1's additive-migration exception, proven from the PR's diff ([#1149](https://github.com/lifekit-hq/devclaw/issues/1149)) ([2988287](https://github.com/lifekit-hq/devclaw/commit/29882872abaa9cde858e858f834f48e4440116fb))


### Bug Fixes

* **frontend:** collapse session events behind a show button and native disclosure rows ([#1141](https://github.com/lifekit-hq/devclaw/issues/1141)) ([b000faf](https://github.com/lifekit-hq/devclaw/commit/b000faf1518069b6303487b4ccf9e17ba4ed379c))
* **goal:** export every owner-waiting host stop as input-required ([#1148](https://github.com/lifekit-hq/devclaw/issues/1148)) ([956be84](https://github.com/lifekit-hq/devclaw/commit/956be848a35cc6406cc1f3e6a67f86b1c4b00f37))


### Documentation

* add the devclaw session data contract ([#1147](https://github.com/lifekit-hq/devclaw/issues/1147)) ([c11efe4](https://github.com/lifekit-hq/devclaw/commit/c11efe42b4c3062d99fbded3bf54ebe12d6cd901)), closes [#1146](https://github.com/lifekit-hq/devclaw/issues/1146)

## [2.10.0](https://github.com/lifekit-hq/devclaw/compare/v2.9.0...v2.10.0) (2026-12-02)


### Features

* **cli:** add devclaw scorecard comparing devclaw against firstmate ([#1106](https://github.com/lifekit-hq/devclaw/issues/1106)) ([042ecfd](https://github.com/lifekit-hq/devclaw/commit/042ecfd9e68c264713ae2aa0266777cef06af539))
* **config:** default exec model claude-sonnet-5-5 and two concurrent sessions ([#1119](https://github.com/lifekit-hq/devclaw/issues/1119)) ([3764ff4](https://github.com/lifekit-hq/devclaw/commit/3764ff45f5d3bc4f89c88d46cd58b2fc0c6849b6))
* **deploy:** add .NET SDK 10 and PostgreSQL 17 verification toolchains to the worker image ([#1081](https://github.com/lifekit-hq/devclaw/issues/1081)) ([48abfe7](https://github.com/lifekit-hq/devclaw/commit/48abfe7b3c79c31180784a4d897294813400c664))
* **envelopes:** add item pointer fields to tasks --json envelopes ([#1126](https://github.com/lifekit-hq/devclaw/issues/1126)) ([6355dba](https://github.com/lifekit-hq/devclaw/commit/6355dbaa82eadd43bb9a2dfd586fb3ef23fcc026))
* **frontend:** draw a planned goal's task graph on the goal page ([#1111](https://github.com/lifekit-hq/devclaw/issues/1111)) ([9c73f35](https://github.com/lifekit-hq/devclaw/commit/9c73f351ff96cac27711d467faa842a49377f83f))
* **frontend:** show the planning round and drafted graph on the goal page ([#1113](https://github.com/lifekit-hq/devclaw/issues/1113)) ([aa4e084](https://github.com/lifekit-hq/devclaw/commit/aa4e084bdafaa551775a67c446ea8fa710f1243b))
* **goal:** give a refused done-gate verdict bounded fix rounds ([#1100](https://github.com/lifekit-hq/devclaw/issues/1100)) ([00379e8](https://github.com/lifekit-hq/devclaw/commit/00379e8f6b0c7d5d6b5d74af5bb5fd7857e751be))
* **goal:** scope check reads the issue's ## Scope section ([#1104](https://github.com/lifekit-hq/devclaw/issues/1104)) ([337caf3](https://github.com/lifekit-hq/devclaw/commit/337caf336c718c0ab810b1146b2010e4e3b14453))
* **goal:** show an attention row with since for goals waiting with nothing in flight ([#1121](https://github.com/lifekit-hq/devclaw/issues/1121)) ([6ad5f07](https://github.com/lifekit-hq/devclaw/commit/6ad5f076b2b03c0307d705479ee6075b21597e28))
* **intake:** create goals only from planner sub-issues unless DEVCLAW_LEGACY_INTAKE is set ([#1109](https://github.com/lifekit-hq/devclaw/issues/1109)) ([77610e1](https://github.com/lifekit-hq/devclaw/commit/77610e1f9d14a4e6bb681d8b58ed92a9e02dd77e))
* **intake:** pick up ready issues of registered projects as goals ([#1076](https://github.com/lifekit-hq/devclaw/issues/1076)) ([61f8529](https://github.com/lifekit-hq/devclaw/commit/61f85298067c078386c4d5476d5d15ef28ecebe6))
* **plan:** advance the plan graph as sub-issues close ([#1103](https://github.com/lifekit-hq/devclaw/issues/1103)) ([34fded4](https://github.com/lifekit-hq/devclaw/commit/34fded42def19939a37e759c325399019bbe778d))
* **plan:** cap a planned graph's ready sub-issues at DEVCLAW_GRAPH_PARALLEL ([#1105](https://github.com/lifekit-hq/devclaw/issues/1105)) ([5e76f0a](https://github.com/lifekit-hq/devclaw/commit/5e76f0a3fb91277dd538e28773b369d79ef34b02))
* **plan:** draft the sub-issue graph and serve planning routes ([#1112](https://github.com/lifekit-hq/devclaw/issues/1112)) ([6441f85](https://github.com/lifekit-hq/devclaw/commit/6441f8565d2c5276c4bae03ac2e8b8def530c0f1))
* **plan:** file the linted plan graph as sub-issues on approval ([#1101](https://github.com/lifekit-hq/devclaw/issues/1101)) ([bd12940](https://github.com/lifekit-hq/devclaw/commit/bd129406f5145ca075d549af237da01e4c699a5a))
* **plan:** lint a drafted sub-issue against four rules ([#1099](https://github.com/lifekit-hq/devclaw/issues/1099)) ([b8ca6b1](https://github.com/lifekit-hq/devclaw/commit/b8ca6b1a382e550f72b8bb6a0ceeeff5ffe6c9a3))
* **plan:** planning session with question rounds on the parent issue ([#1102](https://github.com/lifekit-hq/devclaw/issues/1102)) ([dcb1b64](https://github.com/lifekit-hq/devclaw/commit/dcb1b64fb6dcc4ea2b14bee4dd5b943a2be68a63))
* **plan:** reach planning from the running service ([#1117](https://github.com/lifekit-hq/devclaw/issues/1117)) ([4fe52f8](https://github.com/lifekit-hq/devclaw/commit/4fe52f8c494e15dfa7735bc3a8cc08cfa27a66e2))
* **server:** add GET /api/goals/&lt;id&gt;/graph reading a goal's plan graph from GitHub ([#1107](https://github.com/lifekit-hq/devclaw/issues/1107)) ([a021aca](https://github.com/lifekit-hq/devclaw/commit/a021aca92bb68415f828a5a61de058e4eb045608))
* **state_store:** store a goal's plan state and parent issue link ([#1097](https://github.com/lifekit-hq/devclaw/issues/1097)) ([5982ec8](https://github.com/lifekit-hq/devclaw/commit/5982ec85286ffdf5fdbfc93c55aa3903874c6651))


### Bug Fixes

* **deploy:** forward autonomous intake settings through compose ([#1079](https://github.com/lifekit-hq/devclaw/issues/1079)) ([f0be729](https://github.com/lifekit-hq/devclaw/commit/f0be729703aa52e0949cf2d70e503f080e1d341b))
* **goal:** keep a refused owner ping and re-send it on the next tick ([#1123](https://github.com/lifekit-hq/devclaw/issues/1123)) ([0097f57](https://github.com/lifekit-hq/devclaw/commit/0097f57c8c14656a1a0db4a029031065f08c778b))
* **goal:** one open goal per issue via unique key and claim label ([#1120](https://github.com/lifekit-hq/devclaw/issues/1120)) ([7cb655c](https://github.com/lifekit-hq/devclaw/commit/7cb655c3b5baedb2cce62d5da815c1dbaa03f072))
* **goal:** rebuild the session brief from the live issue on every launch ([#1122](https://github.com/lifekit-hq/devclaw/issues/1122)) ([cdb144a](https://github.com/lifekit-hq/devclaw/commit/cdb144a783f22bae4eae9c54c80f117907b87f6f))
* **scorecard:** attribute PRs by branch prefix only ([#1116](https://github.com/lifekit-hq/devclaw/issues/1116)) ([f62a99c](https://github.com/lifekit-hq/devclaw/commit/f62a99c698c80f0bae242d0bbbc8119c14bb0cbe))
* **server:** close cross-process duplicate intake issues and derive count from comments ([#1125](https://github.com/lifekit-hq/devclaw/issues/1125)) ([54ca8fb](https://github.com/lifekit-hq/devclaw/commit/54ca8fb453539cddf72e3e99af80196fca026559))


### Documentation

* state what devclaw proved and did not, add a postmortem ([#1108](https://github.com/lifekit-hq/devclaw/issues/1108)) ([da828f0](https://github.com/lifekit-hq/devclaw/commit/da828f0b86653b7ca8441d7aa46166ae0e700284))

## [2.9.0](https://github.com/lifekit-hq/devclaw/compare/v2.8.2...v2.9.0) (2026-11-27)


### Features

* **cli:** read-only devclaw tasks --json export of open goals and tasks as envelopes ([#1070](https://github.com/lifekit-hq/devclaw/issues/1070)) ([3115c82](https://github.com/lifekit-hq/devclaw/commit/3115c82756193a0076fb838776a7245baccbc675))
* **cli:** report devclaw tasks --json states as A2A state names ([#1074](https://github.com/lifekit-hq/devclaw/issues/1074)) ([ef3fc74](https://github.com/lifekit-hq/devclaw/commit/ef3fc741c899137dc550694a36851ab17d101e05))
* **engine:** add test-first pass, S/M/L sizing and one-mutation gate ([#1063](https://github.com/lifekit-hq/devclaw/issues/1063)) ([2b454ed](https://github.com/lifekit-hq/devclaw/commit/2b454ed4de6c3f2ed81d0acf5bc423c8853a47e4))
* **goal:** refuse create_goal for issues without the ready label ([#1057](https://github.com/lifekit-hq/devclaw/issues/1057)) ([d891b2b](https://github.com/lifekit-hq/devclaw/commit/d891b2bb2acf11c1b5e6fef91aa805c043f29a39))
* **server:** file_intake targets for the vault and the fleet; refuse an unknown project ([#1062](https://github.com/lifekit-hq/devclaw/issues/1062)) ([549cd57](https://github.com/lifekit-hq/devclaw/commit/549cd5767600cc03bc869888dc6c9a6aff9f109b))
* **server:** show goal titles and decision text live from GitHub ([#1059](https://github.com/lifekit-hq/devclaw/issues/1059)) ([d1ab3fe](https://github.com/lifekit-hq/devclaw/commit/d1ab3fe590a53163ea57db748d396f01ac23926b))


### Documentation

* add CONTEXT.md domain glossary ([#1054](https://github.com/lifekit-hq/devclaw/issues/1054)) ([dc585a6](https://github.com/lifekit-hq/devclaw/commit/dc585a66e0d784dd1a8f572d3e781025ef83f3ac))

## [2.8.2](https://github.com/lifekit-hq/devclaw/compare/v2.8.1...v2.8.2) (2026-11-22)


### Bug Fixes

* **frontend:** a closed goal says it was closed, not pending ([#1049](https://github.com/lifekit-hq/devclaw/issues/1049)) ([97f1ea5](https://github.com/lifekit-hq/devclaw/commit/97f1ea5433817e941e837e6e3737999cd529268f))
* **frontend:** confirm the dispatch hold, show one dispatch line and pick a time zone ([#1048](https://github.com/lifekit-hq/devclaw/issues/1048)) ([0d1f653](https://github.com/lifekit-hq/devclaw/commit/0d1f65349207b86bc79472739aed301d4493d37d))
* **frontend:** label a blocked verdict row with its question and lead the verdict page with it ([#1050](https://github.com/lifekit-hq/devclaw/issues/1050)) ([f07f345](https://github.com/lifekit-hq/devclaw/commit/f07f3450ed95066eaa4785423540c5cbe72e6c99))
* **frontend:** lighten the session page with per-row payload disclosure and 100-event pages ([#1046](https://github.com/lifekit-hq/devclaw/issues/1046)) ([60ec972](https://github.com/lifekit-hq/devclaw/commit/60ec972d6a9d16f6f3ce6a00672fe1d228611e59))
* **frontend:** link a goal's PR from its newest verdict ([#1043](https://github.com/lifekit-hq/devclaw/issues/1043)) ([c8f5928](https://github.com/lifekit-hq/devclaw/commit/c8f5928d5a63881b809059621fa2f87e963ccb36))
* **frontend:** name the other counts when a goals filter is empty ([#1045](https://github.com/lifekit-hq/devclaw/issues/1045)) ([dd318f5](https://github.com/lifekit-hq/devclaw/commit/dd318f5078de4fa61915f3192cf2e63dccfabf6e))
* **frontend:** poll a running session page and show a failed event read with a retry ([#1047](https://github.com/lifekit-hq/devclaw/issues/1047)) ([4d32644](https://github.com/lifekit-hq/devclaw/commit/4d32644f3ed443364f64d53f7a3bd2a59ee8e6ac))
* **frontend:** sort goals newest first ([#1051](https://github.com/lifekit-hq/devclaw/issues/1051)) ([d579711](https://github.com/lifekit-hq/devclaw/commit/d5797111d44a73770aca4f018020f7c2f7623c16))

## [2.8.1](https://github.com/lifekit-hq/devclaw/compare/v2.8.0...v2.8.1) (2026-11-19)


### Bug Fixes

* **frontend:** clamp long goal and exit text to one line in tables ([#1040](https://github.com/lifekit-hq/devclaw/issues/1040)) ([de58b19](https://github.com/lifekit-hq/devclaw/commit/de58b19da01db91bce0f28ae36caaded7df035bc))
* **frontend:** keep the attention card in a Sent state after a decide ([#1042](https://github.com/lifekit-hq/devclaw/issues/1042)) ([3c586a0](https://github.com/lifekit-hq/devclaw/commit/3c586a0a1518395c8175f8f0888a56ea51475bfb))

## [2.8.0](https://github.com/lifekit-hq/devclaw/compare/v2.7.0...v2.8.0) (2026-11-17)


### Features

* **frontend:** goal page empty sessions use cmn-empty-state ([#1021](https://github.com/lifekit-hq/devclaw/issues/1021)) ([01d94e4](https://github.com/lifekit-hq/devclaw/commit/01d94e4df810a5f4f3ed3f7a63d0f4f3246cc8e5))
* **server:** file_intake accepts the envelope and returns the receipt ([#1026](https://github.com/lifekit-hq/devclaw/issues/1026)) ([58f6cb6](https://github.com/lifekit-hq/devclaw/commit/58f6cb6fa034145c17c4435975858a0538948f19))
* **server:** make file_intake idempotent by repo and failure fingerprint ([#1025](https://github.com/lifekit-hq/devclaw/issues/1025)) ([21771b7](https://github.com/lifekit-hq/devclaw/commit/21771b777e3e6c81f793da7003c164809ec8d74e))

## [2.7.0](https://github.com/lifekit-hq/devclaw/compare/v2.6.0...v2.7.0) (2026-11-16)


### Features

* **frontend:** adopt What's new from lifekit-common in the console ([#1018](https://github.com/lifekit-hq/devclaw/issues/1018)) ([6eb2fb1](https://github.com/lifekit-hq/devclaw/commit/6eb2fb1268a5b4426ba31054bcd1b46d914c9f3c))
* **frontend:** page-shaped loading skeletons and a pending account shell ([#1019](https://github.com/lifekit-hq/devclaw/issues/1019)) ([1e6e587](https://github.com/lifekit-hq/devclaw/commit/1e6e587d56a2e258e7a8d5e7a8cfdc4934c88131))
* **frontend:** pull to refresh on the tab root pages ([#1017](https://github.com/lifekit-hq/devclaw/issues/1017)) ([ba8940d](https://github.com/lifekit-hq/devclaw/commit/ba8940dc8d53f6ab04a20e6e6ab235f03314f6ee))


### Bug Fixes

* **donegate:** read a valid verdict through the prose around it ([#1014](https://github.com/lifekit-hq/devclaw/issues/1014)) ([686e891](https://github.com/lifekit-hq/devclaw/commit/686e891d531428b5c7408fce6d61a020c87f20e5)), closes [#1013](https://github.com/lifekit-hq/devclaw/issues/1013)

## [2.6.0](https://github.com/lifekit-hq/devclaw/compare/v2.5.0...v2.6.0) (2026-11-08)


### Features

* **console:** adopt lifekit-common 4.4 page templates, screen check and baselines ([#998](https://github.com/lifekit-hq/devclaw/issues/998)) ([148b6a2](https://github.com/lifekit-hq/devclaw/commit/148b6a20ef16177f2c7b3ba3d8d2d9aa72adadf9))
* **deploy:** curated CLAUDE_CONFIG_DIR on the state volume, no host ~/.claude bind ([#1011](https://github.com/lifekit-hq/devclaw/issues/1011)) ([fc3b346](https://github.com/lifekit-hq/devclaw/commit/fc3b3461825ec1850e14b9421b290273160bc310))
* **engine:** opt-in diagnosing-bugs session plugin for the [#1007](https://github.com/lifekit-hq/devclaw/issues/1007) trial ([#1010](https://github.com/lifekit-hq/devclaw/issues/1010)) ([a1cbdc1](https://github.com/lifekit-hq/devclaw/commit/a1cbdc19d8361d00b060f7b60bedaa749b45bde4))
* **frontend:** phone UX page fixes from the 390px audit ([#1001](https://github.com/lifekit-hq/devclaw/issues/1001)) ([86327e1](https://github.com/lifekit-hq/devclaw/commit/86327e131f952d3b93b826d0cc7cf029f5fc3362))
* **goal:** check PR's changed files against issue scope before review ([#994](https://github.com/lifekit-hq/devclaw/issues/994)) ([221e575](https://github.com/lifekit-hq/devclaw/commit/221e575c83a9dc2a5dc687308c11df71cd0354ec))
* **goal:** hold hard-to-reverse goals for an explicit merge decision ([#995](https://github.com/lifekit-hq/devclaw/issues/995)) ([58d4ccf](https://github.com/lifekit-hq/devclaw/commit/58d4ccf11e5f3c73ad87295b85acf0bd3ef472bd))
* **prompts:** sessions record proven constraints in .devclaw/workflow.md ([#997](https://github.com/lifekit-hq/devclaw/issues/997)) ([66e686d](https://github.com/lifekit-hq/devclaw/commit/66e686d8e2232f522d5b7c5c2815c89817d3755f))


### Bug Fixes

* **deploy:** let worker sessions run Chromium e2e and .NET builds ([#990](https://github.com/lifekit-hq/devclaw/issues/990)) ([0c4edfc](https://github.com/lifekit-hq/devclaw/commit/0c4edfca7dd54fef28c59268b953d6fd6916c6cd))
* **deploy:** run Chromium without its sandbox inside the worker container ([#991](https://github.com/lifekit-hq/devclaw/issues/991)) ([9f12919](https://github.com/lifekit-hq/devclaw/commit/9f12919408fd578f1fca4541513a53f73851db5d))
* **engine:** fail fast on a missing browser library and flag docs-only diffs to verify ([#988](https://github.com/lifekit-hq/devclaw/issues/988)) ([b3bd0ca](https://github.com/lifekit-hq/devclaw/commit/b3bd0ca7dee6dd0fca402e4d5b2c6f2ef91f4d18))


### Refactoring

* **skills:** drop in-session self-review; no-mistakes is the one review gate ([#993](https://github.com/lifekit-hq/devclaw/issues/993)) ([3037f0f](https://github.com/lifekit-hq/devclaw/commit/3037f0f85ec5ef6c22236fab27661ce777640c39))


### Documentation

* **template:** name the command that proves a cross-repo premise ([#1009](https://github.com/lifekit-hq/devclaw/issues/1009)) ([ba8f30c](https://github.com/lifekit-hq/devclaw/commit/ba8f30c40664a05e0ff811517267ac33246da33e))

## [2.5.0](https://github.com/lifekit-hq/devclaw/compare/v2.4.2...v2.5.0) (2026-11-06)


### Features

* **doctor:** report the no-mistakes hand-off and the state of its home ([#983](https://github.com/lifekit-hq/devclaw/issues/983)) ([431874a](https://github.com/lifekit-hq/devclaw/commit/431874ae9e23fe77ee57e46fa2dfa4319a68905a))


### Bug Fixes

* **engine:** accept a pushed or finished no-mistakes run in the hand-off check ([#986](https://github.com/lifekit-hq/devclaw/issues/986)) ([dc0b372](https://github.com/lifekit-hq/devclaw/commit/dc0b3723c7049c9d536304c55aaf6bd81aeed101))

## [2.4.2](https://github.com/lifekit-hq/devclaw/compare/v2.4.1...v2.4.2) (2026-11-05)


### Bug Fixes

* **console:** make the impeccable design scan wait for a settled route ([#977](https://github.com/lifekit-hq/devclaw/issues/977)) ([f458fa6](https://github.com/lifekit-hq/devclaw/commit/f458fa60812491121c9bf0faaf9a99afc6ee2809))
* **deploy:** run the no-mistakes pipeline inside the devclaw container ([#981](https://github.com/lifekit-hq/devclaw/issues/981)) ([5536f14](https://github.com/lifekit-hq/devclaw/commit/5536f14a0e8da14b681851651af9d298c9c570cb))
* **frontend:** bump @lifekit-hq/* to 4.2.2 so the phone tab bar reaches the bottom edge ([#975](https://github.com/lifekit-hq/devclaw/issues/975)) ([cba6872](https://github.com/lifekit-hq/devclaw/commit/cba6872971375c7eb25434d3b62d2ba1f39b4b63))

## [2.4.1](https://github.com/lifekit-hq/devclaw/compare/v2.4.0...v2.4.1) (2026-10-26)


### Bug Fixes

* **console:** align the phone shell with Finance Sentry and pin its geometry ([#972](https://github.com/lifekit-hq/devclaw/issues/972)) ([2bde99b](https://github.com/lifekit-hq/devclaw/commit/2bde99b47f575265915cef708d6458750d54fddc)), closes [#971](https://github.com/lifekit-hq/devclaw/issues/971)

## [2.4.0](https://github.com/lifekit-hq/devclaw/compare/v2.3.1...v2.4.0) (2026-10-21)


### Features

* **engine:** ship the branch through no-mistakes, drop home-built gates and delivery ([#964](https://github.com/lifekit-hq/devclaw/issues/964)) ([f7861f6](https://github.com/lifekit-hq/devclaw/commit/f7861f6f016b3883809d4f6f73ebdd2979b30bd8))
* **engine:** swap the sandbox worker for claude -p in a treehouse worktree ([#961](https://github.com/lifekit-hq/devclaw/issues/961)) ([bcf7dbd](https://github.com/lifekit-hq/devclaw/commit/bcf7dbd8df9b2bff146e1e1613315c338363e034))
* **frontend:** publish a fixture-backed console demo to GitHub Pages ([#963](https://github.com/lifekit-hq/devclaw/issues/963)) ([7628fa1](https://github.com/lifekit-hq/devclaw/commit/7628fa127b43d59719fef8084baf00a0d951e43b))


### Bug Fixes

* **frontend:** gate the console on the impeccable scan and axe, and polish each route ([#962](https://github.com/lifekit-hq/devclaw/issues/962)) ([412468b](https://github.com/lifekit-hq/devclaw/commit/412468bc242aedd2fb060b202add62ba6c734a0c))
* **goal:** keep the done-gate on the claude -p engine ([#965](https://github.com/lifekit-hq/devclaw/issues/965)) ([028cd20](https://github.com/lifekit-hq/devclaw/commit/028cd202f527dde6049faa807e1ced857d447b5c))


### Documentation

* add the case study and evidence page ([#958](https://github.com/lifekit-hq/devclaw/issues/958)) ([#967](https://github.com/lifekit-hq/devclaw/issues/967)) ([24331cd](https://github.com/lifekit-hq/devclaw/commit/24331cdbac0a4dc08d658d1de5616c1ea954b472))
* align README and docs with the claude -p / treehouse / no-mistakes re-cut ([#966](https://github.com/lifekit-hq/devclaw/issues/966)) ([b18665b](https://github.com/lifekit-hq/devclaw/commit/b18665b247d536c11aff4c1d9fe772384708da05))
* **spikes:** record whether no-mistakes judges a goal's Done when ([#959](https://github.com/lifekit-hq/devclaw/issues/959)) ([8558de4](https://github.com/lifekit-hq/devclaw/commit/8558de4b3eba70e7adb0fbc5d6660097afedfa9c)), closes [#951](https://github.com/lifekit-hq/devclaw/issues/951)

## [2.3.1](https://github.com/lifekit-hq/devclaw/compare/v2.3.0...v2.3.1) (2026-10-17)


### Bug Fixes

* **frontend:** bring the console onto lifekit-common 3.8 and the phone viewport standard ([#949](https://github.com/lifekit-hq/devclaw/issues/949)) ([c3318ba](https://github.com/lifekit-hq/devclaw/commit/c3318baccbf3d45071598fb48ea2b6522f7f5d8b))
* **frontend:** migrate console detail pages to shared lifekit-common components ([#950](https://github.com/lifekit-hq/devclaw/issues/950)) ([43b147d](https://github.com/lifekit-hq/devclaw/commit/43b147da74803c86acc17de487c7ad26f96f33a2))
* **frontend:** space the dispatch status and use plain console page copy ([#947](https://github.com/lifekit-hq/devclaw/issues/947)) ([bd04048](https://github.com/lifekit-hq/devclaw/commit/bd04048dda717692407cba49e59f424c8215e5d9))

## [2.3.0](https://github.com/lifekit-hq/devclaw/compare/v2.2.0...v2.3.0) (2026-10-15)


### Features

* **frontend:** adopt lifekit-common 3.4 phone contract in the console ([#946](https://github.com/lifekit-hq/devclaw/issues/946)) ([212429f](https://github.com/lifekit-hq/devclaw/commit/212429fba61cf4b0cd72a01927bbee1140e6cc25))
* **frontend:** migrate console to lifekit app-shell standard with per-user appearance ([#944](https://github.com/lifekit-hq/devclaw/issues/944)) ([b1d7747](https://github.com/lifekit-hq/devclaw/commit/b1d77478d5d49a3c5cda6d087157b21d9a16eb7d))

## [2.2.0](https://github.com/lifekit-hq/devclaw/compare/v2.1.1...v2.2.0) (2026-10-07)


### Features

* **console:** Angular console shell on the shared lifekit stack ([#936](https://github.com/lifekit-hq/devclaw/issues/936)) ([9d02653](https://github.com/lifekit-hq/devclaw/commit/9d0265364019cf42f3cca4bf1b919aff203bde9f))
* **frontend:** add PWA to the Angular console and cut over from React ([#938](https://github.com/lifekit-hq/devclaw/issues/938)) ([cdfe45b](https://github.com/lifekit-hq/devclaw/commit/cdfe45b20f4c0da7a710458207b665839766db59))
* **goal:** self-deploy arms itself when the running build trails main ([#933](https://github.com/lifekit-hq/devclaw/issues/933)) ([668e954](https://github.com/lifekit-hq/devclaw/commit/668e954f753509ad61222427ea52c7a59eb29219))


### Documentation

* add Platform first section to AGENTS.md ([#934](https://github.com/lifekit-hq/devclaw/issues/934)) ([e34c26e](https://github.com/lifekit-hq/devclaw/commit/e34c26e76361505dc2a72c8d96ea7dfcd0686551))
* one instruction file per repo — merge CLAUDE.md into AGENTS.md ([#941](https://github.com/lifekit-hq/devclaw/issues/941)) ([1ed6e45](https://github.com/lifekit-hq/devclaw/commit/1ed6e45bdd42c7b0e4e543b551e514dfd0390adb))

## [2.1.1](https://github.com/lifekit-hq/devclaw/compare/v2.1.0...v2.1.1) (2026-09-18)


### Bug Fixes

* **deploy:** prune old devclaw-mcp/devclaw-sandbox tags after a healthy auto-deploy ([#925](https://github.com/lifekit-hq/devclaw/issues/925)) ([4e13d56](https://github.com/lifekit-hq/devclaw/commit/4e13d5619fba51d75a7ef4bce22c5573a36a8184))
* **deploy:** stop deploy-devclaw.sh from dropping DEVCLAW_TOKEN on rewrite ([#926](https://github.com/lifekit-hq/devclaw/issues/926)) ([f3fbdae](https://github.com/lifekit-hq/devclaw/commit/f3fbdaec5c47e8cf72e125f9916877d1052cbd13))
* **runner:** report the gate's real verdict on the event stream ([#924](https://github.com/lifekit-hq/devclaw/issues/924)) ([21e202d](https://github.com/lifekit-hq/devclaw/commit/21e202d47bf4b780378152f8330f0f76e3e24377))


### Documentation

* point agents at the vault for project memory ([#921](https://github.com/lifekit-hq/devclaw/issues/921)) ([f3191ec](https://github.com/lifekit-hq/devclaw/commit/f3191ec7ea6b52543134e0f4185da30be73e432d))

## [2.1.0](https://github.com/lifekit-hq/devclaw/compare/v2.0.0...v2.1.0) (2026-09-14)


### Features

* **console:** drill down project → goal → session (spec 047 US2) ([#917](https://github.com/lifekit-hq/devclaw/issues/917)) ([a135cf9](https://github.com/lifekit-hq/devclaw/commit/a135cf92dbf162de908cde2f7ca9375f4b6b1e32))
* **console:** needs-you — a block is one click on the session's option (spec 047 US1) ([#915](https://github.com/lifekit-hq/devclaw/issues/915)) ([efad77e](https://github.com/lifekit-hq/devclaw/commit/efad77e42fd30eb5228cd418ebff66a8af8f09ec))
* **console:** usage inline, the instance total as a /metrics counter (spec 047 US3) ([#918](https://github.com/lifekit-hq/devclaw/issues/918)) ([ee5bb2f](https://github.com/lifekit-hq/devclaw/commit/ee5bb2fbf5f3a42691355bbd6fb17eb936c381fe))
* **console:** verdicts — every done-gate review, clause by clause (spec 047 US4) ([#920](https://github.com/lifekit-hq/devclaw/issues/920)) ([5eda963](https://github.com/lifekit-hq/devclaw/commit/5eda9633e718c585e2043e1f3a0512eb13c20035))


### Bug Fixes

* **server:** restore /metrics, the dead-man signal the v2 rewrite dropped ([#912](https://github.com/lifekit-hq/devclaw/issues/912)) ([491e911](https://github.com/lifekit-hq/devclaw/commit/491e911e12420022f37eb18dc2bf6dd9baac27c3)), closes [#911](https://github.com/lifekit-hq/devclaw/issues/911)


### Documentation

* **spec:** 047 the read side of v2 — needs-you, drill-down, usage, verdicts ([#914](https://github.com/lifekit-hq/devclaw/issues/914)) ([61074dc](https://github.com/lifekit-hq/devclaw/commit/61074dc44d8f318848d30c715e2f73f1c92b5040))

## [2.0.0](https://github.com/lifekit-hq/devclaw/compare/v1.2.0...v2.0.0) (2026-09-13)


### ⚠ BREAKING CHANGES

* the v1 goal layer and every mechanism it had grown are deleted and the goal layer is rebuilt from an empty package. The host now holds goals, decisions, the quota pause and a per-goal world fingerprint, nothing else; GitHub is the state. One tick rule, one session prompt, one done-gate (a read-only review session validated mechanically), no retries. The MCP surface shrinks to create/get/list/decide/cancel + projects + the operator dials; steer/resume/correct/strictness/intake/scorecard/problems/ deploy tools are gone. Every v1 spec is a superseded row in specs/README.md.

### Features

* devclaw v2 — thin Python, model reasoning (spec 046) ([#909](https://github.com/lifekit-hq/devclaw/issues/909)) ([9f6461e](https://github.com/lifekit-hq/devclaw/commit/9f6461e48ca75584aa4e924ded010575671d6697))

## [1.2.0](https://github.com/lifekit-hq/devclaw/compare/v1.1.0...v1.2.0) (2026-09-13)


### Features

* **console:** the problems catalog says which window it shows, and lets you change it ([#884](https://github.com/lifekit-hq/devclaw/issues/884)) ([383ac42](https://github.com/lifekit-hq/devclaw/commit/383ac42c247d473321275c56778e750b9b86c784))
* **credentials:** one registry of credentials — register once, every hop iterates it (spec 042 US1) ([#875](https://github.com/lifekit-hq/devclaw/issues/875)) ([2bba2ea](https://github.com/lifekit-hq/devclaw/commit/2bba2eae6e279975fc547b93a4e8c747d6f9b15c))
* **deploy:** a merge redeploys, once nothing is running ([#902](https://github.com/lifekit-hq/devclaw/issues/902)) ([655aa67](https://github.com/lifekit-hq/devclaw/commit/655aa6799b1ae911a49aa6e55c010708718320a3))
* finish spec 039 — the usage ledger unparked, cost per outcome, and the loop's health on the pages that own it ([#885](https://github.com/lifekit-hq/devclaw/issues/885)) ([b050cc5](https://github.com/lifekit-hq/devclaw/commit/b050cc5cf29956b1c6a4fac4b78a9e437b096122))
* **goal:** a red CI verdict carries its failing log to the worker ([#867](https://github.com/lifekit-hq/devclaw/issues/867)) ([7c9b3ad](https://github.com/lifekit-hq/devclaw/commit/7c9b3adf144d8c652487232d58139891588dcf80))
* **goal:** after a stop — decisions execute, stops re-check (spec 041 US1+US2) ([#876](https://github.com/lifekit-hq/devclaw/issues/876)) ([82f82ca](https://github.com/lifekit-hq/devclaw/commit/82f82ca317932dbc6c081a3ff3e6559562b78b7b))
* **loop-health:** idle has a cause, and the loop says whether it heals itself (spec 038 US1+US2) ([#859](https://github.com/lifekit-hq/devclaw/issues/859)) ([eeb0445](https://github.com/lifekit-hq/devclaw/commit/eeb0445e6be06ebdaf559f0b97f660498cf8b603))
* **loop-health:** the size estimate is measured against the work it predicted (spec 039 US6) ([#866](https://github.com/lifekit-hq/devclaw/issues/866)) ([31a3c42](https://github.com/lifekit-hq/devclaw/commit/31a3c42e20e7d9110d4f10ae61cd5a64e67daa1a))
* **worker:** repo memory lives in .devclaw/, the REPO NOTES lane retires (spec 034) ([#857](https://github.com/lifekit-hq/devclaw/issues/857)) ([a6d9892](https://github.com/lifekit-hq/devclaw/commit/a6d9892b1b633c61872f54b798ad79603ca6c86d))


### Bug Fixes

* **console:** a capped problems page never reads as the whole catalog ([#888](https://github.com/lifekit-hq/devclaw/issues/888)) ([79d3750](https://github.com/lifekit-hq/devclaw/commit/79d37501e5471dda1aa6be9312a35e4b816a65bd))
* **console:** a Problem's default is shown as the recommendation ([#899](https://github.com/lifekit-hq/devclaw/issues/899)) ([c6ee9d5](https://github.com/lifekit-hq/devclaw/commit/c6ee9d5f1ab52a2c47391d3cf13d5834ed4aae76))
* **credentials:** a credential gap names its own fix, and the scope check stops asking for a scope that cannot exist ([#892](https://github.com/lifekit-hq/devclaw/issues/892)) ([57fbf99](https://github.com/lifekit-hq/devclaw/commit/57fbf99eb4a2ef067c6c53a1a8b950f2d16f5cc1))
* **credentials:** the GitHub credential joins the registry, and its scope is checked ([#886](https://github.com/lifekit-hq/devclaw/issues/886)) ([4cf9cdc](https://github.com/lifekit-hq/devclaw/commit/4cf9cdcf33ea8d7997e55ae23415ddc729fbd495))
* **env:** a broken credential hop never costs a session (042 US2) ([#906](https://github.com/lifekit-hq/devclaw/issues/906)) ([74d9ee4](https://github.com/lifekit-hq/devclaw/commit/74d9ee48a3e701a1c44a332a76c5dd6571835d62))
* **env:** a worker-reported gap defers to the credential's own probe ([#891](https://github.com/lifekit-hq/devclaw/issues/891)) ([cce14bc](https://github.com/lifekit-hq/devclaw/commit/cce14bcaf62d0224bc59fbf220a73062066d6259))
* **goal,queue:** the change is the worker's own, and a conflicting PR is a conflict (spec 045) ([#904](https://github.com/lifekit-hq/devclaw/issues/904)) ([5c56261](https://github.com/lifekit-hq/devclaw/commit/5c562616981a060e3d97d20b4f5bab3cfa40d1ed))
* **goal:** a torn-down session is devclaw's failure, not the goal's dispatch ([#890](https://github.com/lifekit-hq/devclaw/issues/890)) ([0a035f4](https://github.com/lifekit-hq/devclaw/commit/0a035f487313f19aad51b5457a5bbf89c3995525))
* **goal:** a verify gate narrower than CI declares the gap instead of hiding it ([#889](https://github.com/lifekit-hq/devclaw/issues/889)) ([3af317a](https://github.com/lifekit-hq/devclaw/commit/3af317a26dcd3b26e8cd4db53c609c3c971afb7e))
* **goal:** one definition of a goal's next move — the lane and the tick read the same one ([#879](https://github.com/lifekit-hq/devclaw/issues/879)) ([c7a3c18](https://github.com/lifekit-hq/devclaw/commit/c7a3c183b20d588ae7f729cead9ba6ef70b8e850))
* **harness:** a merge reads the verdict of record — the local suite is not it ([#881](https://github.com/lifekit-hq/devclaw/issues/881)) ([4e44b6a](https://github.com/lifekit-hq/devclaw/commit/4e44b6aee31bc9e2df16905533a3d31a5076b313))
* **problems:** a self-healing hold is a wait, not a terminal problem ([#863](https://github.com/lifekit-hq/devclaw/issues/863)) ([7bf0eee](https://github.com/lifekit-hq/devclaw/commit/7bf0eee0c3be3edb34a3ceb7e809ba80735d107c))
* **problems:** the catalog reads recent-first, and deleted cognition roles are purged ([#883](https://github.com/lifekit-hq/devclaw/issues/883)) ([b9ad4c3](https://github.com/lifekit-hq/devclaw/commit/b9ad4c350ecef8bbbb76cb24116af68973837ce9))
* **runner,goal:** the worker commits as devclaw again, and a hand commit is counted once ([#878](https://github.com/lifekit-hq/devclaw/issues/878)) ([f30f61d](https://github.com/lifekit-hq/devclaw/commit/f30f61d510d64c3e90a4d2383e2395256c25d8e6))
* **runner:** a feature id is unique across goals, and a number never poses as an issue ([#887](https://github.com/lifekit-hq/devclaw/issues/887)) ([8f95439](https://github.com/lifekit-hq/devclaw/commit/8f95439e853f2127411f259fd83bfca4c82efaac))
* **tests:** the suite owns its environment — a hermeticity pin is never a default ([#880](https://github.com/lifekit-hq/devclaw/issues/880)) ([630dd93](https://github.com/lifekit-hq/devclaw/commit/630dd9303c3c1bfc7715ac0771a7bd9083e2efa3))


### Documentation

* **harness:** the daily loop as two skills - /devclaw-morning and /devclaw-evening ([#868](https://github.com/lifekit-hq/devclaw/issues/868)) ([69d00a4](https://github.com/lifekit-hq/devclaw/commit/69d00a46d5aad0c70539dec25176d17505f05d61))
* **harness:** the north-star judge - a skill that rules on drift, and a hook that refuses an unjudged PR ([#869](https://github.com/lifekit-hq/devclaw/issues/869)) ([ed47ff8](https://github.com/lifekit-hq/devclaw/commit/ed47ff86040c5c9c6688a5f87ec22e86fe867ac2))
* **spec:** 039 — US6 next, US5 alongside, US3/US4 parked until the agent reports usage ([#864](https://github.com/lifekit-hq/devclaw/issues/864)) ([1562b4c](https://github.com/lifekit-hq/devclaw/commit/1562b4ce9698ea7c2b5dcaccb26797c51fa4ffa8))
* **spec:** 040 shrunk to the red-CI log tinyspec; constitution 2.9.0 north-star admission (US1 parked, US3 deleted) ([#865](https://github.com/lifekit-hq/devclaw/issues/865)) ([9062efd](https://github.com/lifekit-hq/devclaw/commit/9062efd92de7c03479a22f4e92ac123a95f08988))
* **spec:** 043 — the worker reads the loop's own facts (specify + clarify) ([#893](https://github.com/lifekit-hq/devclaw/issues/893)) ([c891fad](https://github.com/lifekit-hq/devclaw/commit/c891fad93d95acf969b0a2c638a77e9a30b89494))
* **spec:** 044 — a stop needs evidence (specify + clarify) ([#900](https://github.com/lifekit-hq/devclaw/issues/900)) ([7bb6714](https://github.com/lifekit-hq/devclaw/commit/7bb6714a2ddb75c71412608aaad18c472e0c46be))
* **spec:** 046 devclaw v2 — thin Python, model reasoning ([#908](https://github.com/lifekit-hq/devclaw/issues/908)) ([1e893cd](https://github.com/lifekit-hq/devclaw/commit/1e893cd7912b17bd5105c455701acb14a38b745a))
* **spec:** a spec header says what shipped, and a suspension says what ends it ([#903](https://github.com/lifekit-hq/devclaw/issues/903)) ([b33eeec](https://github.com/lifekit-hq/devclaw/commit/b33eeec3a25912b45dffe1df4b9c90c18e5c75af))
* **specs:** if it is in the tree, it is alive ([#905](https://github.com/lifekit-hq/devclaw/issues/905)) ([ef6d13e](https://github.com/lifekit-hq/devclaw/commit/ef6d13e618f3fe08998e12cafb128c3e188f471d))

## [1.1.0](https://github.com/lifekit-hq/devclaw/compare/v1.0.0...v1.1.0) (2026-09-07)


### Features

* **cognition:** make the host-cognition cap a live operator dial ([#775](https://github.com/lifekit-hq/devclaw/issues/775)) ([aa89c1d](https://github.com/lifekit-hq/devclaw/commit/aa89c1d93b55428b3ae622de1dffd9f28d40787c))
* **doctor:** flag a tracked .specify/feature.json as merge-conflict fuel ([#810](https://github.com/lifekit-hq/devclaw/issues/810)) ([08ecef3](https://github.com/lifekit-hq/devclaw/commit/08ecef3815426e48616d2ff4ca7f0eea5e4686d2))
* **engine:** one goal, one checkout — tasks run in &lt;project&gt;/.goals/&lt;goal_id&gt; ([#834](https://github.com/lifekit-hq/devclaw/issues/834)) ([45dc931](https://github.com/lifekit-hq/devclaw/commit/45dc931b983bc780291867854de67fc884d2d04b))
* **evals:** profile the token burn, then tell workers tool output is permanent context ([#801](https://github.com/lifekit-hq/devclaw/issues/801)) ([64d2524](https://github.com/lifekit-hq/devclaw/commit/64d252487caa3fd902ca84500c6e2cc20ba41f85))
* **gates:** spec 032 US3 — every changed path carries a class; gate-input edits and binaries fail the task ([#813](https://github.com/lifekit-hq/devclaw/issues/813)) ([7c37b4a](https://github.com/lifekit-hq/devclaw/commit/7c37b4a99f7f951cb9195556bc5a0bf492545287))
* **goal:** spec 031 P1 — a human-gated block carries a typed Problem; two verbs resolve it ([#803](https://github.com/lifekit-hq/devclaw/issues/803)) ([91c6ba7](https://github.com/lifekit-hq/devclaw/commit/91c6ba764954facc2cad5f1557b1bdb593229f37))
* **goal:** spec 031 P2a — Decisions fed forward as fact; the done-gate never re-asks a decided clause ([#805](https://github.com/lifekit-hq/devclaw/issues/805)) ([9eb93a0](https://github.com/lifekit-hq/devclaw/commit/9eb93a025b1ceefcec362092abff267a613a0842))
* **goal:** spec 031 P2b — the done_when admission lint refuses, rewrites, or raises a Problem at creation ([#806](https://github.com/lifekit-hq/devclaw/issues/806)) ([0c84b39](https://github.com/lifekit-hq/devclaw/commit/0c84b3948060d00c02526764d897ed6d33df7e65))
* **goal:** spec 032 P1 — the project's CI is a fact read before the done-gate, never after it ([#811](https://github.com/lifekit-hq/devclaw/issues/811)) ([1358ec9](https://github.com/lifekit-hq/devclaw/commit/1358ec91086126128bf21021c510cc61af1050ab))
* **goal:** spec 032 US2 — a worker's environment gap is the pipeline's fact, never the owner's question ([#812](https://github.com/lifekit-hq/devclaw/issues/812)) ([89b2b11](https://github.com/lifekit-hq/devclaw/commit/89b2b110859999149983e8d4d8c22dcf4c9f63b6))
* **goal:** spec 035 US1 — the done-gate rubric is pinned per contract revision ([#824](https://github.com/lifekit-hq/devclaw/issues/824)) ([29c95e7](https://github.com/lifekit-hq/devclaw/commit/29c95e7179552358544ef49c7588a4d64548ae9f))
* **goal:** spec 035 US2 — monotonic done-gate accounting with the flip rule ([#825](https://github.com/lifekit-hq/devclaw/issues/825)) ([aa954d9](https://github.com/lifekit-hq/devclaw/commit/aa954d9e4cf63351a4055ce5e91eddd4562bdda3))
* **goal:** spec 035 US3 — an amendment re-pins once, with carry-forward ([#826](https://github.com/lifekit-hq/devclaw/issues/826)) ([8499fb6](https://github.com/lifekit-hq/devclaw/commit/8499fb6eb0cd5ed1ba0e83be81afd1f28feec9fc))
* **intake:** grade staleness — an ask the repo already satisfies is not ready (spec 028 US2) ([#770](https://github.com/lifekit-hq/devclaw/issues/770)) ([01d9611](https://github.com/lifekit-hq/devclaw/commit/01d9611c90ce4285d1f09c413bb14c48759c1788))
* **limits:** a provider outage escalates its pause, bounded, and… ([#827](https://github.com/lifekit-hq/devclaw/issues/827)) ([cdc1b88](https://github.com/lifekit-hq/devclaw/commit/cdc1b88985748d5347a45a91082cb5c9d749ea6d))
* **queue:** make the concurrency cap a live operator dial, not a redeploy ([#773](https://github.com/lifekit-hq/devclaw/issues/773)) ([49215f7](https://github.com/lifekit-hq/devclaw/commit/49215f77cbf8964077f3f884fd032009152850aa))
* **scorecard:** spec 032 US5 + doctrine — human interventions per achieved goal; the human is not a stage ([#814](https://github.com/lifekit-hq/devclaw/issues/814)) ([0c50678](https://github.com/lifekit-hq/devclaw/commit/0c50678448122df3c777f3baca9e60866c6011b3))
* **server:** /metrics is the dead-man signal; the ops-agent stanza is retired ([#849](https://github.com/lifekit-hq/devclaw/issues/849)) ([7822c5e](https://github.com/lifekit-hq/devclaw/commit/7822c5e39f1870d0a017c378c2683835f8dfcbfd))


### Bug Fixes

* **ci:** stage the pytest TMPDIR under RUNNER_TEMP, not the host tmpfs ([#794](https://github.com/lifekit-hq/devclaw/issues/794)) ([5e7ff52](https://github.com/lifekit-hq/devclaw/commit/5e7ff526bf1828df7949e0fd77673ba7f9c09a23))
* **cognition:** contract-truth hygiene — ask on design conflicts, refuse current-code claims in acceptance ([#789](https://github.com/lifekit-hq/devclaw/issues/789)) ([6ff6f4a](https://github.com/lifekit-hq/devclaw/commit/6ff6f4a5e5232e28283cbda97e7d71ccfc2123f0))
* **console:** add 'resolve' to the busy-state union — the P1 deploy build failed on it ([#804](https://github.com/lifekit-hq/devclaw/issues/804)) ([aa58915](https://github.com/lifekit-hq/devclaw/commit/aa58915e264db303bed6b758155236d84395ee29))
* **console:** tell the operator what the store already knows — the empty-page cluster ([#783](https://github.com/lifekit-hq/devclaw/issues/783)) ([8e51846](https://github.com/lifekit-hq/devclaw/commit/8e51846bc6a258d8f56b633d7cfcee043e580505))
* **cycle:** the run cycle is when devclaw works, not a hardcoded night ([#858](https://github.com/lifekit-hq/devclaw/issues/858)) ([5f69110](https://github.com/lifekit-hq/devclaw/commit/5f6911000b0afd45002f0a3cbcc9a8361ab399b7))
* **delivery:** an issue-number scope never becomes a repo label ([#790](https://github.com/lifekit-hq/devclaw/issues/790)) ([b1edcf1](https://github.com/lifekit-hq/devclaw/commit/b1edcf1a53b0e5315dd6fd81a1a7f367e2b2512c))
* **deploy:** forward DEVCLAW_GIT_NAME/EMAIL into the container (they were inert) ([#850](https://github.com/lifekit-hq/devclaw/issues/850)) ([9f3f431](https://github.com/lifekit-hq/devclaw/commit/9f3f431b9967b3e305e3666c00d437bd0251f9d8))
* **deploy:** forward the sandbox dials the compose file was dropping ([#799](https://github.com/lifekit-hq/devclaw/issues/799)) ([1d98653](https://github.com/lifekit-hq/devclaw/commit/1d986531b59aa61fe622b96f602b65e88f9325e2))
* **deploy:** pass DEVCLAW_MAX_CONCURRENT through to the container ([#772](https://github.com/lifekit-hq/devclaw/issues/772)) ([fd78aba](https://github.com/lifekit-hq/devclaw/commit/fd78abad86ba7fa795b960c4f6549f26c605c042))
* **deploy:** the container's credentials get ONE durable home; absence fails loud ([#816](https://github.com/lifekit-hq/devclaw/issues/816)) ([cec3aa8](https://github.com/lifekit-hq/devclaw/commit/cec3aa8016650eedd48ffd9e9e49b597aaced9e2))
* **doctor:** never judge a project from devclaw's own checkout ([#828](https://github.com/lifekit-hq/devclaw/issues/828)) ([98cd90e](https://github.com/lifekit-hq/devclaw/commit/98cd90e067213215450b646b260b34204b0aa4e8))
* **env:** a worker-reported env gap heals on the gap, not on devclaw's build ([#855](https://github.com/lifekit-hq/devclaw/issues/855)) ([4448283](https://github.com/lifekit-hq/devclaw/commit/444828340733813dc246c9393d95eff4ef9d75a5))
* **goal:** a context-tripwire landing settles `partial`, not `failed` ([#797](https://github.com/lifekit-hq/devclaw/issues/797)) ([b5b6794](https://github.com/lifekit-hq/devclaw/commit/b5b6794f12626fff87d6a66a1c886eb015240275))
* **goal:** a pointer goal whose contract closed asks, instead of grinding ([#856](https://github.com/lifekit-hq/devclaw/issues/856)) ([495f047](https://github.com/lifekit-hq/devclaw/commit/495f04725aabf05f1d716971ddab046ebd2fe113))
* **goal:** admission lint fails closed; one extract_json; flip_cause + blocking schema truth ([#838](https://github.com/lifekit-hq/devclaw/issues/838)) ([fa70996](https://github.com/lifekit-hq/devclaw/commit/fa70996f802773d66b52612a0fa7958909832d83))
* **goal:** ci-held heads keep the lane; goal surfaces show the effective dial ([#831](https://github.com/lifekit-hq/devclaw/issues/831)) ([63e1488](https://github.com/lifekit-hq/devclaw/commit/63e1488327bafb0a215a0116b063585ca81d355d))
* **goal:** GoalStore.record_problem passthrough — the T044 lint-miss record never fired ([#807](https://github.com/lifekit-hq/devclaw/issues/807)) ([c77d8ce](https://github.com/lifekit-hq/devclaw/commit/c77d8cea9c60712d6f02998f0d52b38c5559e5f3))
* **goal:** re-drive an interrupted done-gate close on the next tick ([#784](https://github.com/lifekit-hq/devclaw/issues/784)) ([#785](https://github.com/lifekit-hq/devclaw/issues/785)) ([4619053](https://github.com/lifekit-hq/devclaw/commit/4619053f25639513f6e4198a80f9d3d27952c0fc))
* **goal:** runnable-head lane selection — head-of-line blocking is a bug, not a policy ([#786](https://github.com/lifekit-hq/devclaw/issues/786)) ([9bedda2](https://github.com/lifekit-hq/devclaw/commit/9bedda2971fc556b53f270ccb961de60256e4c14))
* **goal:** the admission lint sees a pointer goal's contract and refuses a change in another repository ([#847](https://github.com/lifekit-hq/devclaw/issues/847)) ([#848](https://github.com/lifekit-hq/devclaw/issues/848)) ([fa734c9](https://github.com/lifekit-hq/devclaw/commit/fa734c9df8197743de6fe2bd7ad9ba74b1a88a7b))
* **goal:** the churn brake counts flat rounds, not rounds ([#802](https://github.com/lifekit-hq/devclaw/issues/802)) ([4dfa0b9](https://github.com/lifekit-hq/devclaw/commit/4dfa0b95e07dbe977071795d019b4a17eadee9dd))
* **goal:** the merge-conflict heal survives the closed-issues freshness guard ([#809](https://github.com/lifekit-hq/devclaw/issues/809)) ([1e1daa4](https://github.com/lifekit-hq/devclaw/commit/1e1daa4e907d39c6e218b3b298fe45ae5e778272))
* **goal:** the slice guard observes the goal, not the clock ([#854](https://github.com/lifekit-hq/devclaw/issues/854)) ([49169f4](https://github.com/lifekit-hq/devclaw/commit/49169f4298e8b51b5bcc00cb98c4bd8cb7439229))
* **harness:** judge the docs against the repository, not the mounted filesystem ([#782](https://github.com/lifekit-hq/devclaw/issues/782)) ([8e70489](https://github.com/lifekit-hq/devclaw/commit/8e704898b46ae2b886e4a81ab144a691b91866f9))
* **health:** close the three advisory findings from the issue-596 close ([#779](https://github.com/lifekit-hq/devclaw/issues/779)) ([58e0b41](https://github.com/lifekit-hq/devclaw/commit/58e0b41e9cb95edeca3f882ccebd6c745d005943))
* **health:** probe every instance-critical filesystem, not just the goals dir ([#776](https://github.com/lifekit-hq/devclaw/issues/776)) ([92a4df0](https://github.com/lifekit-hq/devclaw/commit/92a4df0f317d0fe510a188be7fd9e644e01bafd1))
* **queue:** pause brake keys on failure provenance, never on gate wording ([#829](https://github.com/lifekit-hq/devclaw/issues/829)) ([9ee7232](https://github.com/lifekit-hq/devclaw/commit/9ee7232f78ba45cdbb43a581ae3174d0b5bce23c))
* **queue:** place the branch at run start, capture the baseline after it ([#830](https://github.com/lifekit-hq/devclaw/issues/830)) ([4d85db6](https://github.com/lifekit-hq/devclaw/commit/4d85db698d0bb62ae309f817789483468da43047))
* **tripwire:** the blocked short-circuit drops the context-budget fields; gate the partial on a measured span ([#798](https://github.com/lifekit-hq/devclaw/issues/798)) ([9c7ce8e](https://github.com/lifekit-hq/devclaw/commit/9c7ce8ed0eb7367adb92b9c3807b2d51ce648db0))


### Refactoring

* **arch:** import contracts — the modular monolith's boundaries, CI-enforced ([#843](https://github.com/lifekit-hq/devclaw/issues/843)) ([fc7b6e8](https://github.com/lifekit-hq/devclaw/commit/fc7b6e857ea64a066c2533cc1d0bbb4293faff62))


### Hardening

* **doctor:** ready-labeled issues must carry a parseable acceptance contract ([#796](https://github.com/lifekit-hq/devclaw/issues/796)) ([4f1b5d6](https://github.com/lifekit-hq/devclaw/commit/4f1b5d6b694d54fd443faf3d8e1d3e7784c55ab1))
* **engine:** the sandbox's kernel-side fence — pids-limit, cap-drop ALL, no-new-privileges ([#839](https://github.com/lifekit-hq/devclaw/issues/839)) ([f2a4a3e](https://github.com/lifekit-hq/devclaw/commit/f2a4a3e4a46476dc863f21213af77549829d955e))
* **queue:** fail-loud on direct-dispatch fetch failure when origin… ([#777](https://github.com/lifekit-hq/devclaw/issues/777)) ([eccb16d](https://github.com/lifekit-hq/devclaw/commit/eccb16df03998696194d2cf208c9e4832b6bfbb1))


### Documentation

* 2026-09-06 docs audit — fix 49 drifts, flag 4 rotted docs, collapse INDEX changelog cells ([#835](https://github.com/lifekit-hq/devclaw/issues/835)) ([30b92a3](https://github.com/lifekit-hq/devclaw/commit/30b92a3c8e3f59d3f9c48d251a98bdf0ff38c3ec))
* architecture.md single-writer section + INDEX. ([63e1488](https://github.com/lifekit-hq/devclaw/commit/63e1488327bafb0a215a0116b063585ca81d355d))
* architecture.md step 2, flows/task-execution.md target_branch, INDEX. ([4d85db6](https://github.com/lifekit-hq/devclaw/commit/4d85db698d0bb62ae309f817789483468da43047))
* **audits:** store the 2026-09-05 scorecard and 2026-09-06 engineering audit as snapshots ([#832](https://github.com/lifekit-hq/devclaw/issues/832)) ([9e277a2](https://github.com/lifekit-hq/devclaw/commit/9e277a2f01e08b9774bae554c4b22b83fee318ea))
* **claude:** remove dead .claude/ backtick paths from harness doc ([#781](https://github.com/lifekit-hq/devclaw/issues/781)) ([0967de8](https://github.com/lifekit-hq/devclaw/commit/0967de841a9b007402af116315ae410c18696b75))
* **constitution:** make ADR 0004's shed rule a plan-time Constitution Check gate (2.7.0) ([#821](https://github.com/lifekit-hq/devclaw/issues/821)) ([4c0a41f](https://github.com/lifekit-hq/devclaw/commit/4c0a41f78e21decb38b2082721629b7d10e7379a))
* **constitution:** principle IX — instruct thin, verify thick, verify mechanically (2.8.0) ([#833](https://github.com/lifekit-hq/devclaw/issues/833)) ([8bc7e59](https://github.com/lifekit-hq/devclaw/commit/8bc7e5975f779dfd17ba44b6fe4ab429410dc05f))
* correct ten spec status headers; add the eng-health ratchet (skill + measure script + seed baseline) ([#837](https://github.com/lifekit-hq/devclaw/issues/837)) ([99bc898](https://github.com/lifekit-hq/devclaw/commit/99bc898f47b5b7fa7fa6a431b404ed9bbdfaa7f8))
* **harness:** add the root-cause skill — fix the class, never the instance ([#808](https://github.com/lifekit-hq/devclaw/issues/808)) ([8c9c6bd](https://github.com/lifekit-hq/devclaw/commit/8c9c6bd9e4aade160db4137d58f9456ae41fb3f8))
* move the frozen proposals + ADRs to git history; rewrite the three rotted docs ([#836](https://github.com/lifekit-hq/devclaw/issues/836)) ([88cae95](https://github.com/lifekit-hq/devclaw/commit/88cae95c497f3e9a8d4f61adfe8fb80f30d74342))
* **readme:** rewrite to the gold-standard README shape; drop the dead ROADMAP link ([#840](https://github.com/lifekit-hq/devclaw/issues/840)) ([fbb5bec](https://github.com/lifekit-hq/devclaw/commit/fbb5bec96df353bff9894566aec0739766438049))
* **spec 032:** stamp the implemented status; US4 provisioning is the one open item ([#815](https://github.com/lifekit-hq/devclaw/issues/815)) ([677f290](https://github.com/lifekit-hq/devclaw/commit/677f2907f0dd4949f4938816b0a06706a2351b98))
* **spec:** 037 loop-shape demolition — Draft, awaiting clarify ([#842](https://github.com/lifekit-hq/devclaw/issues/842)) ([cdcecea](https://github.com/lifekit-hq/devclaw/commit/cdcecea24a29bdfd5d4811ce5bc0009f2e6782cc))
* **spec:** spec 030 — environment-capability admission (clarified) ([#791](https://github.com/lifekit-hq/devclaw/issues/791)) ([8f92936](https://github.com/lifekit-hq/devclaw/commit/8f929366b39fe9fa8a5a8708edaaf433a3e7dfc0))
* **spec:** spec 034 — worker file memory, committed as clarified draft ([#822](https://github.com/lifekit-hq/devclaw/issues/822)) ([7bf37f0](https://github.com/lifekit-hq/devclaw/commit/7bf37f0a789c37f7e9a49e20a65862898b539d62))

## [1.0.0](https://github.com/lifekit-hq/devclaw/compare/v0.6.0...v1.0.0) (2026-08-31)


### ⚠ BREAKING CHANGES

* **server:** kill the prose lane and the kind-alias tools — the ticket is the only doorway ([#750](https://github.com/lifekit-hq/devclaw/issues/750))

### Features

* **dispatch:** retire prose-only path — auto-file intake + goal lane… ([#727](https://github.com/lifekit-hq/devclaw/issues/727)) ([eb3d56f](https://github.com/lifekit-hq/devclaw/commit/eb3d56f3c4564988550b4ebdd18d50c4c6217f24))
* **doctor:** ship slice_hold_count column check — issue [#728](https://github.com/lifekit-hq/devclaw/issues/728) ([#739](https://github.com/lifekit-hq/devclaw/issues/739)) ([73cc0d5](https://github.com/lifekit-hq/devclaw/commit/73cc0d56d8980e6d1857d80a0c3f18544a2f92e8))
* **goal:** merge-on-close — an achieved goal closes merged, or it does not close (spec 025 US1) ([#735](https://github.com/lifekit-hq/devclaw/issues/735)) ([30bfe33](https://github.com/lifekit-hq/devclaw/commit/30bfe3342e76e3f357b57843eef1ef9cd977842b))
* **goal:** quiet mode — only instance-dead pings while armed, everything else recorded (spec 025 US3) ([#737](https://github.com/lifekit-hq/devclaw/issues/737)) ([2f6194d](https://github.com/lifekit-hq/devclaw/commit/2f6194dd5ac5d2b047804e63a5cdb261875a9a47))
* **goal:** repo brief carries a code-map pointer so workers stop re-deriving the codebase (spec 029) ([#759](https://github.com/lifekit-hq/devclaw/issues/759)) ([24ce546](https://github.com/lifekit-hq/devclaw/commit/24ce5460772157fc83b0702130ebbe3d118f6c1a))
* **goal:** self-deploy on merge — quiescence-gated trigger, probe + one rollback (spec 025 US2) ([#736](https://github.com/lifekit-hq/devclaw/issues/736)) ([6864951](https://github.com/lifekit-hq/devclaw/commit/68649512309273f4b9227cb7cabc3f3d52217f91))
* **goal:** surface instance health drift — disk, orphaned volumes, stale workspaces (spec 027) ([#757](https://github.com/lifekit-hq/devclaw/issues/757)) ([acbc2f4](https://github.com/lifekit-hq/devclaw/commit/acbc2f4ef6d24402d226adac23f9fcd9e3e16597))
* **goal:** ticket as contract — slot exemption for the issue lane, judged-revision log, issue template (spec 024) ([#741](https://github.com/lifekit-hq/devclaw/issues/741)) ([33a8287](https://github.com/lifekit-hq/devclaw/commit/33a8287fd109b0524b20e5cd74739b3131adc613))
* **queue:** evidence-based settle — a task that dies without a result line consults the workspace before fail+wipe ([#756](https://github.com/lifekit-hq/devclaw/issues/756)) ([95562d5](https://github.com/lifekit-hq/devclaw/commit/95562d5a168256ef8f00467154a692fc56db504c))
* **server:** event-driven triggers — webhooks wake the machinery, grading on issue events (spec 023) ([#740](https://github.com/lifekit-hq/devclaw/issues/740)) ([60e1538](https://github.com/lifekit-hq/devclaw/commit/60e1538db17bd2810a847bc14de0d4235b1824aa))
* **store:** retention for settled tasks' result_json — the DB's biggest payload had none ([#755](https://github.com/lifekit-hq/devclaw/issues/755)) ([2b209f4](https://github.com/lifekit-hq/devclaw/commit/2b209f4583a15b379f7110f1a89c93d5eac9a055))


### Bug Fixes

* **deploy:** a set-but-invalid registry token fails LOUD instead of 401ing inside the sandbox ([#761](https://github.com/lifekit-hq/devclaw/issues/761)) ([c3b8f91](https://github.com/lifekit-hq/devclaw/commit/c3b8f918d0211a263e9eee3f4eff12614bc02912))
* **goal:** one home for the completion-contract heading — intake wrote "Done when", the reader matched only "Acceptance" ([#760](https://github.com/lifekit-hq/devclaw/issues/760)) ([fe2c466](https://github.com/lifekit-hq/devclaw/commit/fe2c4669aed7aefc3bb3ce08369ffe71c156c0e8))
* **loom:** parse the dated usage-limit reset wording + trust stated resets up to 7d ([#752](https://github.com/lifekit-hq/devclaw/issues/752)) ([a9c2873](https://github.com/lifekit-hq/devclaw/commit/a9c2873e60d4c187c9fc856c12dba4734c53e896))
* **queue:** reset workspace to origin/default on direct dispatch (spec 028) ([#758](https://github.com/lifekit-hq/devclaw/issues/758)) ([cf64892](https://github.com/lifekit-hq/devclaw/commit/cf648922f0208cf2be914bb1ede1d1dae3a0b5db))
* **store:** normalize event ts to ms at the single writer — seconds-scale runner ts read as 1970 and got pruned as ancient ([#753](https://github.com/lifekit-hq/devclaw/issues/753)) ([c2e98ca](https://github.com/lifekit-hq/devclaw/commit/c2e98ca7503c9bb30405376343071d9784341565))


### Refactoring

* **quality:** retire the declared-scope gate and make gate consultation observable ([#762](https://github.com/lifekit-hq/devclaw/issues/762)) ([#763](https://github.com/lifekit-hq/devclaw/issues/763)) ([7b20419](https://github.com/lifekit-hq/devclaw/commit/7b204191d241c7f8cb07be22fffc2ab28e708a53))
* **queue:** demolish the program/DAG lane + dormant fan-out (spec 022 US3, T012-T015) ([#743](https://github.com/lifekit-hq/devclaw/issues/743)) ([e3be18f](https://github.com/lifekit-hq/devclaw/commit/e3be18faa7a394c40c60d3e3f7c86359fc9b3665))
* **server:** kill the prose lane and the kind-alias tools — the ticket is the only doorway ([#750](https://github.com/lifekit-hq/devclaw/issues/750)) ([c2a4ed8](https://github.com/lifekit-hq/devclaw/commit/c2a4ed86e4983e5dec2d2f9f4f0c418f5db639c9))
* **state:** prune the program/DAG lane's dead remnants + fix the tool re-export drift ([#747](https://github.com/lifekit-hq/devclaw/issues/747)) ([4e96dcf](https://github.com/lifekit-hq/devclaw/commit/4e96dcfcd93c2583f630336e7a1b8499d1c78f42))
* **store:** delete the four spent one-shot migrations ([#749](https://github.com/lifekit-hq/devclaw/issues/749)) ([e00de4d](https://github.com/lifekit-hq/devclaw/commit/e00de4d6d8b0ac67be65767b7bea1cc2a329a464))
* **store:** drop the program-lane remnants — the 022 demolition's store tail ([#754](https://github.com/lifekit-hq/devclaw/issues/754)) ([646f254](https://github.com/lifekit-hq/devclaw/commit/646f254fe0498799f5e057472df2fbc3a533c49b))


### Documentation

* adopt the repo gold standard ([#695](https://github.com/lifekit-hq/devclaw/issues/695)) ([#745](https://github.com/lifekit-hq/devclaw/issues/745)) ([b3f8fbf](https://github.com/lifekit-hq/devclaw/commit/b3f8fbf2fb41cda576e312b573bc2b20b7045b77))
* restore the .claude/hooks section — the deletion asserted something false ([#764](https://github.com/lifekit-hq/devclaw/issues/764)) ([3f0f94a](https://github.com/lifekit-hq/devclaw/commit/3f0f94a7e345aec63d13213a22e9ebb8ec63e3da))
* **spec:** park 007 with an owner and a live resume condition ([#742](https://github.com/lifekit-hq/devclaw/issues/742)) ([6db0f67](https://github.com/lifekit-hq/devclaw/commit/6db0f6747f57270b0c527772adc0d7482046259c))
* **spec:** park 023/024 with an explicit owner and resume condition ([#731](https://github.com/lifekit-hq/devclaw/issues/731)) ([699e908](https://github.com/lifekit-hq/devclaw/commit/699e908f965f0d938abb8334be1823d92dfc0c4c))
* **specs:** reconcile phantom-unchecked bookkeeping in 012-us3 and the churn-brake tinyspec ([#734](https://github.com/lifekit-hq/devclaw/issues/734)) ([d3862a7](https://github.com/lifekit-hq/devclaw/commit/d3862a7ebd4bbae10cf90d0e8eedabb209b9f4f4))
* **specs:** renumber dispatch-brief-budget 025 → 026 — two specs claimed 025 ([#751](https://github.com/lifekit-hq/devclaw/issues/751)) ([25fe45b](https://github.com/lifekit-hq/devclaw/commit/25fe45b040c69da4f9820132e82995116e475b10))

## [0.6.0](https://github.com/lifekit-hq/devclaw/compare/v0.5.2...v0.6.0) (2026-08-28)


### Features

* [Repo notes — observations handed back by previous devclaw runs… ([#684](https://github.com/lifekit-hq/devclaw/issues/684)) ([e0a4943](https://github.com/lifekit-hq/devclaw/commit/e0a4943ec2c0a65696eaacc6a13da4ac2de87451))
* **console:** eval-outcome + cycle-report row drill-ins (issue [#682](https://github.com/lifekit-hq/devclaw/issues/682) inc 1) ([#696](https://github.com/lifekit-hq/devclaw/issues/696)) ([ab8b49a](https://github.com/lifekit-hq/devclaw/commit/ab8b49a7d200b8dc5b43b1368abec7f787b3aa59))
* **control:** clear_usage_pause — the operator's "I fixed the cause" verb ([#663](https://github.com/lifekit-hq/devclaw/issues/663)) ([533e1a1](https://github.com/lifekit-hq/devclaw/commit/533e1a186109af06430814108b222c4045fefc12))
* **dispatch:** issue-keyed companion dispatch — spec 022 US1 ([#723](https://github.com/lifekit-hq/devclaw/issues/723)) ([4db3df5](https://github.com/lifekit-hq/devclaw/commit/4db3df57b4704d8a22340efed8192275839ad873))
* **doctor:** manifest drift detection + guided migration (spec 016 US3) ([#676](https://github.com/lifekit-hq/devclaw/issues/676)) ([af2759b](https://github.com/lifekit-hq/devclaw/commit/af2759b633d7a53e261288c32c63e3ac03c8186c))
* **doctor:** read-only zero-LLM instance + project diagnostics (spec 016 US1) ([#674](https://github.com/lifekit-hq/devclaw/issues/674)) ([73b6d30](https://github.com/lifekit-hq/devclaw/commit/73b6d307aed5576a0e613162a96a80e91eaf022f))
* **engine:** declare the enforced sandbox sizing to the worker — spec 020 US3 ([#705](https://github.com/lifekit-hq/devclaw/issues/705)) ([afbd1fa](https://github.com/lifekit-hq/devclaw/commit/afbd1fa72a33514d056cd648993115e7dc833758))
* **engine:** registry-read token crosses into the sandbox for npm ci ([#724](https://github.com/lifekit-hq/devclaw/issues/724)) ([fb9a9bc](https://github.com/lifekit-hq/devclaw/commit/fb9a9bc158561822900f585cb4095d99f64abf0f))
* **goal:** done_when defaults to the referenced issues' live acceptance scenarios (spec 019 US2) ([#691](https://github.com/lifekit-hq/devclaw/issues/691)) ([96bb61b](https://github.com/lifekit-hq/devclaw/commit/96bb61bc3ac0c7a5cf7eaaf2ad47759551f1306b))
* **goal:** goal-as-pointer — first-class issue refs, fetched live at dispatch (spec 019 US1) ([#687](https://github.com/lifekit-hq/devclaw/issues/687)) ([d95c7dc](https://github.com/lifekit-hq/devclaw/commit/d95c7dc3333f02450e43457182e13dcc5502e7b8))
* **goal:** readiness-gated references + one issue, one live goal (spec 019 US4) ([#693](https://github.com/lifekit-hq/devclaw/issues/693)) ([85037c5](https://github.com/lifekit-hq/devclaw/commit/85037c502be01fc0b57deabea70d30f4f679bf78))
* **goal:** sandbox OOM legibility — spec 020 (US1) + full spec artifacts ([#703](https://github.com/lifekit-hq/devclaw/issues/703)) ([074c218](https://github.com/lifekit-hq/devclaw/commit/074c218ab26658ace9a9a32b76dfe12a497a7411))
* **goal:** the issue-less lane pinned + docs — spec 019 built in full (US5 + polish) ([#694](https://github.com/lifekit-hq/devclaw/issues/694)) ([1143c17](https://github.com/lifekit-hq/devclaw/commit/1143c17379ce5e15be9d8e87ef2d1b30e4df6894))
* **goal:** the length budget — essays with refs are refused at the doorway (spec 019 US3) ([#692](https://github.com/lifekit-hq/devclaw/issues/692)) ([4028e93](https://github.com/lifekit-hq/devclaw/commit/4028e93c87b9935c2f38fe969802f516914788e1))
* **goal:** verify_cmd overridable after goal creation — issue [#711](https://github.com/lifekit-hq/devclaw/issues/711) ([#715](https://github.com/lifekit-hq/devclaw/issues/715)) ([ff62fd9](https://github.com/lifekit-hq/devclaw/commit/ff62fd9d9d5f9dd590c88fafa07cf9b61dfa0e2d))
* **harness:** adopt the tinyspec small-task lane (issue [#668](https://github.com/lifekit-hq/devclaw/issues/668), harness side) ([#669](https://github.com/lifekit-hq/devclaw/issues/669)) ([e8fae42](https://github.com/lifekit-hq/devclaw/commit/e8fae42f5894391a133110c7a53b76c58ce0b99f))
* **harness:** adopt verify-tasks + trace extensions (vetted, pinned) ([#671](https://github.com/lifekit-hq/devclaw/issues/671)) ([7d17320](https://github.com/lifekit-hq/devclaw/commit/7d1732092fc116c75451b1a4f607fd23dc3f6864))
* **harness:** register the tiny lane as a workflow — the registry now lists both lanes ([#670](https://github.com/lifekit-hq/devclaw/issues/670)) ([101e8cd](https://github.com/lifekit-hq/devclaw/commit/101e8cd83bafaf4a57e17f4c44cf7734dc4e0452))
* **intake:** acceptance scenarios become executable ground truth (spec 015 US1) ([#680](https://github.com/lifekit-hq/devclaw/issues/680)) ([4f0f76e](https://github.com/lifekit-hq/devclaw/commit/4f0f76e0e2247aa9f7ea93b9d22e55b18151ef19))
* **issues:** one schema, one doorway for machine-filed issues (spec 014) ([#677](https://github.com/lifekit-hq/devclaw/issues/677)) ([6a01359](https://github.com/lifekit-hq/devclaw/commit/6a01359f4ffec32bced0bb274fc0cd4d7768b382)), closes [#666](https://github.com/lifekit-hq/devclaw/issues/666)
* **manifest:** devclaw.json per-project manifest + consumption seams (spec 016 US2) ([#675](https://github.com/lifekit-hq/devclaw/issues/675)) ([7bf9b65](https://github.com/lifekit-hq/devclaw/commit/7bf9b6519c5a2fc0c3dcd7479115dbe38fc01f05))
* **queue:** per-project sandbox sizing — spec 020 US4 ([#706](https://github.com/lifekit-hq/devclaw/issues/706)) ([8e106b0](https://github.com/lifekit-hq/devclaw/commit/8e106b05b2b20a1c6a860fde22f9bd2ed1e2439a))
* **runner:** context tripwire — land the session before the wall (spec 021 US2) ([#712](https://github.com/lifekit-hq/devclaw/issues/712)) ([6e9e7c8](https://github.com/lifekit-hq/devclaw/commit/6e9e7c830472a396aa826eabadac8e1d5224856e))
* **runner:** OOM-killer shield — spec 020 US2 ([#704](https://github.com/lifekit-hq/devclaw/issues/704)) ([956e23c](https://github.com/lifekit-hq/devclaw/commit/956e23ce023e8fcebaef7f78325f709d9761f95c))
* **runner:** read-side diet + spec-021 polish (US3) ([#713](https://github.com/lifekit-hq/devclaw/issues/713)) ([ffc8c4d](https://github.com/lifekit-hq/devclaw/commit/ffc8c4dc80626aa5947512d4a94f298e7095c36c))
* **runner:** worker context-budget US1 — harness-enforced one-slice sessions (spec 021) ([#708](https://github.com/lifekit-hq/devclaw/issues/708)) ([ed971fb](https://github.com/lifekit-hq/devclaw/commit/ed971fbf74c89db2b60643cc2225a3fd9ed0a2bc))
* **telemetry:** ground-truth distinct-PR merge state via the pr_ledger (spec 018 US2) ([#688](https://github.com/lifekit-hq/devclaw/issues/688)) ([3f47d55](https://github.com/lifekit-hq/devclaw/commit/3f47d55ee9d2bfd73ac2e912f963ed7ae6fa0901))
* **telemetry:** per-goal convergence replaces the verdict-weighted first-pass rate (spec 018 US1) ([#686](https://github.com/lifekit-hq/devclaw/issues/686)) ([a9b9ef1](https://github.com/lifekit-hq/devclaw/commit/a9b9ef1ea949bd35d52e5b3b4b5dbd9f205063f0))
* **telemetry:** steering split + the final scorecard wire shape (spec 018 US3 + polish) ([#690](https://github.com/lifekit-hq/devclaw/issues/690)) ([21763ad](https://github.com/lifekit-hq/devclaw/commit/21763ad7d98c2406dd9e5516091824e416facdcd))
* **telemetry:** the finish line, machine-checked — ratchet thresholds as config (spec 018 US4) ([#689](https://github.com/lifekit-hq/devclaw/issues/689)) ([f237e3e](https://github.com/lifekit-hq/devclaw/commit/f237e3ec9cf66c82b30a6a0ae6bbeae608dc93b3))
* **validation:** the live-validation loop — validate_product, qa goals, deploy trigger (spec 015 US2+US3) ([#683](https://github.com/lifekit-hq/devclaw/issues/683)) ([75580b9](https://github.com/lifekit-hq/devclaw/commit/75580b961b593f4dff6a876d0c409449317ab9af)), closes [#667](https://github.com/lifekit-hq/devclaw/issues/667)


### Bug Fixes

* **console:** the bundle path is one directory too deep since the [#625](https://github.com/lifekit-hq/devclaw/issues/625) split ([#672](https://github.com/lifekit-hq/devclaw/issues/672)) ([9e47e2a](https://github.com/lifekit-hq/devclaw/commit/9e47e2a3434ed9610a6cb53f267bd566b2db7557))
* **deploy:** sandbox sizing knobs actually reach the devclaw-mcp container ([#701](https://github.com/lifekit-hq/devclaw/issues/701)) ([364fddd](https://github.com/lifekit-hq/devclaw/commit/364fdddf39c673cbebc2f24c3a75b24940b3ac14))
* **goal:** auth-pause ping names the exact credential path and verification step ([#698](https://github.com/lifekit-hq/devclaw/issues/698)) ([95be86d](https://github.com/lifekit-hq/devclaw/commit/95be86d0c75c081ed03c02b6eadd27186cf50594))
* **goal:** done-gate existence-only flip yields to mechanical verify evidence; downgrades say why ([#699](https://github.com/lifekit-hq/devclaw/issues/699)) ([c1ce317](https://github.com/lifekit-hq/devclaw/commit/c1ce3173cae2940620c49d5ebd112d347725e3ae))
* **goal:** the donegate churn brake holds — machine steering never unblocks a parked goal ([#685](https://github.com/lifekit-hq/devclaw/issues/685)) ([1de089f](https://github.com/lifekit-hq/devclaw/commit/1de089f8c6c3226782567e7233292f12ada4b058))
* **sandbox:** bake Chromium system deps into the sandbox image ([#725](https://github.com/lifekit-hq/devclaw/issues/725)) ([158efe3](https://github.com/lifekit-hq/devclaw/commit/158efe37dfb1b2fd6d4ff586009708f6ff4e5101))
* **server:** route registration order is a contract — console redirects last ([#673](https://github.com/lifekit-hq/devclaw/issues/673)) ([b32fc00](https://github.com/lifekit-hq/devclaw/commit/b32fc003ca34a71443c1274bd2647cee114953da))
* **tests:** main-branch-guard test reads the committed hook when the working tree can't serve it ([#681](https://github.com/lifekit-hq/devclaw/issues/681)) ([d347070](https://github.com/lifekit-hq/devclaw/commit/d347070606ec53b9b62e7b9d0386077c6654a1d3))
* **trend:** gate owner notification on the retrospective verdict ([#678](https://github.com/lifekit-hq/devclaw/issues/678)) ([bd74e55](https://github.com/lifekit-hq/devclaw/commit/bd74e554dd99563bb2faead311d60989341b484c))
* **trend:** remove the owner-notification channel — trends surface in the digest only ([#720](https://github.com/lifekit-hq/devclaw/issues/720)) ([d43ab12](https://github.com/lifekit-hq/devclaw/commit/d43ab12b180b30ffe32ffb9ab0990bc9431e3adb))


### Documentation

* **specs:** specs 014 (error-issue doorway) + 015 (live-validation loop) from the 2026-08-24 grill ([#664](https://github.com/lifekit-hq/devclaw/issues/664)) ([2d7daed](https://github.com/lifekit-hq/devclaw/commit/2d7daed4c91da2e42bf141f927466156bf66144e))
* **spec:** the one-lane arc — specs 022 (clarified) + 023/024 (direction drafts) ([#719](https://github.com/lifekit-hq/devclaw/issues/719)) ([c4e8295](https://github.com/lifekit-hq/devclaw/commit/c4e829554b954e857282a39f38ade234e7ae95b2))
* symmetric test ratchet + net-LOC visibility — ruled by Denys 2026-08-27 ([#721](https://github.com/lifekit-hq/devclaw/issues/721)) ([400da06](https://github.com/lifekit-hq/devclaw/commit/400da06769f078c1f71382db99162b7619ccac4b))

## [0.5.2](https://github.com/lifekit-hq/devclaw/compare/v0.5.1...v0.5.2) (2026-08-24)


### Bug Fixes

* **runner:** forward the setup-token across the agent-env allowlist ([#661](https://github.com/lifekit-hq/devclaw/issues/661)) ([83eb3f0](https://github.com/lifekit-hq/devclaw/commit/83eb3f051496ae2b06f9b326aa90ef143a6f8e00))

## [0.5.1](https://github.com/lifekit-hq/devclaw/compare/v0.5.0...v0.5.1) (2026-08-24)


### Refactoring

* **config:** one doorway for DEVCLAW_* configuration ([#654](https://github.com/lifekit-hq/devclaw/issues/654)) ([5868a33](https://github.com/lifekit-hq/devclaw/commit/5868a33031ee88672dceaed57832ca8b59a0833f))
* **goal:** devclaw does not merge — delete auto-merge and the PR-stack reconciler ([#641](https://github.com/lifekit-hq/devclaw/issues/641)) ([#647](https://github.com/lifekit-hq/devclaw/issues/647)) ([44bd78c](https://github.com/lifekit-hq/devclaw/commit/44bd78c254f1e9fba31c89e59a4ec2332aa37b0d))
* **goal:** GoalState splits into status/content mixins mirroring the store ([#659](https://github.com/lifekit-hq/devclaw/issues/659)) ([2278181](https://github.com/lifekit-hq/devclaw/commit/2278181544b8c3aae66269cf54e6c942ff413f38))
* **host-resources:** move the memory probes out of task_queue ([#655](https://github.com/lifekit-hq/devclaw/issues/655)) ([025e340](https://github.com/lifekit-hq/devclaw/commit/025e34065572ee9098a4f8374797f3df76ac77b1))
* **procutil:** one subprocess boundary — collapse seven identical _run copies ([#652](https://github.com/lifekit-hq/devclaw/issues/652)) ([a304665](https://github.com/lifekit-hq/devclaw/commit/a30466524bfe091529269630984e09c96880e9a3))
* **quality:** move the task-gate adapters out of task_queue into quality/task_gates ([#653](https://github.com/lifekit-hq/devclaw/issues/653)) ([00939a0](https://github.com/lifekit-hq/devclaw/commit/00939a09e8207cec8b3a991e06ea22b9b85d5bd1))
* **queue:** split TaskQueue into settle/programs/admission mixins ([#660](https://github.com/lifekit-hq/devclaw/issues/660)) ([352a1f6](https://github.com/lifekit-hq/devclaw/commit/352a1f6366e37bb919e02161c146385ce1b00050))
* **server:** split the tools.py monolith into a tools/ package by domain ([#650](https://github.com/lifekit-hq/devclaw/issues/650)) ([8ddb5f9](https://github.com/lifekit-hq/devclaw/commit/8ddb5f97d6fa383438d7b1dc37da8c4034d471e1))
* **state-store:** events/traces and eval-outcome families become mixins ([#658](https://github.com/lifekit-hq/devclaw/issues/658)) ([8608a39](https://github.com/lifekit-hq/devclaw/commit/8608a39781f89cb641baf7fc4fb4682b5f3f43cf))
* **state-store:** the schema is a module, not a 337-line method ([#657](https://github.com/lifekit-hq/devclaw/issues/657)) ([06cfa8d](https://github.com/lifekit-hq/devclaw/commit/06cfa8da70721baf27797ec29d6088ee8a42882d))


### Hardening

* **server:** timing-safe token compare + drop stale OpenHands description ([#649](https://github.com/lifekit-hq/devclaw/issues/649)) ([a574041](https://github.com/lifekit-hq/devclaw/commit/a574041b3bf7c2f5397ab749807e270b4d9e1e99))
* **types:** mypy gate at zero errors — fix the 183 type-lies it found ([#651](https://github.com/lifekit-hq/devclaw/issues/651)) ([7ffd75d](https://github.com/lifekit-hq/devclaw/commit/7ffd75d9069321d9369e01c6ea83e77b6a3cfc66))


### Documentation

* **rules:** an increment is the unit of review, not of commitment ([#632](https://github.com/lifekit-hq/devclaw/issues/632)) ([463ebd5](https://github.com/lifekit-hq/devclaw/commit/463ebd5356f6b400fa5f2943232012dc4ddcad78))

## [0.5.0](https://github.com/lifekit-hq/devclaw/compare/v0.4.1...v0.5.0) (2026-08-23)


### Features

* **deploy:** the instance's OAuth credential lives in the repo, not on the box ([#645](https://github.com/lifekit-hq/devclaw/issues/645)) ([7f6819c](https://github.com/lifekit-hq/devclaw/commit/7f6819cd8eec858ee62d37b589f71bfe8e3a2538))
* **engine:** a setup-token that reaches BOTH cognition surfaces, not just the host half ([#644](https://github.com/lifekit-hq/devclaw/issues/644)) ([2c0128b](https://github.com/lifekit-hq/devclaw/commit/2c0128bab5a8ffd76a433c549a1060b6596a0ddb))
* **goal:** an increment knows what its siblings delivered (spec 012 US1) ([#609](https://github.com/lifekit-hq/devclaw/issues/609)) ([0af2660](https://github.com/lifekit-hq/devclaw/commit/0af2660ce22a6a6d77c4941b12685dabf55a9e22))
* **goal:** author a saga from named slots, not prose (spec 012 US2) ([#635](https://github.com/lifekit-hq/devclaw/issues/635)) ([a9ac193](https://github.com/lifekit-hq/devclaw/commit/a9ac19310b928d07d0b7a6c4b0b12518ae1c794c))
* **goal:** one goal per project — the single-writer default (spec 010 P1) ([#618](https://github.com/lifekit-hq/devclaw/issues/618)) ([203706e](https://github.com/lifekit-hq/devclaw/commit/203706e3448543524d52f74be3cd9022e2fd5511))
* **goal:** planned [P] fan-out with a serial merge queue (spec 010 FR-101/FR-102) ([#639](https://github.com/lifekit-hq/devclaw/issues/639)) ([8f9b78b](https://github.com/lifekit-hq/devclaw/commit/8f9b78bf5fd2c882cbd6a9eebc7443d88315a40f))
* **intake:** a work item carries its expected increment count (spec 012 US3) ([#633](https://github.com/lifekit-hq/devclaw/issues/633)) ([9a62455](https://github.com/lifekit-hq/devclaw/commit/9a62455cf7a1b7c22d5416cb5ff359f619b8c86a))
* **quality:** hold a [P] increment to its declared file scope (spec 010 FR-103) ([#637](https://github.com/lifekit-hq/devclaw/issues/637)) ([de84e61](https://github.com/lifekit-hq/devclaw/commit/de84e61de9f0ad0051b7c3cd8f70da64a2545992))
* **queue:** one definition of the change — materialize it once, mechanically (spec 013, [#630](https://github.com/lifekit-hq/devclaw/issues/630)) ([#643](https://github.com/lifekit-hq/devclaw/issues/643)) ([ceffdba](https://github.com/lifekit-hq/devclaw/commit/ceffdba4c66ec7d2fa01ac5d0de3c0896b6756a3))
* **resources:** devclaw releases the durable host resources it creates ([#595](https://github.com/lifekit-hq/devclaw/issues/595)) ([#606](https://github.com/lifekit-hq/devclaw/issues/606)) ([a4f4142](https://github.com/lifekit-hq/devclaw/commit/a4f41428223edc08ea6183c6a7637bb51e078d67))


### Bug Fixes

* **console:** the Plan tab shows the speckit contract, not a file nobody writes ([#624](https://github.com/lifekit-hq/devclaw/issues/624)) ([237b8b0](https://github.com/lifekit-hq/devclaw/commit/237b8b097f24895c24006de27bbc337703d2a9b7))
* **onboard:** deliver the generated docs instead of dropping them ([#598](https://github.com/lifekit-hq/devclaw/issues/598)) ([#629](https://github.com/lifekit-hq/devclaw/issues/629)) ([933733f](https://github.com/lifekit-hq/devclaw/commit/933733faba83538a894a1b89bdb39fac2fb07e6b))


### Refactoring

* **goal:** delete PLAN.md — a dead concept with live code ([#622](https://github.com/lifekit-hq/devclaw/issues/622)) ([398c898](https://github.com/lifekit-hq/devclaw/commit/398c898f3923ecf9194594d3b22a072d3de75c18))
* **goal:** one migration, one cutoff — the goal-layer legacy shapes ([#616](https://github.com/lifekit-hq/devclaw/issues/616)) ([#638](https://github.com/lifekit-hq/devclaw/issues/638)) ([a514d33](https://github.com/lifekit-hq/devclaw/commit/a514d33038b1a4938e97d7202779179573e1150e))
* **goal:** one migration, one cutoff — views stop being read back ([#617](https://github.com/lifekit-hq/devclaw/issues/617)) ([#634](https://github.com/lifekit-hq/devclaw/issues/634)) ([b3e7fa0](https://github.com/lifekit-hq/devclaw/commit/b3e7fa06c0e6b8d4bd3a442caf828b353ba1445a))
* **queue:** one migration, one cutoff — the queue-layer legacy branches ([#616](https://github.com/lifekit-hq/devclaw/issues/616)) ([#640](https://github.com/lifekit-hq/devclaw/issues/640)) ([645a566](https://github.com/lifekit-hq/devclaw/commit/645a5667f0872f2a5c34489eb156b7b83865e708))
* **runner:** one home for worker-kind instructions ([#621](https://github.com/lifekit-hq/devclaw/issues/621)) ([7a2f519](https://github.com/lifekit-hq/devclaw/commit/7a2f519160b056bc0fef55c143b441d0677e2fa8))
* **server:** split http.py into route modules; console becomes a top-level product ([#625](https://github.com/lifekit-hq/devclaw/issues/625)) ([806363e](https://github.com/lifekit-hq/devclaw/commit/806363eceb68c513ba211198d419f46151cf3fc5))
* **telemetry:** one migration, one cutoff — delete the response_preview read path ([#636](https://github.com/lifekit-hq/devclaw/issues/636)) ([8c589e8](https://github.com/lifekit-hq/devclaw/commit/8c589e872f07145de60a23b21364f03a54a4a4f9))


### Documentation

* retire the OpenHands vocabulary — the dependency went, the words stayed ([#623](https://github.com/lifekit-hq/devclaw/issues/623)) ([678e7f6](https://github.com/lifekit-hq/devclaw/commit/678e7f6af042f3816ba87344809f54a9208baff0))
* **rules:** the auto-loaded harness map must point at code that exists ([#620](https://github.com/lifekit-hq/devclaw/issues/620)) ([9bd7dff](https://github.com/lifekit-hq/devclaw/commit/9bd7dff7bfb16859f496fbf76d12ed4cd9b66add))
* **spec:** 010 and 012 are implemented in full — say so where it rots otherwise ([#642](https://github.com/lifekit-hq/devclaw/issues/642)) ([770c246](https://github.com/lifekit-hq/devclaw/commit/770c246cef25fcec4e202d57bdd95e32bfa92538))
* **spec:** 012 — record WHY a unit of work has no authoring schema ([#608](https://github.com/lifekit-hq/devclaw/issues/608)) ([02e14f1](https://github.com/lifekit-hq/devclaw/commit/02e14f11050e540273e5d612ee9be7af40e8ceb0))
* **spec:** 013 — one definition of the change ([#630](https://github.com/lifekit-hq/devclaw/issues/630)) ([#631](https://github.com/lifekit-hq/devclaw/issues/631)) ([99128e2](https://github.com/lifekit-hq/devclaw/commit/99128e290ee9aacefa033c61a7d9e0a06033858b))
* **specs:** fix 010/012 boundary defects found in pre-implementation review ([#607](https://github.com/lifekit-hq/devclaw/issues/607)) ([3d3b963](https://github.com/lifekit-hq/devclaw/commit/3d3b9636ba9b6a524f548888795b1aba2014179c))
* **specs:** status audit — shipped specs looked unbuilt to the worker brief ([#604](https://github.com/lifekit-hq/devclaw/issues/604)) ([a2bca97](https://github.com/lifekit-hq/devclaw/commit/a2bca9707e173b668cd83759ca6f4792421021d1))

## [0.4.1](https://github.com/lifekit-hq/devclaw/compare/v0.4.0...v0.4.1) (2026-08-22)


### Documentation

* **spec:** 012 — saga & unit-of-work prompt contract ([#602](https://github.com/lifekit-hq/devclaw/issues/602)) ([618b386](https://github.com/lifekit-hq/devclaw/commit/618b386684d9e4e59e1a86b689ef18ae94c80ec4))
* **spec:** draft spec 010 — unit of work & planned parallelism (encodes the 2026-08-18 [#553](https://github.com/lifekit-hq/devclaw/issues/553) ruling) ([#603](https://github.com/lifekit-hq/devclaw/issues/603)) ([da795d3](https://github.com/lifekit-hq/devclaw/commit/da795d33828a9cd7fb0d63c1e7e9fcb515635bef))

## [0.4.0](https://github.com/lifekit-hq/devclaw/compare/v0.3.1...v0.4.0) (2026-08-22)


### Features

* Build the instance usage surface described in issue… ([#589](https://github.com/lifekit-hq/devclaw/issues/589)) ([875aa4d](https://github.com/lifekit-hq/devclaw/commit/875aa4d0e5c226a7151e0562316a9554215db0b5))


### Bug Fixes

* **sandbox:** the repo's own .claude/ never reaches the worker; verify gate can't be masked by a pipe ([#585](https://github.com/lifekit-hq/devclaw/issues/585)) ([1fe6f85](https://github.com/lifekit-hq/devclaw/commit/1fe6f8509f6dbe4cf4f82c8ce48a48da8adb1e5b))
* **self-issue:** grade_backlog — skip issues with open linked PRs ([#576](https://github.com/lifekit-hq/devclaw/issues/576)) ([#586](https://github.com/lifekit-hq/devclaw/issues/586)) ([6bf407a](https://github.com/lifekit-hq/devclaw/commit/6bf407a9ef990771e5f4a0a65a8c1223687d972f))
* **speckit:** ship the vendored scaffold in the wheel — onboard was broken in every install ([#590](https://github.com/lifekit-hq/devclaw/issues/590)) ([cd2969c](https://github.com/lifekit-hq/devclaw/commit/cd2969ced8d1b523b3fa51f8b67cc6627ab55bba)), closes [#588](https://github.com/lifekit-hq/devclaw/issues/588)

## [0.3.1](https://github.com/lifekit-hq/devclaw/compare/v0.3.0...v0.3.1) (2026-08-21)


### Bug Fixes

* **evaluator:** "present" is existence evidence only when it describes a FILE ([#584](https://github.com/lifekit-hq/devclaw/issues/584)) ([91ab826](https://github.com/lifekit-hq/devclaw/commit/91ab826c929664c1755be26e15bfea0a4745b39b))
* **evaluator:** done_when is repository behavior — delivery ceremony never becomes a clause ([#579](https://github.com/lifekit-hq/devclaw/issues/579)) ([5d194c5](https://github.com/lifekit-hq/devclaw/commit/5d194c5ff69b049e59713aad6b305894713fb40f))
* **sandcastle:** stage the sandbox identity copies where the host can bind them ([#582](https://github.com/lifekit-hq/devclaw/issues/582)) ([9d4f416](https://github.com/lifekit-hq/devclaw/commit/9d4f41651bc8c292a19220131ef14172ea9125b4))

## [0.3.0](https://github.com/lifekit-hq/devclaw/compare/v0.2.0...v0.3.0) (2026-08-19)


### Features

* **delivery:** Claude-Code-style PR bodies (## Summary / ## Testing) ([#527](https://github.com/lifekit-hq/devclaw/issues/527)) ([2c23827](https://github.com/lifekit-hq/devclaw/commit/2c23827e038ca28ade37376f063aa9b9e560f477))
* **deploy:** autodeploy default follows app-surface semantics — libraries no longer get preview containers ([#554](https://github.com/lifekit-hq/devclaw/issues/554)) ([#559](https://github.com/lifekit-hq/devclaw/issues/559)) ([f58729f](https://github.com/lifekit-hq/devclaw/commit/f58729fd4d40b72e4b93bd8977d9224e9e64160b))
* **deploy:** devclaw builds + ships its own image; own compose project (spec 005) ([1c039a7](https://github.com/lifekit-hq/devclaw/commit/1c039a725bb5b4c0ad98d9991e689c595e114eb4))
* **dispatch:** P2 direct-path auto-prep — clone a missing workspace from repo_url instead of rejecting ([#525](https://github.com/lifekit-hq/devclaw/issues/525)) ([fffb7a5](https://github.com/lifekit-hq/devclaw/commit/fffb7a53d0c676b23a739f8130d7297501c3a9ef))
* **dispatch:** registry as the single source of truth — project_id reference key + preflight (P1, [#520](https://github.com/lifekit-hq/devclaw/issues/520)) ([#522](https://github.com/lifekit-hq/devclaw/issues/522)) ([e477109](https://github.com/lifekit-hq/devclaw/commit/e4771093d6adcd7e2470afc635472e9b23b9b725))
* **gate:** trust drops the per-increment adversarial review (spec 001) ([#519](https://github.com/lifekit-hq/devclaw/issues/519)) ([80c0882](https://github.com/lifekit-hq/devclaw/commit/80c08820cf87d6926965c0cbb44a16eda47baf3e))
* **goal:** speckit execution substrate — slice-guard reads tasks.md, adopt/install (spec 008 P1) ([#540](https://github.com/lifekit-hq/devclaw/issues/540)) ([4dc7e17](https://github.com/lifekit-hq/devclaw/commit/4dc7e176fc36148c48b553393f6da40d1e10a9c9))
* **intake:** autonomous issue-pipeline arc scope + P1 intake readiness gate (spec 006) ([#531](https://github.com/lifekit-hq/devclaw/issues/531)) ([a74fdda](https://github.com/lifekit-hq/devclaw/commit/a74fdda3dcee2e72938098977a0767e869bc6c42))
* **intake:** recover ungraded intake issues at serve-start (spec 006 P2) ([#532](https://github.com/lifekit-hq/devclaw/issues/532)) ([244e58e](https://github.com/lifekit-hq/devclaw/commit/244e58e43144014d3f91d81ae0d4ddaeee3893b5))
* **intake:** universal issue adoption — format-tolerant regrade + capped grade_backlog (spec 009) ([#560](https://github.com/lifekit-hq/devclaw/issues/560)) ([8ca93eb](https://github.com/lifekit-hq/devclaw/commit/8ca93eb0f721dc89a86d0a1bc3c2d9c288cb5069))
* **registry:** P3 — key project↔goal/task joins by project_id; retire the workspace-path scan ([#528](https://github.com/lifekit-hq/devclaw/issues/528)) ([d9d4196](https://github.com/lifekit-hq/devclaw/commit/d9d4196bd9c2a62bdc0ea63941dabd89f2063061))
* **runner:** ACP-direct worker — retire the OpenHands SDK (spec 011, [#542](https://github.com/lifekit-hq/devclaw/issues/542)) ([#575](https://github.com/lifekit-hq/devclaw/issues/575)) ([468b072](https://github.com/lifekit-hq/devclaw/commit/468b072f3efb46c97af3342c9270363e832f7262))
* **server:** one operator surface — /dashboard redirects to /console ([#549](https://github.com/lifekit-hq/devclaw/issues/549)) ([#556](https://github.com/lifekit-hq/devclaw/issues/556)) ([df4a2dd](https://github.com/lifekit-hq/devclaw/commit/df4a2dda5b6c61401e2d7190b8a36520189efe8c))


### Bug Fixes

* **cognition:** readiness rubric demands a stated after-state — placeholder asks stop grading ready ([#561](https://github.com/lifekit-hq/devclaw/issues/561)) ([#562](https://github.com/lifekit-hq/devclaw/issues/562)) ([a3d53df](https://github.com/lifekit-hq/devclaw/commit/a3d53df92ce46aaf97a05232bfb82d4e39323d6a))
* **delivery:** goal-branch PR titles prefer the worker's commit subject; word-boundary fallback truncation ([#551](https://github.com/lifekit-hq/devclaw/issues/551)) ([#557](https://github.com/lifekit-hq/devclaw/issues/557)) ([718cfc9](https://github.com/lifekit-hq/devclaw/commit/718cfc9364c14621dfcf0cdf9320bdce09c54579))
* **delivery:** goal-branch PRs render the objective, never the advance brief ([#547](https://github.com/lifekit-hq/devclaw/issues/547)) ([ea8fbcd](https://github.com/lifekit-hq/devclaw/commit/ea8fbcdf283ba3871130bca9cb340c549cec5799))
* **deploy:** devclaw owns its env file — default /srv/devclaw/.env ([#541](https://github.com/lifekit-hq/devclaw/issues/541)) ([1a3da69](https://github.com/lifekit-hq/devclaw/commit/1a3da694bee80f18b063406fcf1077113190971c))
* **deploy:** log in to ghcr unconditionally — tag/rollback deploys pull private packages ([#545](https://github.com/lifekit-hq/devclaw/issues/545)) ([622e712](https://github.com/lifekit-hq/devclaw/commit/622e712a94c31db92dac43b927e5971f7609ec08))
* **engine:** bind sandbox claude identity pair as disposable rw copies, not ro host files ([#544](https://github.com/lifekit-hq/devclaw/issues/544)) ([ee30c6a](https://github.com/lifekit-hq/devclaw/commit/ee30c6a9b40221b7c6030b506abb74fbde45405f))
* **evaluator:** done-gate verdict owned by done_when; structural axis rides the strictness dial; churn brake ([#571](https://github.com/lifekit-hq/devclaw/issues/571)) ([71ce9b5](https://github.com/lifekit-hq/devclaw/commit/71ce9b5a055d829a376bcec02a5207ee0629c46a))
* **goal:** a failed settle's terminal reason rides the next advance brief; context overflow is a named class; dispatch log stops lying ([#572](https://github.com/lifekit-hq/devclaw/issues/572)) ([8fdae1c](https://github.com/lifekit-hq/devclaw/commit/8fdae1cfe02e14b067b0ff80a41f589f7384481c))
* **goal:** human-facing goal renderings show the objective, never the advance brief ([#550](https://github.com/lifekit-hq/devclaw/issues/550)) ([#558](https://github.com/lifekit-hq/devclaw/issues/558)) ([26c43a8](https://github.com/lifekit-hq/devclaw/commit/26c43a8057d97259ec437f99c36b5ba63dd80dcb))
* **queue:** retry preamble instructs reproduce-first — a non-reproducing failure is flakiness, not a phantom bug ([#564](https://github.com/lifekit-hq/devclaw/issues/564) R1) ([#566](https://github.com/lifekit-hq/devclaw/issues/566)) ([c8f4a6a](https://github.com/lifekit-hq/devclaw/commit/c8f4a6a64c7e66871729c0df3a9b210aea4f479e))
* **runner:** agent_output is the agent's final message, not the stdout transcript echo ([#570](https://github.com/lifekit-hq/devclaw/issues/570)) ([8ce6169](https://github.com/lifekit-hq/devclaw/commit/8ce6169850aa3a9675c23c1b2ba0157cdb457e6a))
* **worker:** adopt speckit's thin agent-file doctrine — keep-honest-only AGENTS.md, onboard slims to three docs ([#555](https://github.com/lifekit-hq/devclaw/issues/555)) ([41d838f](https://github.com/lifekit-hq/devclaw/commit/41d838fb59c7c8cf54f90e944c2b5cdd466ace9c))
* **worker:** retire the PLAN.md skill — durable memory is the speckit artifacts (spec 008, [#535](https://github.com/lifekit-hq/devclaw/issues/535) pulled forward) ([#546](https://github.com/lifekit-hq/devclaw/issues/546)) ([831e06f](https://github.com/lifekit-hq/devclaw/commit/831e06f0d790d9c16d3ae87c494d7c6ac776daaf))


### Refactoring

* **runner:** rename openhands-runner/ → runner/ — the mechanical follow-up closing the spec-011 arc ([#577](https://github.com/lifekit-hq/devclaw/issues/577)) ([b688803](https://github.com/lifekit-hq/devclaw/commit/b688803dd0856f16e8c46b5071fc2d4e132c6e42))
* **shrink:** amputation round 2 — the vestigial census cut (net −677 lines) ([#574](https://github.com/lifekit-hq/devclaw/issues/574)) ([8da9ad5](https://github.com/lifekit-hq/devclaw/commit/8da9ad5400c49f52056615dcb21d368e4488209c))
* **shrink:** remove the host-cognition chain — one execution path (spec 008 shrink, [#539](https://github.com/lifekit-hq/devclaw/issues/539)) ([#563](https://github.com/lifekit-hq/devclaw/issues/563)) ([0d1e9b0](https://github.com/lifekit-hq/devclaw/commit/0d1e9b0298f1f616118676737b19db380a7b5e1f))


### Hardening

* **delivery:** atomic milestone commits + live goal-branch PR title/body ([#518](https://github.com/lifekit-hq/devclaw/issues/518)) ([10d88c5](https://github.com/lifekit-hq/devclaw/commit/10d88c50d0ebfe94951e9253d188fb011ef0cada))


### Documentation

* promote self-deploy runbook to CURRENT — first real cutover executed ([#543](https://github.com/lifekit-hq/devclaw/issues/543)) ([1f54fa5](https://github.com/lifekit-hq/devclaw/commit/1f54fa56079b051ebe22e9a4dfffb16759677c0a))
* **runbooks:** project_id dispatch cutover runbook ([#520](https://github.com/lifekit-hq/devclaw/issues/520)) — written from the live deploy ([#529](https://github.com/lifekit-hq/devclaw/issues/529)) ([1d72253](https://github.com/lifekit-hq/devclaw/commit/1d722535b93eab893460e5124f2a01578a88a918))
* **shakedown:** teardown archives every run — the metrics series for measuring improvements ([#548](https://github.com/lifekit-hq/devclaw/issues/548)) ([759ff78](https://github.com/lifekit-hq/devclaw/commit/759ff78f5550c1fa7fb0202cfc6cd2c76c0f2097))
* **specs:** auth-session-refresh — self-heal expired OAuth token instead of pausing (spec only) ([#526](https://github.com/lifekit-hq/devclaw/issues/526)) ([e5d96ab](https://github.com/lifekit-hq/devclaw/commit/e5d96ab597dfdf5dc1f1a5d4f4da3bf369ceabaa))
* **specs:** planning-strategy-dial — self_contained | github_issues dial (spec only) ([#521](https://github.com/lifekit-hq/devclaw/issues/521)) ([57aa38a](https://github.com/lifekit-hq/devclaw/commit/57aa38abee0219f6f2ea0a878bee21ff47613e6c))

## [2026-06-26 → 2026-07-20] — consolidated (177 commits, PRs #215–#299)

Day-by-day entries paused for this stretch; the arcs, each with named regression tests and PR-level detail in the git history:

### Added
- **Goal↔program unification (ADR 0003, "one primitive, one dial")** — a goal and a program are the same primitive; `create_goal(mode=long_lived|one_shot)` selects the re-evaluation cadence (per-tick drip vs plan-once fan-out); `start_program` demoted to deprecated sugar. Stages 1–2b landed (#290–#295).
- **Operator console** — the React SPA at `/console` redesigned into the real human surface: app shell + IA, tabbed goal detail with lifecycle timeline, one-tap Resume/Answer on blocked goals, env catalog + per-project config overrides (#272–#276).
- **Browser-E2E verification gate** — fails closed on un-rendered UI changes, with a reasoned escape valve and app-surface (not library-only) trigger scoping (#264, #267, #278).
- **Observability**: deduplicated problems catalog + `list_problems` tool (#260, #262), first-class trace read surface (CLI + `/traces.json`, #249), per-delivery diff stats (#286), `RUN_SUMMARY.md` close-out artifact (#289), morning-digest skill (#263).
- **Worker honesty**: structured `BLOCKED:` honest-exit status (#280), structured task briefs with acceptance criteria (#252), prior-attempt failures carried into re-dispatch briefs (#285, #288), reality-anchored acceptance asserts under the review gate (#298).
- **Claude-Code dev harness** for developing devclaw itself — rules, invariant-guard agent, `/ship`, main-branch guard (#241, #244, #253).

### Changed
- **Docs audit + restructure** — one canonical architecture doc, ADRs, flows/reference/runbooks, an INDEX with currency tags (#239, #240).
- **Skills split** into always-on doctrine vs self-selected craft; the wired-but-inert skill library removed (#243, #257).
- **Worker ACP agent command is a config seam** (`DEVCLAW_ACP_COMMAND`) — the model-agnostic invariant made concrete (#283).

### Fixed / hardened
- **Harden-loop tranche** (#228–#238): `resume_goal` recovery verb, structured `blocked_kind` with mechanical auto-heal, corrupt-doc/prep self-heal, six cognition-grounding fixes, LEGAL-table UNBLOCK extension.
- **Systemic tranche** (#277–#282): per-retry workspace isolation, structural per-item circuit breaker, review-gate timeout degradation ladder, server-side automerge race kill.
- **State hygiene**: events retention prune, weekly VACUUM, loud DB-size alarm (#269–#271); quota pauses classified not failed, gate baseline survives pause-resume (#245, #297, #299).

## [2026-06-25] — Restaurant realignment (#114)

### Added
- **Sandbox E2E suite — the orchestration regression metric.** Eleven scenario fixtures (`evals/sandbox/scenarios/*.yaml`) that exercise every real path the chef supports: single MCP task, full goal lifecycle against existing + new projects, scope-grill happy path + decide-instead-of-ask, blocked planner, steered goal, failing verify-gate, no-progress watchdog, quota pause, off-track done-gate. Each scenario declares its expected outcome in an `expect:` block; the runner (`evals/sandbox_e2e.py`) drives the chef in an isolated environment (fresh goals dir, fresh SQLite, local git workspace, frozen clock, stub engine) and pass/fail-evaluates the expectations against the captured trace + the goal's final on-disk state. `evals/run_all.py` walks every scenario and reports `n/N passed`. Default cognition is a sandbox-local stub (canned per-role responses + the `RAISE:` sentinel for quota-error simulation); `--cognition claude` opts into real `claude --print`. **Honest scope**: this is an orchestration-layer regression metric — it proves the chef's decisions and state machine wire up correctly, but it does NOT exercise the real claude+docker+OpenHands pipeline (`stub_engine` writes placeholders, `prepare_workspace` is a no-op, the LLM never sees the prompts). Production-readiness still requires the separate live-pipeline harnesses (`measure_passrate`, `measure_quality_todo`, `e2e_trace --mode live`). See `evals/README.md` for the full layout. Pytest's `testpaths` now pins collection to `tests/` so the stub-engine's placeholder files under `evals/runs/` aren't auto-discovered.
- **Prompts moved out of Python — `devclaw/prompts/*.md` is the single source of prompt truth.** Prompt strings used to live as Python triple-quoted constants scattered across nine modules. Editing prose required a Python diff, a code review, and a CI cycle, and a prompt change was visually buried inside unrelated Python. Now every system prompt + JSON contract is a `.md` file under `devclaw/prompts/`: `plan-goal`, `plan-spec`, `goal-planner`, `goal-evaluator`, `scope-grill` (+ `scope-grill-contract`), `eval-judge`, `review-gate`, `research-discovery`, `owner-summary`, and the four sandcastle-engine task templates (`sdk-implement-feature` / `sdk-fix-bug` / `sdk-review-repository` / `sdk-onboard`). A tiny loader (`load_prompt(slug, **vars)`) reads the file (cached for the process lifetime), runs `str.format` so JSON literals stay legible via `{{ }}` escaping, and returns the prompt verbatim. Composite prompts (the grill assembles rules + transcript + contract) keep their Python builder — the static blocks live in `.md`, the dynamic plumbing stays in code. The runtime path is preserved exactly: the e2e trace harness, run before and after this refactor, produces a byte-for-byte identical timeline — every cognition prompt hashes the same. Two fixes the harness surfaced and the new regression test pins: a previous output dir reused across runs accumulated `log.md` and shifted the planner-prompt hash (the harness now cleans `stub-goals/` per invocation), and a `tests/test_e2e_trace.py::test_two_runs_produce_identical_prompt_hashes` now guards against the same class of hidden-state regression.
- **Cognition seam — one chokepoint behind which the LLM hides.** Every cognition call previously hardcoded `claude --print` at the call site through `claude_with_model`. Swapping in another backend (different model family, local model, HTTP API, recorded fixture for evals) would have meant touching every role module. New `devclaw/cognition.py` introduces a `Cognition` protocol with two implementations: `ClaudeCognition` (the current subprocess, default) and `StubCognition` (canned responses keyed by role, for offline harnesses + evals). Selection is by env: `DEVCLAW_COGNITION=claude` (default) or `stub`; unknown values fail loud at first use. `claude_with_model(model, *, role)` is now a thin shim that delegates to `cognition.bind(model, role=role)` — historical name and signature preserved, so no role module changed. Future backends (HTTP API, local model, fixture-replay) drop into this seam with ~50 lines and no caller edits. Covered by `tests/test_cognition.py` (env selection, role-keyed stub responses, runtime swap, trace integration); the existing e2e trace harness produces a byte-for-byte identical timeline before and after the swap, proving the runtime path is preserved.
- **E2E trace harness — see what the chef actually did, step by step.** The refactor-blindness problem: today a change can ship green unit tests but quietly break the *runtime* path (wrong prompt, missing tick, an extra cognition call) because the suite uses fakes and never watches the whole flow. New `devclaw/loom/trace.py` adds a `Tracer` that observes the goal lifecycle fire-and-forget over a contextvar — every cognition call (role, model, prompt hash + preview, response preview, latency, error), every tick (incoming lifecycle/phase → outgoing outcome), every dispatch (tool, ref id, discovery/done-check flags), every delivery (gate verdict, PR url), every owner-altitude notification. `record_*` is a no-op when no tracer is attached, so production stays untouched; tests/harness attach one to record. Each cognition role labels its `claude_with_model(..., role=…)` factory call (planner / evaluator / grill / judge / summary / review / goal_planner) so the trace is groupable. `evals/e2e_trace.py` drives a goal end-to-end in **stub mode** (FakeClaude + FakeEngine, deterministic, no network — runs in CI) or **live mode** (real `claude --print`, real engine — ticks an existing goal in `DEVCLAW_GOALS_DIR`) and emits both `trace.json` (machine-readable, diffable across runs) and `timeline.md` (human-readable per-tick narrative). The harness is the safety net subsequent refactors rely on: if a refactor changes the runtime shape, the trace shape changes, and that's visible. Covered by `tests/test_e2e_trace.py` (full lifecycle from investigating → done; round-trip of the JSON + timeline format).

### Changed
- **Flow simplification — delete the dead `plan_review` lifecycle + the unused owner-answer channel.** A walk through the live runtime path (via the e2e trace) surfaced state machinery that nothing in production reaches: the `plan_review` lifecycle (no chef path sets it after the grill split moved scope alignment to the OpenClaw waiter), the `Outcome.ASKED` value (only the grill and plan_review emitted it; both gone), and the `answer_goal` MCP tool + `/goals/answer` HTTP route + `mark_plan_approved`/`plan_approved`/`.plan_approved` artifact (no chef state waits for an owner reply now — the owner steers via `steer_goal` instead). The `Lifecycle` literal narrows from six values (new, investigating, plan_review, executing, verifying, done) to two (`investigating`, `executing`) — the four removed values were never written by production code. `create_goal` now stamps `lifecycle="investigating"` directly instead of going through a transient `"new"` state. Five values in the per-tick `Phase` enum, down from six; one fewer `Outcome` value; one fewer MCP tool; one fewer HTTP route. The e2e trace harness produces byte-for-byte identical cognition-prompt hashes across the simplification — proving the runtime path is the same, just smaller.
- **Delivery + quality grouped, dashboard pulled into `server/`.** Top-level chatter drops further: `delivery.py` + `deploy.py` + `repo.py` → `devclaw/delivery/` (the package that ships shipped changes to the owner: PR, durable Tailscale deploy, gh repo creation); `review_gate.py` + `eval_judge.py` + `evals.py` → `devclaw/quality/` (gates that judge work past the green test gate); `dashboard.py` → `server/dashboard.py` (HTML the server serves — belongs with its routes). From 16 modules + 5 packages to 10 modules + 7 packages at top level. Public surface preserved where it mattered (`from devclaw.delivery import deliver_change`, `from devclaw.quality import review_diff` — the packages' `__init__.py` carries the old module's content); other call sites updated to the new submodule paths. E2E trace verified byte-for-byte identical.
- **Execution-related modules grouped under `devclaw/engine/`.** Seven top-level modules — `engine.py`, `sandcastle_runner.py`, `claude_sdk_engine.py`, `host_runner.py`, `stub_engine.py`, `runner_io.py`, `workspace.py` — moved into one package, renamed without their `_runner` / `_engine` suffixes: `engine/__init__.py` (the protocol), `engine/sandcastle.py`, `engine/claude_sdk.py`, `engine/host.py`, `engine/stub.py`, `engine/runner_io.py`, `engine/workspace.py`. Reduces top-level chatter from 22 modules to 16 and puts everything that *executes the work* under one folder, so a reader looking for "how does devclaw run a task" finds it in one place instead of seven. Public imports preserved (`from devclaw.engine import EngineRequest` still works — it's a package now, and the protocol re-exports from `__init__.py`); internal call sites updated. The e2e trace harness, run before and after the move, produces byte-for-byte identical cognition-prompt hashes — proving the runtime path is unchanged.
- **Grill split: the chef owns the craft (which questions matter), the OpenClaw waiter owns the conversation.** The old in-chef `grilling` lifecycle phase — a durable per-goal Q&A loop reusing the spec-kit elicitation under `DEVCLAW_GOAL_GRILL=1` — was dead code post-elicitation-removal: the Telegram answer channel that fed it was never wired and the cognition tangled "knowing what to ask" with "holding the conversation." Two skills mixed together. Now split cleanly: the **chef** exposes one stateless MCP tool, **`scope_grill(idea, transcript) → {ask|done}`**, that runs one turn of the elicitation cognition (kept verbatim — the methodology adapted from Matt Pocock's MIT `grill-me` still applies); the **waiter** (the OpenClaw devclaw agent on the VPS) holds the conversation in the Telegram chat, calls `scope_grill` each turn, and once it returns `{"action":"done","spec":…}` files the order with `create_goal(spec=…)`. `create_goal` gains an optional `spec:str` param that's persisted to `<goal>/spec.md` so the evaluator judges done against the shared contract. Deleted: `devclaw/goal/grill.py`, `goal/tick.py::_run_grill` + `Phase.GRILLING`, `goal/store.py::{read,write}_grill` + `answer_pending`, the `grilling` lifecycle, the GRILLING branch in `_resolve_discovery` (investigation now flows straight into executing), `DEVCLAW_GOAL_GRILL` + `DEVCLAW_GOAL_GRILL_MODEL`. Kept: `elicitation.py` (repackaged as MCP-callable, lazy tier binding via `default_caller`), `DEVCLAW_GRILL_MODEL`, `DEVCLAW_MAX_GRILL_QUESTIONS`, `read_spec`/`write_spec`. The chef no longer has an asynchronous in-process question loop — the painful part — and the line between *craft* and *conversation* is now legible. Covered by `tests/test_elicitation.py` + `tests/test_create_goal_warnings.py` (spec roundtrip).

## [2026-06-21] — Control plane + review gate wave (#102–#110)

### Added
- **Pre-PR adversarial diff-review gate — make "green" mean "trustworthy".** The verify gate proves a change *behaves* (tests pass) and the test-integrity guard proves it didn't go green by gutting the suite — but neither one *reads the code*. That's the hole a spectator-PO can't cover: a `.Take(0)` dead-code line, a happy-path-only implementation, logic in the wrong layer, or a frontend change the backend gate never exercises all sail through a green gate. New `devclaw/review_gate.py` closes it — after the verify gate **and** test-integrity pass but **before** the PR opens, a separate `claude` pass (host-side OAuth, tiered via `DEVCLAW_REVIEW_MODEL`, default sonnet) reads the diff against the ticket + the same `_QUALITY_BAR` the engineer was briefed with, and returns a structured verdict (`approve` / `request_changes` with located issues). On `request_changes` the issues are fed back through the **existing** retry loop (`task_queue._run_and_settle` / `DEVCLAW_MAX_RETRIES`) exactly like a gate failure — the agent gets a bounded chance to fix the named defects, then it escalates to the owner. It sits next to the existing gates (the diff is computed once and shared with the test-integrity guard), applies only to code-producing kinds (`implement_feature`/`fix_bug`), and **fails open** — a disabled gate, an empty diff, or any reviewer error never blocks a change that already passed the behavioural gate. `DEVCLAW_REVIEW_GATE=0` disables it (escape hatch + quota lever; it costs one `claude` call per successful code task). The verdict/issue list is self-reconciling: `request_changes` ⇔ at least one blocker/major issue, so a style nit can't trap a task in the retry loop and an "approve" that names a blocker is upgraded. Covered by `tests/test_review_gate.py` (16 tests: prompt build, verdict reconciliation, feedback formatting, JSON parsing, and the queue integration — request_changes retries with the feedback then ships, persistent request_changes escalates, approve ships first try, the gate fails open on a reviewer error, and is skipped when disabled / for non-code kinds).
- **Project registry + control plane — one source of truth for "what is devclaw working on", drivable from chat / API / CLI.** DevClaw already had three lower-level primitives — ephemeral tasks + programs (SQLite) and durable goals (on disk) — but no first-class entity tying a *repo* to the goal(s) driving it, its workspace, and its live preview. New `devclaw/project_registry.py` adds a thin **`Project`** record (id slug, name, repo_url, workspace_dir, preview_url, status active|paused|archived, linked goal_ids, notes) in its own `projects` table on the shared SQLite file. It is deliberately **thin and rot-proof**: it links goals *by id* and joins their live status on read (`project_rollup` → each goal's phase/direction + a derived `health`: working/blocked/done/idle/archived), never caching goal phase. Three faces of the same control plane: **MCP tools** `register_project` / `list_projects` / `project_status` / `update_project` / `link_goal` / `delete_project` (distinct from the build-from-scratch `build_project`/`get_project` interview tools — two different "project" concepts, kept namespaced apart); a **CLI** (`devclaw projects list|show|register|update|link|archive|rm`, also `python -m devclaw.cli`) that talks to the same stores directly so it works without the server running; and a **`/projects` dashboard** portfolio view. Covered by `tests/test_project_registry.py` + `tests/test_cli.py` (23 tests).
- **Goal-level no-progress watchdog — catches a goal that keeps churning without shipping.** The per-task timeout (`DEVCLAW_TASK_TIMEOUT_S`) kills one hung *run*, but a goal can stay busy — dispatching, failing the gate, re-planning, dispatching again — for a long time while never delivering, and nothing surfaced that. The heartbeat now runs a zero-token wall-clock check first on every tick (including while an action is still in-flight — pure timestamp math, no cognition): an **executing** goal that goes `DEVCLAW_GOAL_NO_PROGRESS_S` (default 21600s = 6h, `0` disables) without a delivery gets **one** OWNER-altitude ping, then stays quiet until the next delivery resets it (once per stall, not every tick). It self-initializes its baseline the first time it sees an executing goal (covers legacy goals), and stays silent for goals already waiting on the owner (blocked / grilling / plan_review). Two new `GoalStatus` fields (`last_progress_at`, `no_progress_notified`, persisted in `STATUS.md`), surfaced via `get_goal`/`tail_goal` under `progress`. Covered by `tests/test_no_progress.py`.

### Changed
- **Delivered PRs now read like real engineering — the engineer writes its own commit, branches are feature-named, and the project carries an accumulated `AGENTS.md` harness.** Dogfooding CloseLoop surfaced that PR titles/branches/bodies were all derived from the task's *raw instruction text* (the goal-planner writes a long spec as the "goal"), so a PR title was literally `feat: Read PRD.md, ARCHITECTURE.md, … and all…` and the body was the whole instruction. Now: (1) the in-sandbox runner asks the engineer to **commit its own change with a clean conventional-commit message** (subject = what changed, body = why + how verified; no push/PR — devclaw delivers); (2) `delivery.py` derives the PR **title from that commit subject** and the **branch from it** (`feat/add-deal-crud`, not `devclaw/<uuid>-<goal-slug>`), with the goal-derived path kept only as a fallback for when the agent leaves the tree uncommitted (a `devclaw/*` branch, so an auto-committed change stays visibly distinct); (3) the PR body leads with **## Changes** (what changed) and collapses the long instruction into a **Ticket** `<details>`, keeping the gate verdict + diffstat + the honest review caveat. (4) The runner briefing makes **`AGENTS.md` the project's accumulated agent-harness** — read first AND kept current every task (stack, run/test, layout, conventions, decisions, gotchas, reusable patterns) so a future task doesn't re-derive the same context (directly attacks the token-burn cost). Covered by `tests/test_delivery.py` (commit-derived branch/title/body) + `tests/test_runner_wrappers.py` (self-authored commit + AGENTS.md harness instructions).
- **`loom` — the reusable orchestration core extracted under a neutral name (drop the `-claw` prefix).** First step of the planned modular extraction: a new `devclaw/loom/` package is the **extraction seam** for the engine-agnostic substrate devclaw is built on (failure classification, the test-integrity guard, the goal domain types + durable store), so it can eventually become a standalone library that any product — not just devclaw — orchestrates with. Reversible + non-breaking: the two pure self-contained utilities (`limits`, `test_integrity`) physically move into `loom/` with **thin back-compat shims** left at the old `devclaw.*` paths, while the goal domain/store are re-exported into `loom`'s curated public surface (`from devclaw.loom import classify_failure, scan_diff, Goal, GoalStore, …`) pending a physical move once a second consumer proves the seam. Internal callers now import from `loom`. Covered by `tests/test_loom.py` (public surface + shim identity).
- **Dashboard presentation split out of `server.py` into `devclaw/dashboard.py`.** The inline HTML/CSS page builders (programs · program detail · goals · goal detail · projects) moved into pure renderers that take plain data + the auth query-string and return HTML; the HTTP routes in `server.py` are now thin (fetch data → call a renderer). Removes ~250 lines of markup from `server.py` and gives the dashboard its first unit coverage — `tests/test_dashboard.py` feeds each renderer fake data and asserts the markup (pills, nav, escaping, empty states). No behavioural change.

### Fixed
- **A durable goal re-shipped + re-announced a finished milestone forever when the next-action planner hit a usage limit (the "duplicate merged-PR notification" loop).** Found dogfooding CloseLoop: after M2 merged, the goal couldn't plan M3 (session cap), and every 15-min tick it re-consumed the *already-done* M2 task — re-running the no-op merge, re-sending a "shipped + merged" ping that pasted the **entire M2 instruction prompt** — then crashed before advancing. Four linked defects, all fixed: (1) **persist bug** — `goal_tick` computed `in_flight=None` in memory but didn't `save_status` before the planner call, so a planner crash aborted the tick with the stale pointer on disk and the next tick re-processed it; now the consumed action is persisted *immediately*, before any downstream cognition. (2) **wrong exception caught** — the goal planner shells out via the shared `claude --print` caller, which raises `planner.PlannerError` (not `GoalPlannerError`) on a non-zero exit; `goal_tick` caught only `GoalPlannerError`, so a usage limit *escaped* to the outer "tick error (isolated)" handler instead of pausing — now both are caught. (3) **unclassified wording** — `"You've hit your session limit · resets 12:20am"` (the Claude Code 5-hour session cap) wasn't in the quota patterns, so it would never have paused; added. (4) **notification pasted the full prompt** — the ship ping used the action's raw `goal` (a long instruction) because the plain-language summarizer fails open to raw text under quota; it now uses a terse first-line label by construction. Covered by `tests/test_goal_tick.py` (persist-before-crash, `PlannerError` caught-not-escaped, concise notification) + `tests/test_limits.py` (session-cap wording).
- **The post-gate diff guards (test-integrity + the new review gate) were silently no-op in the deployed container — they were handed a path that doesn't exist in the server's mount namespace.** After the verify gate passes, `_run_and_settle` computes the change's `git diff` to feed the test-integrity guard (and now the review gate). That git runs **in the server process** (the `devclaw-mcp` container), but the path was passed through `_translate_workspace_path` — the helper that maps a workspace's *container* path (`/var/lib/devclaw/workspaces/…`) to its *host* path (`/srv/devclaw/workspaces/…`) for the sandbox's `docker -v` bind mount. The host path doesn't exist inside the server container, so `git -C /srv/…` failed and `_git_diff` returned `""` — an empty diff means the test-integrity guard sees no test changes (always "clean") and the review gate sees nothing to review (skips). So a change could delete/weaken tests and still settle `done` on a live deployment. **The suite never caught it** because test workspaces are `tmp_path`s that don't start with the container prefix, so the translation was a harmless no-op locally — it only bit in production. Surfaced by dogfooding the review gate end-to-end (the review never fired; the diff was empty). Fix: the in-process git diff uses `workspace_dir` **verbatim** — translation is only for the docker bind mount. Regression test pins the path the diff is taken against (`tests/test_review_gate.py`).
- **Root cause of the long-held write lock: `ProjectRegistry.create()` leaked an open transaction on a duplicate id.** A duplicate `create()` raised `ProjectExists` on the `INSERT`'s `IntegrityError` *without rolling back* — and pysqlite (deferred-transaction mode) does not auto-rollback, so the failed statement's transaction stayed open on the long-lived server connection, holding the SQLite write lock until the connection's next commit. That starved every other connection's writes (this is what kept the CLI delete locked for 75 s during the dogfood — it cleared only when a later in-server write committed). `create()` now rolls back on `IntegrityError` before raising. Regression test reproduces the exact stall (a second connection's write blocks until busy_timeout) and confirms the fix releases it. This is the structural fix; the `busy_timeout` change below is the safety net.
- **The control-plane CLI's writes no longer fail with `database is locked` while the server is running.** The MCP server and the `devclaw` CLI each open their own SQLite connection to the same db file, but neither `state_store` nor `project_registry` set a `busy_timeout` — so with SQLite's default of `0`, a CLI write (`projects register/update/link/rm`) issued while the server held the write lock failed *instantly* with `sqlite3.OperationalError: database is locked` instead of waiting its turn. Found dogfooding: deleting a throwaway registry row from the CLI failed continuously for 75 s+ while the goal layer was active, then succeeded the moment the server's write committed; reads were never affected, which made the CLI *look* healthy. On a live deployment (server always up) this made the CLI's write subcommands effectively unusable. Both connections now set `PRAGMA busy_timeout` (default 5000 ms, `DEVCLAW_SQLITE_BUSY_TIMEOUT_MS`), so a contended writer waits for the lock and succeeds. Covered by `tests/test_project_registry.py` (a pragma-value check + a two-connection test that holds the lock in one thread and asserts the other's write waits then wins) and `tests/test_state_program.py`.

## [2026-06-06] — Goal layer fold (#77)

### Added
- **The goal layer — DevClaw is now the software-development PM: it owns durable goals, drives them to PRs, and EVALUATES direction (the folded-in goalclaw).** The former standalone `goalclaw` service is retired and its logic moved in-process. A `program` is still a bounded one-shot DAG; a new **`goal`** is an open-ended standing intent advanced across a heartbeat, steerable and direction-evaluated, persisted on disk under `DEVCLAW_GOALS_DIR` (`<id>/goal.yaml · STATUS.md · log.md · inbox.md · deliveries.md`) — ephemeral body, durable mind. Five new MCP tools: `create_goal` / `get_goal` / `list_goals` / `steer_goal` / `evaluate_goal` — register a goal, ask what's going on / what direction, correct it, force an evaluation. **The fold deletes a whole transport + race class:** goalclaw dispatched over HTTP MCP and re-derived "delivered" from a camelCase blob + a `/wake` callback; in-process, dispatch is a function call (`goal_engine.InProcessEngine` → the same `TaskQueue`), poll is a SQLite read, and a settling task fires `TaskQueue.set_on_settle` to wake the goal heartbeat immediately — so the bearer token, the `/wake` endpoint, and the "polled `done` before `pr_url` was written" race are all gone by construction. **Real direction evaluation** (the hard part, now that the evaluator sits next to the repo + execution context): each finished action's *full* result (agent output + gate output) is captured to `deliveries.md` at zero token cost; a periodic `goal_evaluator` LLM call judges whether the *delivered work* is achieving the objective (not by counting backlog items) and writes corrections back as steering; and the planner's `done` is only a **proposal** — it triggers a read-only `review_repository` against `done_when` and the goal closes **only if the evaluator confirms `achieved`** from that grounded review. "Done" is gated on evaluation, not on PR-counts. The zero-token idle guard carries over intact (idle + in-flight-running ticks cost 0 `claude` calls). Cognition reuses devclaw's own `claude --print` callers at new `DEVCLAW_GOAL_PLANNER_MODEL` / `DEVCLAW_GOAL_EVAL_MODEL` tiers (sonnet) — one cognition mechanism, no Agent-SDK dep. New modules `goal_{service,tick,planner,evaluator,engine,store,models}.py` + `workspace.py`; new env `DEVCLAW_GOAL_{TICK_SECONDS,EVAL_EVERY,VERIFY_DONE,NOTIFY_URL}`; `pyyaml` added. Covered by `tests/test_goal_{store,planner,evaluator,engine,tick}.py` (45 tests; the quota guard pins planner+evaluator at 0 calls on idle).

## [2026-06-01] — Quality + verify-gate wave

### Added
- **Measured pass-rate harness + the real number: 5/5 = 1.0 on a real repo.** `evals/measure_passrate.py` runs a basket of real backend tickets on lifekit-dashboard through the **real** engine (docker sandbox + `devclaw-sandbox-dotnet` + `claude`, wired exactly like the server: `TaskQueue(runner=run_sandcastle)`), gates each with `cd backend && dotnet test`, and delivers each as a PR (`open_pr`) — each task on its own fresh clone, sequential for quota safety. First run (2026-06-01, Sonnet exec): **5/5 done + gate-verified** — 4 net-new features (`GET /api/crons/{id}`, `?status=` filter on `/api/proposals`, `GET /api/gaps/summary`, `GET /api/health/ready`) and 1 hardening fix (`/api/proposals/{slug}/reject` → 404 on unknown slug), delivered as PRs #10–#14. **+19 net-new tests, 0 existing tests deleted/skipped/weakened, 0 regressions** (every gate ran the whole suite). This run also **live-validates the PR push** — the commit→push→`gh pr create` path that PR delivery previously only unit-tested. Honest scope: small-to-medium machine-verifiable backend tasks on one repo; UI / ambiguous specs still need a human. (Reports land in the git-ignored `evals/runs/`.)
- **Onboarding — `onboard(workspace_dir)` generates a draft `AGENTS.md` so future tasks start informed.** A 4th task kind that mirrors the `review_repository` read-only path but is permitted to write a single file. OpenHands inspects the repo read-only and writes its comprehension — **"what is" only**: stack, layout, how to build/run/**test** (and which command to use as the verify gate), conventions, and setup gotchas — to `AGENTS.md`. Project direction / roadmap / decision-log are deliberately out of scope (kept separate per the operating model). This is the file 1b's project-guide briefing already looks for; `onboard` generates it for repos that lack one (lifekit-dashboard has none) so the next `implement_feature`/`fix_bug` doesn't start blind. **Human-in-the-loop:** the draft is not authoritative until you review it — it lands in the repo working tree (review via `git diff`) and the agent's summary appears in `result_json`; no verify gate and no PR (it's comprehension, not a code change). If an `AGENTS.md` **already exists**, the agent validates it against the real repo and **keeps what's still accurate**, correcting only what's wrong/stale/missing — it does not clobber hand-written project memory. New `onboard` kind threaded through the existing queue/engine/runner seam (no new execution machinery); covered by `tests/test_onboard.py`.
- **PR delivery — a verified change comes back as something you review, not produce.** `implement_feature`/`fix_bug` take `open_pr=True`: when the task settles `done`, DevClaw commits the agent's change to a `devclaw/<task>-<slug>` branch, pushes, and opens a PR (via `gh`), recording the URL on the task and in the `notify_url` payload. Best-effort and **non-fatal** — a delivery hiccup never un-does a `done` task; it degrades gracefully (not a repo → skip; no changes → skip; no remote → leave a local branch; push/PR auth missing → stop at the pushed/committed state) and records what it managed. Push/PR auth is a GitHub token (`GITHUB_TOKEN`/`GH_TOKEN`) or `gh`'s own login — separate from the Claude OAuth pillar (repo access, not cognition billing). Closes the gap behind the README's "turns a goal into a verified PR" (which was aspirational). New `devclaw/delivery.py`; nullable `tasks.deliver`/`tasks.pr_url` columns; covered by `tests/test_delivery.py`. (The push+GitHub-PR path is exercised live; the local commit/branch/degradation logic is unit-tested.)
- **Retry-on-fail — the third leg of the reliability triad (verify + retry + human).** A task that fails its verify gate, or hits a transient agent error, is re-run up to `DEVCLAW_MAX_RETRIES` (default 1) — each retry feeds the failure back into the goal ("your previous attempt did not pass verification: …; diagnose and fix") so the agent self-corrects rather than repeating the same mistake — then escalates (the `notify_url` fires on the terminal `failed`). **Timeouts are not retried** (a stuck run would likely just hang again — escalate immediately). Builds directly on the verify gate: the gate catches a bad result, retry gives a bounded second chance. `CancelledError` still propagates, so an explicit `cancel_task` is never retried. Covered by `tests/test_task_retry.py`.
- **`.NET`-capable sandbox image variant.** `.sandcastle/Dockerfile.dotnet` builds `devclaw-sandbox-dotnet` = the base sandbox + the .NET 10 SDK (python/node/claude/runner reused), selected per-run via `DEVCLAW_SANDBOX_IMAGE`. Keeps the *default* sandbox lean — .NET ships only in this variant — so the agent can build/run/test .NET repos (lifekit-dashboard, finance-sentry) and the verify gate can run `dotnet test`. (Longer-term the per-task box should derive from the project's own declared base image, keeping devclaw language-agnostic; this variant is the pragmatic first step.)
- **Per-task wall-clock timeout — a hung run fails cleanly instead of burning quota forever.** A task that exceeds `DEVCLAW_TASK_TIMEOUT_S` (default 1800s, `<=0` disables) is cancelled — which tears down its sandbox via the runner's existing teardown path — and marked `failed` with a clear reason, then notified like any other terminal state. Motivated by the live smoke, where a silent post-init agent hang ran 6+ minutes and leaked its container. Shares the cancellation/teardown path with explicit `cancel_task`, so semantics are consistent. It's a coarse backstop (catches both silent hangs and busy-loops); a finer no-progress timer that kills a *silent* hang faster is a natural follow-up. Covered by `tests/test_task_timeout.py`.
- **Verify gate — a task is "done" only when the project's own checks pass, not when the agent says so.** Until now a task settled `done` purely on the agent loop finishing (`result: ok` meant "didn't crash," not "the goal was met"). `implement_feature` and `fix_bug` now take an optional `verify_cmd` (e.g. `"dotnet test"`, `"npm run build && npm run test:ci"`). After the agent finishes, the runner runs that command **in the workspace** — inside the sandbox for the docker engine (same toolchain the agent built with), on the host for the host engine — and attaches a verdict (`{ran, cmd, passed, exit_code, timed_out, output}`) to the result; the gate has a wall-clock cap (`DEVCLAW_VERIFY_TIMEOUT_S`, default 900s) so a hung suite can't wedge the task. `TaskQueue` then settles `done` only if the gate passed (or no gate ran); a failed or timed-out gate marks the task **failed** with the command output captured in the error, so a human — or the upcoming retry — sees what broke. The engine reports the verdict; the orchestration decides done-vs-failed (mechanism/cognition split). Threaded through `EngineRequest.verify_cmd` + a new nullable `tasks.verify_cmd` column (forward-compat ALTER). Covered by `tests/test_verify_gate.py`. (This is the mechanical gate; the wrapper's "run the tests" is the agent self-checking — defense in depth, not a substitute.)
- **Task goals are now briefed + self-verified, not passed raw to the agent.** `implement_feature` used to forward the bare goal straight to the agent, so on an existing repo it started blind — no read of the project's conventions, no check of its own work. Both `implement_feature` and `fix_bug` now prepend a methodology wrapper (`openhands-runner/runner.py`): get your bearings first (read `AGENTS.md`/`CLAUDE.md`/`README` + the surrounding code so the change matches the project), keep the change focused, then **verify** — run the project's test/build command and iterate until it passes, ending with a summary. Shaped by OpenHands' own prompting guidance (concrete, location-aware, scoped, run the tests). This is the engineer self-checking; devclaw's own verify gate (separate, upcoming) still double-checks the result. Pairs with the sandbox-config curation below: that cut the *host-global* skill/MCP leak, this adds back the *repo-scoped* briefing. Covered by `tests/test_runner_wrappers.py`. (Deliberately did **not** wire `AgentContext(load_project_skills=True)`: it defaults off, mainly surfaces `.openhands/skills/` that the target repos don't ship, and overlaps Claude Code's own cwd reading — kept in reserve.)
- **Sandbox config isolation — a curated `~/.claude`, not the host's whole personal setup.** The per-task sandbox no longer bind-mounts the entire host `~/.claude` into the engineer. It mounted that dir read-only for OAuth, but the dir holds far more than auth — personal `skills/`, `plugins/` (+ their MCP servers, which need network/auth absent in the sandbox), the global `CLAUDE.md` (which points at the unmounted `~/memory`, so its instructions are dead inside the box), and `projects/` + `history.jsonl` session state. Projecting all of that into the agent made its behaviour depend on whatever's installed globally that day — non-reproducible, and full of tools that fail or mislead. Now only a **curated allowlist** is bound (each read-only), default just `.credentials.json` — verified to be the only file `claude` needs to authenticate (it auths with that file alone even when the config-dir root is non-writable). Widen deliberately via `DEVCLAW_SANDBOX_CLAUDE_ALLOWLIST` (comma-separated entries under `~/.claude`). The writable scratch tmpfs overlays (`session-env/`, `shell-snapshots/`) are preserved. `docker run` argv assembly is factored into pure `_build_docker_args` / `_build_claude_mounts` so the mount posture is unit-tested without docker (`tests/test_sandbox_isolation.py`).

### Changed
- **The task brief now carries a code-quality bar — not just "make the tests pass."** The methodology wrapper for `implement_feature`/`fix_bug` (`openhands-runner/runner.py`) previously briefed the agent to get its bearings + verify, but said nothing about *quality* — so the agent optimized for the one thing it was told to satisfy (a green suite) and shipped "a working version": logic inlined wherever instead of in the right module, happy-path-only tests, even dead/no-op code that passes because nothing exercises it (a real pass-rate run produced a `Directory.Enumerate(...).Take(0).Count()` "accessibility check" that enumerates nothing and never throws — green, but meaningless). The wrapper now adds an explicit bar: write code you'd approve in review, match the surrounding architecture (put logic where similar logic lives), follow existing style/error-handling, **no dead/no-op code**, handle real edge/error cases, make added tests genuinely exercise behaviour (incl. failure cases) without weakening existing ones, and — since *a green gate is necessary but not sufficient* — re-read your own diff critically before finishing. This is the quality expectation devclaw (the PM) owes the engineer; repo-specific conventions still come from the repo's own `AGENTS.md`. Covered by `tests/test_runner_wrappers.py`.
- **Delivered PRs now describe themselves.** `delivery.py` used to set the PR/commit **title to the raw goal string truncated mid-word** (`…the single cron with t`) and the body to one line of boilerplate ("Delivered by devclaw. Verified by the task's gate.") — useless for the reviewer who's supposed to *review* it. Now the title is a clean conventional-commit summary (`feat:`/`fix:` from the task kind, backticks stripped, truncated on a word boundary), the branch slug no longer cuts mid-word, and the body carries **what** (the ticket), **verification** (the gate command + verdict), **files changed** (the diffstat), and an honest caveat that a green gate means the tests pass, not that the code is right. Threaded `kind` + the gate verdict from the task into `deliver_change`. Covered by `tests/test_delivery.py`.

### Fixed
- **Runner stdout reader no longer crashes on a large event line.** Both engines created the runner subprocess with asyncio's **default 64 KiB** per-line StreamReader limit. The runner emits one JSON object per line (`event:` / `result:`), and a single event can exceed 64 KiB — a file read/write observation, a big diff. A real feature run hit this: the read threw "Separator is not found, and chunk exceed the limit" and the task was marked `failed` even though the agent's work was complete and correct. The engines now pass a generous `STREAM_LINE_LIMIT` (64 MiB — far above any real event, still bounded) to `create_subprocess_exec`. Found by a live `implement_feature` run on a real .NET repo (the agent's multi-file feature was verified correct + regression-free out-of-band; only devclaw's plumbing had choked). Covered by `tests/test_runner_io.py`.
- **Sandbox curated mount also needs `.claude.json` (account identity), not just the credential.** The first cut of the curated `~/.claude` allowlist defaulted to `.credentials.json` only — verified to *authenticate* (`claude --print`), but a live smoke caught the agentic ACP loop **hanging after init with no actions**: the agent had the OAuth token but not the account identity (`oauthAccount`/`userID` in `.claude.json`) the ACP server needs to act (auth ≠ agency). Default allowlist is now the identity *pair* `.credentials.json,.claude.json`. The genuine leak stays cut — `.claude.json` here carries identity + caches, no `mcpServers`, `projects` empty (skills/plugins/global-CLAUDE.md/history are still excluded). End-to-end smoke now green: agent acts, the verify gate runs in-sandbox and passes, task settles `done`.

## [2026-05-31] — v1 retired, all-Python v2

### Added
- **Host engine (`DEVCLAW_ENGINE=host`).** Runs OpenHands directly on the host (no docker), using the host's `claude` + `~/.claude` — for environments without docker (dev/CI, live validation). ⚠ **No sandbox isolation** (the agent runs as your user with full filesystem access); production uses the docker sandbox. Factored the shared runner-protocol reader into `devclaw/runner_io.py` so both engines use it. Three engine modes now: default (sandbox), `host`, `stub`.
- **Per-role model tiering.** Cognition no longer runs everything on the account-default model (Opus) — each role binds its own tier via env, so an autonomous run stops burning the Pro/Max quota where a lighter model suffices (no API key → the limit is the session quota, not a bill; and lighter models run faster). New env knobs: `DEVCLAW_PLANNER_MODEL` (default `opus` — planning is rare + high-leverage), `DEVCLAW_GRILL_MODEL` (`sonnet`), `DEVCLAW_JUDGE_MODEL` (`haiku`), and `DEVCLAW_EXEC_MODEL` (`claude-sonnet-4-6` — the OpenHands coding agent, which is the token/quota bulk; set `claude-opus-4-8` to opt a run up to Opus). Two chokepoints: host calls thread `--model` through `planner.call_claude` (new `model` param + `claude_with_model` factory binding each role's default caller); the sandbox path passes the model in the runner payload → `ACPAgent(acp_model=…)` (Claude ACP selects it via session `_meta`). Empty value → account default (no regression). Covered by `tests/test_model_tiering.py`. Verified live: host roles resolve to distinct models (`opus`→claude-opus-4-8, `sonnet`→claude-sonnet-4-6, `haiku`→claude-haiku-4-5 via `modelUsage`), and the in-sandbox `acp_model` is honored — the identical trivial task costs ~5.9× more pinned to Opus than to Sonnet, matching the model price ratio.
- **Abort handling — a kill switch for tasks and programs (16 tools total).** Two new MCP tools: `cancel_task(task_id)` and `cancel_program(program_id)`. Until now DevClaw was crash-safe (`recover()` revives orphaned `running` tasks) but had **no way to deliberately stop** in-flight work — no tool, no terminal state, and crash recovery would have resurrected anything you killed. New terminal status **`cancelled`** (distinct from `failed`) for both tasks and programs: it's terminal, so `recover()` (which only reaps `running` rows) leaves an abort aborted across restarts. Cancellation actually tears down the live run — `TaskQueue` now indexes each running task's `asyncio.Task` so cancel can reach in and cancel it, and `run_sandcastle` grew a `finally` that `docker rm -f`s the named container (killing the `docker run` client alone doesn't stop the container). Cancelling a program stops scheduling, cancels pending children, and tears down running ones; cancelling a single child sticky-cancels its program (a hole in the DAG blocks its dependents — same shape as sticky-failure). Covered by `tests/test_cancel.py`.
- **Steer inbox — redirect a running build (build-from-scratch step 5).** New `steer(project_id, message)` MCP tool (14 tools total) injects mid-build direction (e.g. "use Postgres, not SQLite") into the project's **not-yet-started** tasks — running/done tasks are untouched, so a long build responds to direction without restarting. Recorded in the project's `steer_log` + an append-only `steer-inbox.jsonl`. Task mutation goes through `TaskQueue.steer_program` (single-writer); `StateStore.append_note_to_pending_tasks` does the pending-only update.
- **Stub-engine harness validation (`DEVCLAW_ENGINE=stub`).** A deterministic engine + cognition (`devclaw/stub_engine.py`) the server wires in place of OpenHands + claude, so the *entire* eval pipeline (`build_project → grill → approve → build → score → archive`) runs end-to-end with no docker and no claude — proving the plumbing so a live failure isolates to agent quality. For the golden project the stub writes a genuinely-working `jyq`, so the green path (acceptance pass) is provable offline (`acceptance_pass_rate = 1.0`).
- **Failure-analysis judge for the eval harness.** `evals/run.py --judge` runs a second `claude` pass after each build that reads the spec + task DAG + event digest + acceptance result and buckets the run into a fixed failure-mode vocabulary (`success`, `planning_error`, `incomplete_build`, `constraint_violation`, `acceptance_gap`, `engine_failure`, `stuck`, `other`) with a diagnosis + a concrete suggestion. `summarize_verdicts` rolls N runs into a `by_category` breakdown + `top_failure_mode`, so failures aggregate and point at where to spend the next polish pass — automating the "analyze what went wrong" loop. New `devclaw/eval_judge.py` (unit-tested; cognition stubbed).
- **Eval harness — golden-project build smoke test.** `evals/run.py` drives the real pipeline (`build_project → grill → approve → build`) N times against a fixed project, with the grill answered from a script (`answers.txt`) so the spec is held constant and the *build* is what's measured. Each run is graded against a hard acceptance check (`accept.sh`) and archived; `devclaw/evals.py` (unit-tested) scores per-run (acceptance, milestone-completion %, task counts, wall-time, stuck) and aggregates N runs into a **pass-rate** — the success metric, comparable across git SHAs to measure progress. Ships one golden project (`evals/json-yaml-cli`, a JSON↔YAML round-trip CLI). See `evals/README.md`. This is the project's measurable answer to "does OpenHands have the skill-quality for autonomous work?"
- **Elicitation grill — build a project from scratch (step 4).** Four new MCP tools: `build_project(idea, workspace_dir)` starts a project and DevClaw **grills you one question at a time** (each with a recommended answer) to a shared spec; `answer_question(project_id, answer)` walks the interview; `get_project(project_id)` shows state across phases; `approve_spec(project_id)` plans the spec into a milestone DAG and starts the build. The grill methodology adapts [Matt Pocock's MIT `grill-me`](https://github.com/mattpocock/skills); cognition runs via `claude` (mechanism/cognition split), capped at `DEVCLAW_MAX_GRILL_QUESTIONS` (default 20). Project idea/transcript/spec persist to `$DEVCLAW_STATE/projects/<id>/` (human-readable). New `devclaw/{elicitation,project_store,project_service}.py`; approval hands an already-planned DAG to the executor via `TaskQueue.start_planned_program` (no plan-time recovery edge case).
- **Plan-from-spec (build-from-scratch step 3).** New `planner.plan_spec(spec, workspace_dir)` decomposes an *approved spec* (the shared understanding from the elicitation grill) into a **milestone-ordered DAG** — grounded in the spec's milestones, acceptance criteria, scope, and constraints, distinct from the bare-goal `plan_goal`. Tasks now carry an optional `milestone` (new SQLite column + forward-compat ALTER, surfaced in `get_program`/`list_tasks`), persisted by the queue. The `build_project` tool that produces the spec lands in step 4.
- **Durability + crash recovery (build-from-scratch step 2).** Scheduling is now reconciled from DB state by a single `_pump`, so concurrency is crash-consistent (derived from `running` rows, not an in-memory counter). On startup `recover()` resets tasks orphaned in `running` by a dead process back to `pending` (logged as a `reaped` event); a **heartbeat tick** (`DEVCLAW_TICK_SECONDS`, default 10s) advances DAGs and resumes recovered work from disk, so a multi-day build survives restarts. A **cheap-idle guard** makes an idle tick ~free (one COUNT). New **global concurrency cap** `DEVCLAW_MAX_CONCURRENT` (default 4) with backpressure, alongside the per-program cap.
- Optional bearer-token auth for the HTTP transport via `DEVCLAW_TOKEN`. When set, every route except `/health` requires the token (`Authorization: Bearer …` header or `?token=` query param); unset keeps local dev open.

### Changed
- **Rewrote the host orchestration from TypeScript to all-Python.** The MCP server is now [FastMCP](https://github.com/jlowin/fastmcp) (`devclaw/server.py`); the planner, SQLite state store, async task queue, and docker-sandbox runner are Python modules under `devclaw/`. The TypeScript (`src/`, `test/`, `package.json`, `tsconfig.json`) is gone. Behaviour, MCP tool surface, wire shapes, transports (stdio + streamable-HTTP), the `/dashboard` + SSE feed, and the `DEVCLAW_TOKEN` bearer auth are all preserved. Rationale: OpenHands has a Python-only SDK, so Python was already mandatory inside the sandbox — going all-Python collapses the two-language split into one toolchain. Run it with `devclaw-mcp` (or `python -m devclaw.server`); test with `pytest`. The in-sandbox `openhands-runner/runner.py` is unchanged.
- Flattened the project from `v2/` to the repo root and renamed the package `@devclaw/v2` → `devclaw`.
- The MCP server version now derives from `package.json` (was a hardcoded literal that had drifted to `0.0.5`).
- Renamed `python-runner/` → `openhands-runner/` (name by role, not language); the install script is now `npm run openhands:install` (was `python:install`).
- README rewritten around the live v2 system (MCP server + OpenHands execution engine + per-task Docker sandbox); removed references to the personal `~/.life` memory layout and private infra.

### Fixed
- Eval harness bugs surfaced by the stub validation: `evals/run.py` passed a **relative** `accept.sh` path to a subprocess whose cwd is the workspace (→ phantom acceptance failures), and `accept.sh` assumed a bare `python` on PATH. Now the accept path is absolute and the check runs under the harness's own interpreter (`$EVAL_PYTHON`); the golden project's contract is `python3 -m jyq`.

### Removed
- **v1 retired.** Deleted the LangGraph orchestrator (`orchestrator/`), the markdown dev-workflow skills (`skills/`), their v1 design docs (`docs/architecture-{tasks,curator,orchestrator-port}.md`), and v1 helper scripts/examples. The OpenClaw → DevClaw v2 cutover is complete; v1 lives on in git history as prior art.
