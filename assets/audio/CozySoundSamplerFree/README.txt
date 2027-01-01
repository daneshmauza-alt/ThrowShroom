Cozy Sound Sampler (Free) - by Badgertainment
50 sound effects + 5 looping music tracks, picked from 14 Badgertainment cozy sound packs.

Files
  SFX/WAV/<Group>/<name>.wav   44.1 kHz, 24-bit one-shots
  SFX/OGG/<Group>/<name>.ogg   Ogg Vorbis, same audio (ambience loops are OGG only)
  Music/OGG/<name>.ogg         Ogg Vorbis music loops (WAV masters are in the full music packs)
  sounds.csv / tracks.csv      description, length and source pack of every file

Sound effects (5 from each pack)
  Cozy UI SFX
    UI/ui_click_soft                   soft button click
    UI/ui_menu_open                    menu opening swish
    UI/ui_toggle_on                    toggle switched on
    UI/ui_coin                         single coin pickup
    UI/ui_confirm                      confirm / OK

  Cozy Farming SFX
    Farming/farm_hoe_dig               hoe digging soil
    Farming/farm_watering_can          watering can pouring
    Farming/farm_crop_pop              crop pops out of the ground
    Farming/farm_barn_door_open        barn door sliding open
    Farming/farm_chicken_cluck         hen clucking

  Cozy Kitchen & Cooking SFX
    Kitchen/chopped_vegetable          single chop on a wooden board
    Kitchen/cooking_sizzle_start       food hits a hot pan
    Kitchen/pour_water_glass           pouring water
    Kitchen/plate_set_down             plate set down
    Kitchen/oven_open                  oven door opening

  Cozy Dialogue Blips
    Dialogue/dlg_kalimba_happy         soft kalimba voice, happy, bouncy
    Dialogue/dlg_marimba_happy         warm wooden marimba voice, happy, bouncy
    Dialogue/dlg_ocarina_happy         breathy ocarina voice, happy, bouncy
    Dialogue/dlg_feltpiano_happy       muted felt piano voice, happy, bouncy
    Dialogue/dlg_bubble_happy          round bubbly voice (procedural), happy, bouncy

  Cozy Footsteps & Foley
    Footsteps/step_grass_walk          walking step on grass
    Footsteps/step_wood_walk           walking step on wood
    Footsteps/step_stone_walk          walking step on stone
    Footsteps/step_snow_walk           walking step on snow
    Footsteps/cloth_rustle             cloth rustle

  Cozy Critters & Pets SFX
    Critters/pet_cat_meow              soft cat meow
    Critters/pet_dog_bark_small        small friendly bark
    Critters/bird_songbird             songbird call
    Critters/farm_chicken              chicken clucking
    Critters/fantasy_creature_happy    cute creature happy coo

  Cozy Magic & Sparkle SFX
    Magic/spell_cast_soft              soft spell cast
    Magic/potion_bubble                potion bubbling
    Magic/sparkle_collect              collecting a sparkle
    Magic/heal_soft                    gentle heal
    Magic/level_up                     level up

  Cozy Fishing & Water SFX
    Fishing/tool_rod_cast              rod cast
    Fishing/bobber_plop                bobber lands
    Fishing/fish_catch_jingle          catch jingle
    Fishing/splash_small               small splash
    Fishing/boat_row                   rowing

  Cozy Winter & Holiday SFX
    Winter/snow_step                   footstep in snow
    Winter/bell_sleigh_shake           sleigh bells shake
    Winter/gift_unwrap                 unwrapping a gift
    Winter/fire_log_add                adding a log
    Winter/jingle_holiday_happy        holiday jingle (happy)

  Cozy Ambience Loops
    Ambience/amb_rain_window           rain on a window  (loop, OGG)
    Ambience/amb_cafe                  cafe  (loop, OGG)
    Ambience/amb_beach                 beach  (loop, OGG)
    Ambience/amb_forest_night          forest night  (loop, OGG)
    Ambience/amb_spring_day            spring day  (loop, OGG)

Music
  morning_first_pour       "First Pour", Rhodes, soft drums, upright bass, 82 BPM  (Cozy Café Lo-fi)
  village_morning_square   "Morning Square", acoustic guitar, flute, light percussion, 96 BPM  (Cozy Town & Adventure Music)
  spring_blossom_walk      "Blossom Walk", nylon guitar, flute, brushed drums, 92 BPM  (Cozy Music: Four Seasons)
  winter_first_snowfall    "First Snowfall", celesta, piano, strings, 72 BPM  (Cozy Music: Four Seasons)
  title_hearth_and_home    "Hearth and Home", piano, strings, flute, 85 BPM  (Cozy Menu & Jingles)

Music loop points
  Each track starts with a 2-bar intro and then loops from a loop point on a bar line.
  tracks.csv gives it in seconds (loop_start_s) and samples at 44.1 kHz (loop_start_sample).
  Play from the start; at the end jump back to the loop point (not to 0:00):
    Godot 4: stream.loop = true; stream.loop_offset = loop_start_s
    Unity:   split at the loop point and schedule the loop clip with PlayScheduled
    FMOD / Wwise: set a loop region from loop_start_sample to the end

Loudness
  One-shots peak normalized to -1 dBFS, ambience loops about -20 LUFS, music about -18 LUFS.

Want more? Every sound here comes from a full pack (100-300 sounds each, or 15+ tracks,
WAV + OGG, Godot and Unity demo projects): https://badgerteinment.itch.io
