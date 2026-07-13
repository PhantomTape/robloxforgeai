from pathlib import Path
from core.file_writer import write_text
FOLDERS=["RobloxStudio/ServerScriptService/Bootstrap","RobloxStudio/ServerScriptService/Systems","RobloxStudio/ServerScriptService/Data","RobloxStudio/ServerScriptService/Admin","RobloxStudio/ReplicatedStorage/Modules","RobloxStudio/ReplicatedStorage/Remotes","RobloxStudio/ReplicatedStorage/SharedConfig","RobloxStudio/StarterGui/MainGui","RobloxStudio/StarterPlayer/StarterPlayerScripts","RobloxStudio/Workspace/NPCs","RobloxStudio/Workspace/Zones","RobloxStudio/Workspace/Interactables","RobloxStudio/ServerStorage/Templates","RobloxStudio/Lighting","RobloxStudio/SoundService"]
def create_roblox_tree(project: Path) -> list:
    made=[]
    for folder in FOLDERS:
        p=project/folder; p.mkdir(parents=True, exist_ok=True); made.append(p)
    made.append(write_text(project/"RobloxStudio"/"IMPORT_GUIDE.md", """# Roblox Studio Import Guide

This folder mirrors Roblox Studio services. Copy generated Lua into matching places based on each script top comment.

- ServerScriptService/Bootstrap: loader script.
- ServerScriptService/Systems: quests, bosses, shops, zones.
- ServerScriptService/Data: DataStore/Profile-style code.
- ReplicatedStorage/Modules and SharedConfig: shared code.
- StarterGui/MainGui: UI LocalScripts.
- StarterPlayer/StarterPlayerScripts: client controllers.
"""))
    made.append(write_text(project/"RobloxStudio"/"default.project.json", """{
  "name": "RobloxForgeAI_Game",
  "tree": {
    "$className": "DataModel",
    "ServerScriptService": {"$path": "ServerScriptService"},
    "ReplicatedStorage": {"$path": "ReplicatedStorage"},
    "StarterGui": {"$path": "StarterGui"},
    "StarterPlayer": {"StarterPlayerScripts": {"$path": "StarterPlayer/StarterPlayerScripts"}},
    "Workspace": {"$path": "Workspace"}
  }
}
"""))
    return made
