# Dune Runner: project status

_Source of truth for this app's claude.ai chat. As of 2026-12-30._

Open-world off-road driving and flight game: one game, two targets (web, Android). The iPhone app is a separate Unity project.

## Current state

| | |
|---|---|
| Version | **1.2.46** (versionCode 56, commit 4f40fe0, 2026-12-29) |
| Platforms | Web, Android APK |
| Downloads | Public repo **Mkuz1/dune-runner-release** (`DuneRunner.apk`, `version.json` read by the in-app updater) |
| Website | **https://dunerunner.pages.dev**; the site IS the game folder `app/src/main/assets/game` |
| iPhone app | **The Unity version**, private repo **Mkuz1/dune-runner-ios** (decided 2026-12-30). The old WebView iPhone app is retired and no longer built from here |
| App Store / Play | Not live (Play Store graphics are in the repo, PR #1) |

## Rules specific to this app

- **Every push to `main` builds and ships a new APK and the website** (`build.yml`) and players get an update prompt. Ask Mohamad before merging site-only changes. For a docs-only commit such as this file, put `[skip ci]` in the commit message.

## Recent changes

- 2026-12-30: Privacy page now covers the new iPhone app (no internet, saved on device), for its App Store listing. On branch, not released yet.
- 2026-12-30: **Old iPhone app retired** (Mohamad: discard it and use the Unity one; on branch, not released yet). Removed `ios/`, the iOS build job, the IPA from releases and from the update feed (installed old copies then stop offering updates), and the iPhone mentions in the site text. The website still plays in iPhone browsers. IPAs in past releases (up to 1.2.46) are left in place.
- 2026-12-30: **Decision: the Unity version becomes the iPhone app** (Mohamad). Unity 6 (URP), project folder `UnityPhone`, worked on in the Mac chat "Dune Runner Unreal Engine port"; the Unreal trial was dropped. iPhone first, then iPad and Mac, no Android from Unity. It has the 6x6 with a cockpit view, the desert areas, Metro Coast city, Frost Peak and an F-35 jet. The Mac chat reports 356 checks passed on the Mac before the last colour changes; the new Frost Peak is not yet built for or measured on an iPhone.
- 2026-12-29: **New truck model** built from Mohamad's five-view reference sheet and spec (released in 1.2.46): stacked twin headlights with amber strips, framed black grille, plate bumper with hoop, silver skid plate, tow mirrors, see-through cabin with seats, roof rack with LED bar, sport bar with orange boards, spare wheel, two jerry cans, new six-spoke wheels. Same size and axle positions, so handling is unchanged. Source: `tools/pickup6x6/headless/truck.py`. Phones, tablets and Low load a lighter copy, `models/pickup6x6-lite.glb`.
- 2026-12-28: **Realism pass, computers only** (Mohamad's list; released in 1.2.46). High and Ultra on desktop: ambient occlusion, sun shafts, camera motion blur, shadows that soften with distance, light through leaves, wind ripples in sand, procedural relief and roughness on the truck, blown sand, dust lit by time of day, new colour grade; Ultra also mirrors the land in the sea. If a computer is slow the game drops these one by one before lowering resolution. Phones, tablets and iPhones keep their light renderer. New files `src/cinematic.js`, `src/softshadow.js`. Daytime light and reflections come from a photographed HDRI sky (`textures/sky_day.hdr`, Poly Haven "Kloofendal 48d Partly Cloudy (Pure Sky)", CC0, 1.4 MB, loaded after start on those settings only).
- 2026-12-19: **Better game controller support** (Mohamad: add the proposed features). Already there: RT/LT drive and brake, left stick steer, A climb, B handbrake, RB turbo, X fly, Y camera, Start recover. New: A or Start presses START ENGINE, the D-pad drives like the arrow keys, LB comes down in flight, the right stick looks around the truck, and the start screen lists the controller buttons.
- 2026-12-19: **Software-graphics warning fits the device** (smoke-test fix, Mohamad: fix the shortcomings). When WebGL runs in software, Android still gets "Update Android System WebView and Chrome"; computers and iPhones now get "Turn on hardware acceleration in your browser settings or update your graphics driver, then reload the page" instead of Android advice. `src/main.js` only.
- 2026-12-18: **Store listings refreshed for reach** (Mohamad: every listing should show all features in a catchy way with better store SEO). Google Play: title "Dune Runner: Off-Road 6x6", text says 6x6 (it still said 4x4), Arabic and French listings. All text in `store/listing-refresh.json`.
- 2026-12-18: **Build files (GitHub Actions artifacts) now expire sooner** so the account's artifact storage stops filling up (it blocked MK Draw and MK Board builds on 18 Dec): 3 days for builds and screenshots, 7 days for store files (Play bundle, Microsoft Store package). Releases are unaffected; download a store file within 7 days of its run. Old artifacts were deleted by hand the same day.
- 2026-12-18: QA notes (test plan, bug log) moved from `replica/` to `qa/`. Docs only.
- 2026-12-13: New workflow `keep-latest-build.yml`: after each build it deletes older copies of the build files (GitHub Actions artifacts) and keeps only the newest of each, so the account's artifact storage quota doesn't fill up again (it was full on 2026-12-13 and blocked uploads; 803 old artifacts, about 22 GB, were deleted across all repos). Also runs weekly and by hand. GitHub releases are not affected.
- 2026-12-07: **Follow MK Apps** icon buttons (Instagram, Facebook, Threads, TikTok, the accounts connected in MK Publish) on the start screen, website only (hidden in the Android/iPhone apps, like the koussa.net link); `sameAs` added to the JSON-LD author. Merging ships a new APK/IPA build.
- 2026-11-27: **Website security headers** (MK Apps security review): CSP, HSTS, X-Frame-Options DENY, nosniff, Referrer-Policy and Permissions-Policy for every page, in `app/src/main/assets/game/_headers`. The CSP lists exactly the hosts the site uses (Google Fonts, GitHub API, Cloudflare Web Analytics); if you add a new script, font, embed or API host, add it to the CSP or it will be blocked.
- 2026-12-05: Mohamad decided the truck is called a **6x6** everywhere (it is the 6x6 pickup model). Site meta/share text, web manifest, Play listing draft and README changed from 4x4 to 6x6.

- 2026-11-26: Play Store graphics (PR #1); koussa.net invite (PR #2); SEO/share previews (PR #3), shipped as build 1.2.41.
- 2026-11-18: More realistic look (sky, clouds, daylight, desert scrub); iOS black-square fixes.

## Open items

- Google Play submission if wanted.
- Unity iPhone app: private repo **Mkuz1/dune-runner-ios** created 2026-12-30; the project still has to be uploaded to it from the Mac.
- Unity iPhone app: the F-35 model's licence is non-commercial (CC BY-NC-SA 4.0, as noted in the Mac chat); replace it before any paid release.
- Unity iPhone app: decide its App Store name and bundle id.

## Rules for every MK app (decided in the MK APPS project)

- **This file is the hand-off to the app's own Claude chat.** That chat reads it from GitHub through Project knowledge. Every change to this app (code, release, store, website, decision) must also update this file in the same PR or commit.
- **Nothing local-only.** Every asset, store file and site file lives in the app's GitHub repo. Signing keys and passwords are the only exception and are never committed (they stay in `~/keys` on the Mac).
- **Websites deploy themselves** to Cloudflare Pages from GitHub Actions on push (secrets `CLOUDFLARE_API_TOKEN` / `CLOUDFLARE_ACCOUNT_ID` are set on the repo). No manual or terminal deploys.
- **Every app site invites visitors to https://www.koussa.net** (the MK Apps showcase, source in `Mkuz1/MK-APPS`, served by Cloudflare project `mkuzapps`). Keep that card when editing the site, and update the app's row in `MK-APPS/build.py` when platforms, versions or store links change.
- **SEO and share previews (done 2026-11-26):** keep the OG + Twitter tags with an absolute 1200x630 image under 300 KB, canonical, favicon.ico + 192/512 icons + 180 px touch icon, web manifest, robots.txt, sitemap.xml and SoftwareApplication JSON-LD. When replacing a share image, give it a new file name so WhatsApp refreshes its cache.
- **Store badges only for what is really live.** Re-check the App Store / Play page before adding a badge.
- **Mohamad merges pull requests himself** (Claude Code's auto mode on the Mac blocks `gh pr merge`).

---
_Last updated 2026-12-30. Update this file with every change to the app._
