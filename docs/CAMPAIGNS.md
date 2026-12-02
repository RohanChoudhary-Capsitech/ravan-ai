# Campaigns

A campaign is a named group of saved searches with a **playbook**: extra research instructions added to every
search in it. Campaigns are created once on first start (`campaigns.BUILT_IN`) and never run on their own
(`every_days = 0`); each search runs only when the owner presses **Run**. Deleting one is respected (it is not
re-created).

## Mobile Gaming Clients (`prompts/playbooks/mobile_gaming.md`)
| One-click search | Engine | Window |
|---|---|---|
| Find Mobile Game Clients Now | Client Hunter (active requirements) | 7 days first, up to 30 |
| Find Mobile Game Studios | Lead Generator (potential customers) | 60 days |
| Find Publishing Partnerships | Client Hunter | 30 days |
| Find Mobile Game Porting Projects | Client Hunter | 30 days |
| Find Future Mobile Gaming Opportunities | Opportunity Radar (signals, never confirmed requirements) | 60 days |

The playbook carries the target services and customers, the query library (direct, partnership and future-demand
queries, which the agents extend), the source list (LinkedIn public posts via search only, Reddit, Unity, Godot and
Unreal forums, itch.io, GameDev.net, PocketGamer.biz, GamesIndustry.biz, Game Developer, publisher sites, funding
news, Kickstarter, procurement portals, freelance marketplaces; not only Upwork), the qualification questions and
the exclusions. Revenue-share-only projects are excluded unless **Business Profile > Also show revenue-share
projects** is on, in which case they are kept with a red flag.

Country and budget preferences come from the Business Profile (preferred countries, minimum budget).

## Game facts
Every agent report now includes `platform` (android / ios / both / other / unknown), `genre`, `engine` and
`project_size` (small / medium / large / unknown), exactly as the source states them. They are shown on client
cards, used in outreach drafts ("It sounds like a Unity puzzle game for Android and iOS"), and filterable under
**Clients > More filters** (platform, project size, engine, genre, country, service, budget stated). A game for
"both" platforms matches the Android and the iOS filter.

## Results and report
The campaign panel (Find Clients and Dashboard) links to current requirements, potential customers and future
opportunities separately, and **Download report** builds the standard research report
(`GET /api/campaigns/report.md?collection=...`): searches and researchers, results against the research targets
(10 / 10 / 10 for Mobile Gaming Clients; targets, not quotas), results by type with platform, genre, engine,
budget, quote check and second-AI check, red flags, source coverage and unreachable sources, rejected candidates
with reasons, possible duplicates, recommended actions and limitations. The report contains real prospect data:
it is generated on demand and never stored in git.

Outreach drafts are built on request from Business Profile facts and stored facts only; nothing is sent.
