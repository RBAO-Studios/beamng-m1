# M1 Sydney to Brisbane for BeamNG.drive

Drive the M1 and Pacific Highway from Wahroonga in Sydney to Bald Hills in Brisbane, at true 1:1 scale, in one unbroken drive. The route is 908 km in each direction, and no loading screens interrupt it.

This is an early playtest, made by **RBAO Studio Development** and **Claude** (Anthropic's AI).

![A yellow car on the Hawkesbury River bridge at sunset, with the title M1 Sydney to Brisbane](docs/title.jpg)

**[Watch the video on YouTube](https://www.youtube.com/watch?v=6I5A8Q2oY68)**

[![Watch the video: a truck on the M1 with the title 1:1 scale, Sydney to Brisbane, 908 km](docs/video-thumbnail.jpg)](https://www.youtube.com/watch?v=6I5A8Q2oY68)

| | |
| --- | --- |
| ![Hawkesbury River bridge from the air](docs/hawkesbury-river-bridge-aerial.jpg) Hawkesbury River bridge | ![Mooney Mooney Creek bridge](docs/mooney-mooney-creek-bridge.jpg) Mooney Mooney Creek bridge |
| ![A truck on the motorway near Mount White](docs/truck-traffic-mount-white.jpg) Truck traffic near Mount White | ![Green hills beside the Coffs Harbour bypass](docs/coffs-harbour-bypass.jpg) Coffs Harbour bypass |
| ![The Queensland border sign](docs/queensland-border.jpg) Queensland border | ![Gateway Bridge in Brisbane](docs/gateway-bridge-brisbane.jpg) Gateway Bridge, Brisbane |
| ![Distance sign on the Pacific Motorway at Wahroonga](docs/sign-pacific-motorway-wahroonga.jpg) Leaving Sydney at Wahroonga | ![Overhead signs for Brisbane and the Logan Motorway](docs/sign-brisbane-logan-motorway.jpg) Overhead signs on the way into Brisbane |
| ![Long steep descent warning sign](docs/sign-long-steep-descent.jpg) Long steep descent warning sign | ![Hunter Valley Vineyards sign](docs/sign-hunter-valley-vineyards.jpg) Hunter Valley Vineyards sign |
| ![Byron Bay tourist drive sign](docs/sign-byron-bay-tourist-drive.jpg) Byron Bay tourist drive sign | ![Gateway Motorway exit sign](docs/sign-gateway-motorway.jpg) Gateway Motorway exit sign |
| ![Sunshine Coast and Redcliffe sign](docs/sign-sunshine-coast.jpg) Sunshine Coast and Redcliffe sign | ![Sugar cane north of Harwood](docs/harwood-sugar-cane.jpg) Sugar cane north of Harwood |

*Taken in the game with graphics settings raised. Brightness and colour were adjusted afterwards.*

## Download and play

**[Download the map from Google Drive](https://drive.google.com/file/d/1UEd8K_jmexuxuK67IggqYXLIxY_NxLbF/view?usp=sharing)**

1. Open the Google Drive link above and download `m1_unbroken_playtest.zip` (2.08 GB). Google may say that the file is too large to scan for viruses. That is normal for a file this size.
2. Close BeamNG.drive.
3. Put the zip in your BeamNG `mods` folder. **Do not unpack it.** To find the folder, open the BeamNG launcher, choose **Manage User Folder**, open the folder, then `mods`.
4. Keep at least 6 GB free on that drive, because the game stores its own copy of the roads as you drive.
5. Start the game, choose **Freeroam**, then **M1 unbroken: Wahroonga to Brisbane**.

Remove any older M1 files from your `mods` folder first. To uninstall, delete the zip.

The green **Code** button downloads the build scripts and an early test level, not the full map.

### What to expect

- It was built for BeamNG.drive 0.41.
- Our test PC (GTX 1060 6 GB, Ryzen 5 1600X, 16 GB of memory) runs it at about 30 to 45 fps without traffic, and about 25 to 29 fps with seven traffic cars.
- The first drive through each area stutters, with pauses of up to half a second, while the game converts the road. The second time is much smoother.
- AI traffic is included. Add it with the game's own spawn traffic button. About one vehicle in three is a truck, some with trailers. Traffic stays on the motorway.
- Traffic is new. In a busy test with 11 vehicles, one car stopped dead and caused a pile-up. Night driving, lane ends and the joins between sections are not yet tested with traffic.
- Parked cars are only scenery.
- The first time you choose a far start point, such as Brisbane, the game can look frozen for more than 30 seconds. Give it a minute.
- It has had little testing on other PCs. If it does not load on yours, please tell us.

To check that your download is complete, its SHA256 is `ae22dec1b862982959c28b5d00ae078a1e1f5b62c84c1db0ded1e9f39a5684dc`.

### New in the 2 January 2027 version

If you have the older file, replace it. Do not keep both.

- Cars no longer hit invisible blocks beside bridge columns.
- Two houses that stood on the lanes are gone.
- Sign posts no longer show through the front of signs, and trees that covered signs are gone.
- Switching straight to another map no longer causes an error.

## What is in the map

- Both carriageways, with ramps, bridges, tunnels, barriers and lane markings
- Road signs along the route
- Rest areas and service centres
- AI traffic with cars, trucks and trailers
- Bushland, sugar cane, bananas and blueberries where they grow
- Buildings and streets beside the motorway around Tweed Heads, the Gold Coast and Brisbane
- A route map window, and many places to start from

## How it works

BeamNG normally loads a whole map at once, and positions lose precision far from its centre. That does not work for 908 km, so this mod does three things:

1. **It loads only what is near you.** The route is cut into thousands of small pieces. A script adds pieces ahead of the car and removes those behind it. Only the road and ground close to the car are solid, which keeps pauses short.
2. **It moves the map under you.** The route is made of 14 sections, each with its own map centre. About every 65 km, the car is moved to the next centre. The same scenery exists on both sides of the join, so the change should be hard to notice.
3. **It uses cheaper scenery far away.** Real 3D trees stand near the road and the car. Further out they are replaced by flat pictures.

The map is made by scripts, not by hand:

1. Roads, signs and heights come from our own 1:1 browser model of the M1, which is based on open map and survey data.
2. Python scripts turn that into BeamNG road, ground, barrier, sign and building shapes.
3. Canopy height data decides where trees stand, and open building outlines decide where buildings stand.
4. Checking scripts look for holes, blocked signs and missing files before anything goes into the game.

Some things are estimates. Some of the height surveys are older than the motorway, so levels on the newer parts may be wrong. Some signs and buildings are our best guess.

## What is in this repository

| Place | What it holds |
| --- | --- |
| [Google Drive](https://drive.google.com/file/d/1UEd8K_jmexuxuK67IggqYXLIxY_NxLbF/view?usp=sharing) | The playable map (not stored in this repository) |
| [`sections` branch](https://github.com/RBAO-Studios/beamng-m1/tree/sections/sections) | Scripts for the full route. Start with `HOWTO.txt` |
| `build-…` branches | Built parts of the map, used to put it together |
| `mod/` and `converter/` on this branch | The first 10 km test level (Cowan to Mount White) and its scripts |

The scripts also need the data files of our browser model, which are not in this repository.

## Report a problem

Open an [issue](https://github.com/RBAO-Studios/beamng-m1/issues) with the nearest town or exit, your direction, your car, your graphics card and a screenshot.

## Using this project

The full terms are in [LICENSE.md](LICENSE.md). In short:

| You may | You may not |
| --- | --- |
| Play it for free | Re-upload or share copies of the mod without permission from RBAO Studio Development |
| Edit it for yourself | Sell the mod, or a lightly changed copy of it |
| Use parts of it in your own projects, with credit | Put the download behind a paywall |
| Use it commercially with credit, such as in monetised videos or as parts of a larger project | Remove the credits |

**Credit line:** `M1 Sydney to Brisbane by RBAO Studio Development and Claude (Anthropic)`, with a link to this page.

To share the map, link to this page instead of uploading a copy.

The open map data inside the project keeps its own licences, which our terms do not change. See [CREDITS.md](CREDITS.md).

This is an unofficial fan project. It is not made or endorsed by BeamNG GmbH, Transport for NSW, the Queensland Government or Anthropic. BeamNG.drive is a trademark of BeamNG GmbH.
