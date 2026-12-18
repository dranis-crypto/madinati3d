# Madinati 3D (temporary name)

Open-world RP game for Android, Godot 4.8 (Mobile renderer).

- `game/` – the Godot project (main.gd holds the game code)
- `tools/` – Blender / Python pipelines that build the assets
  - `rocketbox/` characters (Microsoft Rocketbox, MIT) + clips
  - `pose/` motion taken from reference videos (MediaPipe) and CMU / Quaternius UAL clips
  - `plateau/` Tokyo map tiles from PLATEAU (MLIT Japan, CC BY 4.0) + minimap
  - `cars/` Dacia Logan 2009 (Dave Love, Sketchfab, CC BY 4.0): wheels + door split
  - `godot_build/` zipalign + APK v2 signing

Signing keys are NOT in this repository.
