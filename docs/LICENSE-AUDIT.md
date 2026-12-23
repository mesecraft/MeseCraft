# MeseCraft license audit

MeseCraft was temporarily removed from ContentDB over copyright concerns. This document records how the game's media was checked, what was found, what has been fixed, and what is still open. It is kept up to date as items are resolved.

## How the media was checked (November 2026)

- **Textures:** all 4,150 PNG files were compared against the textures in eleven Minecraft client versions, from 1.2.5 to 26.3, taken from Mojang's own downloads. The comparison used exact pixel matches and image similarity. Every flagged pair was then checked by eye. They were also compared with Mineclonia's free textures.
- **Sounds:** all 972 sound files were compared against Minecraft's 8,417 sounds, first for identical files and then by waveform. They were also compared against the original DOOM sounds and the Freedoom sounds.
- **Licenses:** every mod's license files and credits were read, looking for missing licenses, missing credits and non-commercial terms.

**Second scan (8 November 2026):**
- **Textures:** all 4,159 PNG files were compared again against Minecraft 1.2.5, 1.7.10, 1.12.2 and 26.3 (Mojang's downloads and a local install), including flipped, rotated, recoloured and enlarged copies. A separate pass looked for textures whose transparent outline matches a Minecraft texture exactly, which catches recolours. Every candidate was checked by eye.
- **Sounds:** all 974 sound files were fingerprinted against Minecraft's 5,927 sounds from 1.2.5 to 26.3, allowing for trimming and re-encoding. Control copies of Minecraft sounds scored as matches, so the method works. Close candidates were confirmed by waveform correlation.
- **Licenses:** every mod was checked for a license file and for copyleft notices. All 180 freesound.org links and 10 soundbible.com links in the credits were checked against their current license pages. Untraced music was compared against Kevin MacLeod's library.

- **Models:** every mob model was compared with the models in MineClone2, Mineclonia, 22i's amc, TenPlus1's mobs, D00Med's, ElCeejo's and blert2112's mods, to trace its source. Each was also compared box by box with Minecraft's own mob geometry from Mojang's bedrock-samples. The test was calibrated on Mineclonia's cow, pig, wolf and polar bear, which score as Minecraft-shaped, and on models known not to be from Minecraft.

**Third pass (23 December 2026):** the scans above only compared against Minecraft and DOOM, so most of the remaining textures were looked at by eye for characters and logos from elsewhere. Minetest Game, dfcaverns, sign lettering and duplicates were left out of this pass.

**Fourth pass (23 December 2026):** the whole game was checked again for anything from outside Minecraft. All 4,177 image files were looked at on labelled contact sheets, with close-ups of anything that looked like a known character, logo or photo. The 113 mob sounds credited to Freedoom were compared by waveform with Freedoom 0.13.0's own sounds, and all matched. Author tags inside the sound files were compared with each mod's credits. The 1,529 names and descriptions shown in game were read for other works' names. This pass relies on recognising things by eye, so it can miss a character the reviewer doesn't know.

**Limits:** this can't detect copies that were redrawn by hand, sounds that were pitch-shifted, or assets taken from other games. The model check only catches box models built from Minecraft's shapes.

## Fixed

| What | Problem | Fix |
|---|---|---|
| `farming`: melon block, melon stem and barley stage textures | Matched Minecraft's melon and wheat | Replaced with upstream Farming Redo's 2022 redraws: TenPlus1 (CC BY 3.0), and the melon block by alerikaisattera (CC BY-SA 4.0) |
| `pie`: `pie_inv.png` | Minecraft's cake | Removed. The inventory now shows the 3D cake |
| `emoji`: `emoji_sound.ogg` | Minecraft's experience orb sound, byte for byte | Replaced with a new sound made for MeseCraft (CC0) |
| `hangglider`: `hangglider_flak_shot.ogg` | Matched Minecraft's old explosion sound | Removed. It now plays the game's CC0 `tnt_explode` at a higher pitch |
| `helicopter`: `helicopter_motor.ogg` | Non-commercial license (Robinhood76, BY-NC) | Replaced with a new sound made for MeseCraft (CC0) |
| `new_fireworks`: both sounds | One was non-commercial (Syna-Max, BY-NC), and which file it was wasn't recorded | Rocket replaced with a new sound (CC0). The bang plays `tnt_explode` |
| `mesecraft_mobs`: cod, dolphin, turtle, snapper, wolf collar, spiderweb item, salmon | Copies of Minecraft textures (issue #111) | Replaced earlier with original art |
| `mesecraft_mobs`: 43 Mineclonia textures | Uncredited, or credited to the wrong source | Credited to Mineclonia and Pixel Perfection by XSSheep (CC BY-SA 4.0) in `credits.txt`. The spider was credited to lottmobs |
| `mesecraft_mobs`: 38 Freedoom sounds | Freedoom not credited; its BSD license requires the notice | Listed in `credits.txt` with `LICENSE-freedoom.txt`. None of the 959 sounds checked match the original DOOM |
| bees, smoke, paintings, itemframes, mob_horse, geomoria_lootchests | No license file | `LICENSE.txt` added, from each mod's upstream or its own code |
| `mesecraft_mobs`: 25 humanoid mob skins | Uncredited skins from skin sites, several copying Minecraft blocks (the boomer was a creeper with TNT) | Replaced with original skins drawn by `utils/skingen/skingen.py` |
| `mesecraft_mobs`: cacodemon, cyberdemon, mancubus, hell baron, imp, pinky and lost soul | Named and styled after DOOM's monsters | Renamed after Freedoom's monsters: trilobite, assault tripod, combat slug, pain lord, serpentipede, flesh worm and hatchling. Humanoid ones got new skins; D00Med's models (CC BY-SA 3.0) were recoloured by `utils/skingen/recolor.py`; all their sounds are Freedoom's |
| `mesecraft_mobs`: about 100 sounds | No recorded source, sounds from a deleted freesound pack (JarAxe), one from freesfx.co.uk (no redistribution), one BY-NC (Timbre) | Rebuilt from Freedoom (BSD) by `utils/mobsounds/freedoom_sounds.py`, which records each file's source |
| `mesecraft_mobs`: the other sounds | Not credited | Traced and credited: SnowSong by Alecia Shepherd (CC BY-SA 4.0, from the file tags), freesound.org CC0 and CC BY 4.0 sounds named in the mob code, and pooper (CC BY-SA 3.0) |
| `mesecraft_mobs`: jabberer, cave floater, facehugger, penguin, panda, crocodiles, kangaroo, flying saucer, rat, tree monster | Not credited | Credited from the sources named in the mob code: D00Med (CC BY-SA 3.0), AspireMint (CC BY-SA 3.0), ElCeejo (GPLv3), Zeg9's ufos (WTFPL), PilzAdam |
| `curtains` | No license; textures of unknown origin | Rewritten for MeseCraft with new textures (AGPLv3) |
| `radioactive_gas` | No license upstream (Pandorabox) | Rewritten for MeseCraft with a new texture (AGPLv3) |
| `fruit_tools`: `melon_slice.png` | Minecraft's melon slice, mirrored | Removed. The thrown melon uses Farming Redo's melon slice |
| `mesecraft_torch`: `mesecraft_torch_coal_powder.png` | Minecraft's gunpowder outline, darkened | Redrawn by `utils/skingen/items.py` |
| `mesecraft_mobs`: bat, sheep, deer, clownfish and demon eye textures; skeleton sword and bow | No traceable source. The bat and sheep were wrongly credited to Mineclonia | Repainted by `utils/skingen/repaint.py`, which keeps only the UV layout; sword and bow redrawn. The deer and clownfish were later replaced with new models and textures (below) |
| `mesecraft_christmas`: 7 mob skins and 8 costumes | Uncredited skins from skin sites; the orange parka copied Kenny from South Park | Redrawn by `utils/skingen/holiday.py` |
| `mesecraft_halloween`: 9 mob skins; wizard, forest spirit and killer costumes | Uncredited skins; costumes copied Harry Potter, Totoro and Michael Myers | Redrawn by `utils/skingen/holiday.py`. The other costumes are GreenXenith's (MIT), now credited |
| `mesecraft_christmas`: reindeer, garlands, candy cane and other items | Not credited | Credited to GreenXenith's christmas_decor (MIT) |
| `mesecraft_christmas`: sleigh bell and reindeer sounds | No source recorded | Replaced with CC0 freesound recordings. The bell and Santa sounds were traced to CC0 sources |
| `mesecraft_magic_mirror`: teleport sound | No source recorded | Replaced with a sound made for MeseCraft (CC0) |
| `gramophone`: Christmas records | No source recorded | Three traced to Kevin MacLeod (CC BY 4.0) and credited; "Jingle Bells" replaced with his version |
| `gramophone`: `DISABLED.txt` | Said the mod was disabled for a non-commercial license, but it still loaded | The non-commercial track was already replaced in 2023; the stale note was removed |
| `mesecraft_announcements` | Forked from a mod with no findable license | Rewritten for MeseCraft (AGPLv3) |
| `mesecraft_mobs`: three missing sounds (bogeyman damage, panda, skeleton fighter) | Referenced but missing | Built from Freedoom, or pointed at existing credited sounds |
| bweapons, gadgets and lootchests modpacks, castle, decorations_sea, magic_materials, shipwrecks, cleaner, signs, lightning, hbhunger, show_wielded_item | GPL/LGPL code without the license text | `LICENSE.txt` added with the full GNU text |
| hbarmor, hudbars, mana, mtg_plus, playereffects, pyramids, tsm_railcorridors | MIT code without the notice | `LICENSE.txt` added with the MIT notice |
| MeseCraft's own mods without a license file | Unclear license | `LICENSE.txt` added pointing to the game's AGPLv3 |
| `mesecraft_christmas`: about 60 item, decoration, crop, tool and armor textures and 6 paintings | Credited to people with no license, or not credited; the paintings were downscaled photos and illustrations | Redrawn by `utils/skingen/xmas_items.py` |
| `mesecraft_mobs`: 3D models | Sources mostly not recorded | Traced by comparing geometry: MineClone2/Mineclonia by 22i (GPLv3), D00Med (CC BY-SA 3.0), TenPlus1's mobs, ElCeejo (GPLv3), sapier's shark (CC BY-SA 3.0), Zeg9's ufos (WTFPL), Minetest Game's character (CC BY-SA 3.0). Credited in `credits.txt`; an unused duplicate fish model was removed |
| `mesecraft_mobs`: turtle and shorn sheep models | Box-for-box recreations of Minecraft's turtle and sheared sheep, found by comparing box sizes with Minecraft's mob geometry; the turtle's source wasn't recorded and the shorn sheep's couldn't be traced | Turtle traced to 22i's amc mod (GPLv3), the same author and license as Mineclonia's models. The sheep now uses Mineclonia's two-texture model and textures; shearing hides the wool texture, and the separate shorn model was removed |
| `mesecraft_mobs`: clownfish, deer and crocodile egg models | No recorded source. They didn't match Minecraft's geometry or any mod checked, but couldn't be credited | Replaced with new models built by `utils/models/mobs.py`, together with new textures (the deer, 13 clownfish colours after real anemonefish, the egg and its icon). The new models were checked against Minecraft's mob geometry and match nothing |
| `drawers`: controller top, side and front textures | The top looked like Minecraft's smooth stone, and the side and front were drawn on the same stone. Credited to Justin Aquadro (MIT) from Storage Drawers, a Minecraft mod | Redrawn as a steel panel by `utils/skingen/items.py` |
| Credit fixes | | `mesecraft_bucket` credits ElementW for the bucket textures; `mesecraft_beds` credits the Blender Foundation (CC BY 3.0) for `bouncy.ogg`; SnowSong credits for toolranks and mob_horse sounds; stale credits for replaced sounds and skins removed from the code |
| `paintings`: all 15 paintings | Credited as CC0 from Stunt Rally, but four showed Pepe the Frog, and others Pikachu, Grumpy Cat and the Doge meme. The credit couldn't be trusted for the rest | Redrawn by `utils/skingen/paintings.py` |
| `awards`: `awards_mushroom_lover.png` | Nintendo's Mario | Redrawn as a basket of mushrooms by `utils/skingen/paintings.py` |
| `mesecraft_bedrock`: texture | The README said "Copyright 2021 by StarNinjas, all rights reserved" | Redrawn by `utils/skingen/paintings.py` |
| `menu/icon.png` and the mese crystal item | Looked like the Ethereum logo in yellow | Both now use Minetest Game's mese crystal by VanessaE (CC BY-SA 3.0) |
| `awards`: `_Gimp/awards_mushroom_lover.xcf` | The GIMP source of the old Mario icon still shipped | Removed |
| `mesecraft_mobs`: mooshroom | Minecraft's mob in name, look and behaviour: a red cow with mushrooms that becomes a cow when sheared | Removed with its textures. One already in a world becomes a cow |
| `mobs_npc`: 14 villager, trader and Igor skins | Uploads from skin-sharing sites, named only by uploader (ruby32199, nuttmeg20, AmirDerAssassine, Frerin) with no license. Two used the "Derp" meme face | Redrawn by `utils/skingen/villagers.py` |
| `mesecraft_television`: screen animation | Six of the eight frames were shrunken photos or film stills, and one read "OBEY" (They Live) | Redrawn by `utils/skingen/items.py` |
| `mesecraft_soundscapes`: 21 `cave_scary`, 3 `cave_crumble`, `cave_dust_fall`, `drowning_gasp`, `scary_noise_10` | No author, source or license on record. The sound list also named a file that didn't exist | Replaced by 21 sounds synthesized by `utils/mobsounds/cave_sounds.py`; the unused `scary_noise_10` is removed |
| Credit fixes (fourth pass) | Sound files tagged "Alecia Shepherd" were credited to other people or not at all | `slimes` (12 sounds), `thirsty` (4 fill sounds), `mob_horse` (17 sounds) and `mesecraft_toolranks` (level-up sound) now credit SnowSong, CC BY-SA 4.0 |
| `menu/theme.ogg` and AI-made assets | The music wasn't credited; the AI credit was only in the README | Listed in `LICENSE-media.md` |

**Not problems:**
- Similarities in Minetest Game's rails, TNT, steel trapdoor and footsteps: that is Minetest Game's own art.
- dfcaverns `jungle_wood_02`, which was made in 2020, before Minecraft's cherry wood.
- Minetest Game's `default_break_glass.1.ogg` is the same recording as an old Minecraft glass sound. Minetest Game credits it to cmusounddesign on freesound.org (CC BY 3.0); both games used the same free recording.
- Buckets share Minecraft's bucket outline because they are edits of Minetest Game's bucket by ElementW (CC BY-SA 3.0).
- The two laurent recordings listed in `mesecraft_soundscapes` (now non-commercial on freesound) are in the "not used" notes; no files from them ship.
- dfcaverns credits two freesound sounds that were deleted from freesound since; dfcaverns recorded them as CC0, which can't be withdrawn.
- Mob textures for Mineclonia's mobs match Minecraft's layout because they are drawn for the same models; the textures themselves are Pixel Perfection's (CC BY-SA 4.0).

## Reviewed and kept by the owner

These were raised in the fourth pass. The project owner looked at them and decided to keep them. They are recorded here so the record is complete; they are not cleared.

- `awards` icons that resemble known characters: `awards_banker.png` (a top-hatted banker like the Monopoly mascot), `awards_professional_lumberjack.png` (a fighter in a white gi and red headband like Street Fighter's Ryu), `awards_build_a_cave.png` (a caveman in an orange spotted outfit like Fred Flintstone), `awards_junglebaby.png` (a boy and a grey bear like Disney's Mowgli and Baloo) and `awards_a_cat_in_a_pop_tart.png` (Nyan Cat; the note in the mod is permission from a fan artist, not from Nyan Cat's owner). The icons are by Sirrobzeroone (CC BY-SA 3.0 and CC0).

## Names from other works

Names only, with no copied art found. Renaming items would turn blocks already placed in existing worlds into unknown nodes, so these wait for the owner's decision: "Mese Companion Cube" (Portal), the facehugger mob (Alien), `scifi_nodes` "Doom" blocks, the "Iron Man" mob, the reindeer named "Rudolph", `cloudlands` "Hallelujah Mountains Portal" (Avatar), and the award titles "Castorama" and "Saint-Maclou" (French store chains).

## Still open

- `mesecraft_mobs`: 20 models by 22i (listed in `credits.txt`), including the salmon, recreate Minecraft's mob shapes. They are licensed GPLv3, but ContentDB staff have said that models copied by hand from Minecraft's would be infringement. Only the salmon's texture was replaced; its model is unchanged since June 2023.
- Credits that couldn't be confirmed from the files or their history: `emoji` (the README says GPLv3, the license file is LGPL 2.1, and the artist isn't named); `bees` ("CC BY-SA" with no version, and no credit for its sounds or model); `awards_got_generic.ogg`; `candles` (three textures marked "???" by its author); `helicopter` (blades "probably by Pavel_S"); `drinks` (two squish sounds are numbered differently from the credits); `thirsty` (the drink sounds name a freesound user but no license); `mtg_plus` `paper_dug` (tagged Ryan Brown); `parties` (music by Heshl, license not stated in the mod).
- `mob_horse`: the horse sounds' tags say they were made for a Minecraft mod add-on of SnowSong. They are credited as SnowSong (CC BY-SA 4.0) on that basis.
- `menu/theme.ogg`: the license comes from the file's tags. The composer's own release page hasn't been checked.

Models in the other mods ship with those mods and are covered by their licenses. Mineclonia's and 22i's models recreate Minecraft's mob shapes; they are licensed GPLv3 and Mineclonia ships them on ContentDB, but that doesn't settle whether the shapes may be copied (see above).
