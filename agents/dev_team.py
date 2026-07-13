from pathlib import Path
from datetime import datetime
from typing import List
from core.file_writer import write_text, append_log
from core.ai_provider import AIProvider
from core.context import read_project_context
from core.roblox_exporter import create_roblox_tree
from core.progress import progress

BOOTSTRAP = '''
-- Place in ServerScriptService/Bootstrap/GameBootstrap.server.lua
-- Loads generated RobloxForgeAI systems safely.
local ServerScriptService = game:GetService("ServerScriptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local remotes = ReplicatedStorage:FindFirstChild("Remotes") or Instance.new("Folder")
remotes.Name = "Remotes"
remotes.Parent = ReplicatedStorage

local systems = ServerScriptService:FindFirstChild("Systems")
if not systems then
    warn("RobloxForgeAI: ServerScriptService/Systems folder missing.")
    return
end

for _, child in ipairs(systems:GetChildren()) do
    if child:IsA("ModuleScript") then
        local ok, result = pcall(require, child)
        if ok and type(result) == "table" and type(result.Init) == "function" then
            task.spawn(function()
                local initOk, initErr = pcall(result.Init)
                if not initOk then warn("System init failed:", child.Name, initErr) end
            end)
        elseif not ok then
            warn("System require failed:", child.Name, result)
        end
    end
end
'''

GAME_CONFIG = '''
-- Place in ReplicatedStorage/SharedConfig/GameConfig.lua
local GameConfig = {}
GameConfig.Currencies = {"Coins", "DNA", "Gems"}
GameConfig.StartingStats = {Coins = 100, DNA = 0, Gems = 0, Level = 1, XP = 0}
GameConfig.PetRarities = {
    Common = {Weight = 6000}, Rare = {Weight = 2500}, Epic = {Weight = 1000},
    Legendary = {Weight = 450}, Mythic = {Weight = 50},
}
GameConfig.Eggs = {
    StarterEgg = {Cost = {Coins = 100}, Pets = {"Compy", "Raptor", "Trike"}},
    JungleEgg = {Cost = {Coins = 500, DNA = 25}, Pets = {"Raptor", "Stego", "Rex"}},
    VolcanoEgg = {Cost = {Coins = 2500, DNA = 150}, Pets = {"LavaRaptor", "MagmaRex", "PhoenixSpino"}},
}
GameConfig.Zones = {
    Spawn = {RequiredLevel = 1}, Jungle = {RequiredLevel = 5, UnlockCost = {Coins = 1000}},
    Volcano = {RequiredLevel = 15, UnlockCost = {Coins = 10000, DNA = 500}},
    Lab = {RequiredLevel = 25, UnlockCost = {Coins = 50000, DNA = 2500}},
}
return GameConfig
'''

DATA_SERVICE = '''
-- Place in ServerScriptService/Data/DataService.lua as a ModuleScript
local Players = game:GetService("Players")
local DataStoreService = game:GetService("DataStoreService")
local DataService = {}
DataService.Store = DataStoreService:GetDataStore("RobloxForgeAI_PlayerData_v1")
DataService.Cache = {}
local DEFAULT = {Coins = 100, DNA = 0, Gems = 0, Level = 1, XP = 0, Pets = {}, QuestProgress = {}, Zones = {Spawn = true}}
local function cloneDefault()
    local data = {}
    for k, v in pairs(DEFAULT) do data[k] = type(v) == "table" and table.clone(v) or v end
    return data
end
function DataService.Get(player) return DataService.Cache[player.UserId] end
function DataService.AddCurrency(player, currency, amount)
    local data = DataService.Get(player)
    if not data or type(amount) ~= "number" then return false end
    data[currency] = math.max(0, (data[currency] or 0) + amount)
    local stats = player:FindFirstChild("leaderstats")
    local value = stats and stats:FindFirstChild(currency)
    if value then value.Value = data[currency] end
    return true
end
function DataService.SpendCurrency(player, costs)
    local data = DataService.Get(player)
    if not data then return false, "No data" end
    for currency, cost in pairs(costs) do if (data[currency] or 0) < cost then return false, "Not enough " .. currency end end
    for currency, cost in pairs(costs) do DataService.AddCurrency(player, currency, -cost) end
    return true
end
local function makeLeaderstats(player, data)
    local leaderstats = Instance.new("Folder"); leaderstats.Name = "leaderstats"; leaderstats.Parent = player
    for _, name in ipairs({"Coins", "DNA", "Gems", "Level"}) do
        local value = Instance.new("IntValue"); value.Name = name; value.Value = data[name] or 0; value.Parent = leaderstats
    end
end
function DataService.Load(player)
    local key = "Player_" .. player.UserId
    local ok, data = pcall(function() return DataService.Store:GetAsync(key) end)
    if not ok or type(data) ~= "table" then data = cloneDefault() end
    DataService.Cache[player.UserId] = data
    makeLeaderstats(player, data)
end
function DataService.Save(player)
    local data = DataService.Cache[player.UserId]
    if not data then return end
    local key = "Player_" .. player.UserId
    for attempt = 1, 3 do
        local ok = pcall(function() DataService.Store:SetAsync(key, data) end)
        if ok then return true end
        task.wait(attempt)
    end
    warn("Failed to save data for", player.Name)
end
function DataService.Init()
    Players.PlayerAdded:Connect(DataService.Load)
    Players.PlayerRemoving:Connect(function(player) DataService.Save(player); DataService.Cache[player.UserId] = nil end)
    game:BindToClose(function() for _, player in ipairs(Players:GetPlayers()) do DataService.Save(player) end end)
end
return DataService
'''

QUEST_SERVICE = '''
-- Place in ServerScriptService/Systems/QuestService.lua as a ModuleScript
local Players = game:GetService("Players")
local ServerScriptService = game:GetService("ServerScriptService")
local DataService = require(ServerScriptService.Data.DataService)
local QuestService = {}
QuestService.Quests = {
    FirstDNA = {Title = "First Fossil", Target = 50, Reward = {Coins = 250, DNA = 25}},
    RaptorCleanup = {Title = "Raptor Cleanup", Target = 10, Reward = {Coins = 500, DNA = 60}},
    BossHunter = {Title = "Boss Hunter", Target = 1, Reward = {Coins = 2500, DNA = 300, Gems = 10}},
}
function QuestService.AddProgress(player, questId, amount)
    local quest = QuestService.Quests[questId]
    local data = DataService.Get(player)
    if not quest or not data then return false end
    data.QuestProgress[questId] = math.clamp((data.QuestProgress[questId] or 0) + amount, 0, quest.Target)
    if data.QuestProgress[questId] >= quest.Target then
        data.QuestProgress[questId] = 0
        for currency, reward in pairs(quest.Reward) do DataService.AddCurrency(player, currency, reward) end
        return true, "Complete"
    end
    return true, "Progress"
end
function QuestService.Init()
    Players.PlayerAdded:Connect(function(player) task.wait(2); print("QuestService ready for", player.Name) end)
end
return QuestService
'''

SHOP_SERVICE = '''
-- Place in ServerScriptService/Systems/ShopService.lua as a ModuleScript
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")
local DataService = require(ServerScriptService.Data.DataService)
local ShopService = {}
local remotes = ReplicatedStorage:FindFirstChild("Remotes") or Instance.new("Folder", ReplicatedStorage)
remotes.Name = "Remotes"
local BuyItem = remotes:FindFirstChild("BuyItem") or Instance.new("RemoteFunction")
BuyItem.Name = "BuyItem"; BuyItem.Parent = remotes
ShopService.Items = {
    DNACollector1 = {Cost = {Coins = 500}, Gives = {DNA = 5}, Type = "Upgrade"},
    JunglePass = {Cost = {Coins = 1000}, GivesZone = "Jungle", Type = "Zone"},
    VolcanoPass = {Cost = {Coins = 10000, DNA = 500}, GivesZone = "Volcano", Type = "Zone"},
}
local lastBuy = {}
function ShopService.Buy(player, itemId)
    if type(itemId) ~= "string" then return false, "Bad item" end
    local now = os.clock()
    if lastBuy[player.UserId] and now - lastBuy[player.UserId] < 0.5 then return false, "Slow down" end
    lastBuy[player.UserId] = now
    local item = ShopService.Items[itemId]
    local data = DataService.Get(player)
    if not item or not data then return false, "Unavailable" end
    local ok, reason = DataService.SpendCurrency(player, item.Cost)
    if not ok then return false, reason end
    if item.Gives then for currency, amount in pairs(item.Gives) do DataService.AddCurrency(player, currency, amount) end end
    if item.GivesZone then data.Zones[item.GivesZone] = true end
    return true, "Purchased"
end
function ShopService.Init() BuyItem.OnServerInvoke = ShopService.Buy end
return ShopService
'''

BOSS_SERVICE = '''
-- Place in ServerScriptService/Systems/BossService.lua as a ModuleScript
local ServerScriptService = game:GetService("ServerScriptService")
local DataService = require(ServerScriptService.Data.DataService)
local QuestService = require(ServerScriptService.Systems.QuestService)
local BossService = {}
BossService.Bosses = {
    JungleRex = {Health = 5000, Reward = {Coins = 3000, DNA = 400}},
    VolcanoSpino = {Health = 25000, Reward = {Coins = 15000, DNA = 2500, Gems = 20}},
}
function BossService.DefeatBoss(player, bossId)
    local boss = BossService.Bosses[bossId]
    if not boss then return false end
    for currency, amount in pairs(boss.Reward) do DataService.AddCurrency(player, currency, amount) end
    QuestService.AddProgress(player, "BossHunter", 1)
    return true
end
function BossService.Init() print("BossService ready. Hook DefeatBoss to NPC death logic.") end
return BossService
'''

CLIENT_CONTROLLER = '''
-- Place in StarterPlayer/StarterPlayerScripts/MainClient.client.lua
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Players = game:GetService("Players")
local player = Players.LocalPlayer
local remotes = ReplicatedStorage:WaitForChild("Remotes")
local function notify(text) print("[Game Notice]", text) end
local buyItem = remotes:WaitForChild("BuyItem", 10)
if buyItem then
    _G.BuyGameItem = function(itemId)
        local ok, result = buyItem:InvokeServer(itemId)
        notify(tostring(result))
        return ok, result
    end
end
notify("Jurassic systems loaded for " .. player.Name)
'''

UI_LOCAL = '''
-- Place in StarterGui/MainGui/MainUI.client.lua
local Players = game:GetService("Players")
local player = Players.LocalPlayer
local screen = Instance.new("ScreenGui")
screen.Name = "MainGameUI"; screen.ResetOnSpawn = false; screen.Parent = player:WaitForChild("PlayerGui")
local label = Instance.new("TextLabel")
label.Name = "StatusLabel"; label.Size = UDim2.fromOffset(420, 48); label.Position = UDim2.new(0.5, -210, 0, 20)
label.BackgroundTransparency = 0.25; label.TextScaled = true; label.Text = "RobloxForgeAI - Full Dev Team Build"; label.Parent = screen
'''

TEAM_MANIFEST = '''# Full AI Roblox Dev Team

This project now includes a Roblox-focused AI development pipeline.

## Team roles
- Executive Producer
- Game Designer
- Systems Architect
- World Builder
- Gameplay Engineer
- Backend/Data Engineer
- UI/UX Engineer
- Economy Designer
- QA Tester
- Security Reviewer
- Performance Optimizer
- LiveOps Producer
- Publisher

## Best commands
```bat
python main.py team-build "Jurassic Blocklands" "polished dinosaur survival tycoon with quests bosses pets shops zones" --mode fast
python main.py team-build "Jurassic Blocklands" "polished dinosaur survival tycoon with quests bosses pets shops zones" --mode full --skip-review
python main.py polish "Jurassic Blocklands" --focus "make the first 10 minutes playable"
python main.py qa "Jurassic Blocklands"
```
'''

class FullDevTeamAgent:
    def __init__(self):
        self.ai = AIProvider()

    def _ai_doc(self, project: Path, role: str, title: str, idea: str, target: str, mode: str) -> Path:
        context = read_project_context(project, max_chars=6500 if mode == "fast" else 12000)
        prompt = f"""You are the {title} on a Roblox game dev team.
Game idea: {idea}

Project context:
{context}

Create a practical implementation-ready document. Include exact Roblox Studio placement notes, scripts/modules needed, risks, and a checklist."""
        content = self.ai.complete(role, prompt, system=f"You are a senior Roblox {title}. Be practical and specific.")
        return write_text(project / target, "# " + title + "\n\n" + content)

    def write_core_scaffold(self, project: Path) -> List[Path]:
        files = []
        files.extend(create_roblox_tree(project))
        files.append(write_text(project / "RobloxStudio/ServerScriptService/Bootstrap/GameBootstrap.server.lua", BOOTSTRAP))
        files.append(write_text(project / "RobloxStudio/ReplicatedStorage/SharedConfig/GameConfig.lua", GAME_CONFIG))
        files.append(write_text(project / "RobloxStudio/ServerScriptService/Data/DataService.lua", DATA_SERVICE))
        files.append(write_text(project / "RobloxStudio/ServerScriptService/Systems/QuestService.lua", QUEST_SERVICE))
        files.append(write_text(project / "RobloxStudio/ServerScriptService/Systems/ShopService.lua", SHOP_SERVICE))
        files.append(write_text(project / "RobloxStudio/ServerScriptService/Systems/BossService.lua", BOSS_SERVICE))
        files.append(write_text(project / "RobloxStudio/StarterPlayer/StarterPlayerScripts/MainClient.client.lua", CLIENT_CONTROLLER))
        files.append(write_text(project / "RobloxStudio/StarterGui/MainGui/MainUI.client.lua", UI_LOCAL))
        files.append(write_text(project / "docs/full_ai_dev_team.md", TEAM_MANIFEST))
        files.append(write_text(project / "docs/roblox_studio_placement_plan.md", self.placement_plan()))
        return files

    def team_build(self, project: Path, idea: str, mode: str = "fast", skip_review: bool = False) -> List[Path]:
        mode = (mode or "fast").lower()
        outputs = []
        progress("Full Dev Team: creating Roblox Studio production tree")
        outputs.extend(self.write_core_scaffold(project))
        if mode == "full":
            progress("Producer Agent: AI writing milestone plan")
            outputs.append(self._ai_doc(project, "producer", "Executive Producer Milestone Plan", idea, "docs/producer_milestone_plan.md", mode))
            progress("Systems Architect Agent: AI writing architecture")
            outputs.append(self._ai_doc(project, "architect", "Systems Architecture", idea, "docs/systems_architecture.md", mode))
            progress("World Builder Agent: AI writing map plan")
            outputs.append(self._ai_doc(project, "world", "World Builder Plan", idea, "terrain/world_builder_plan.md", mode))
            progress("UI/UX Agent: AI writing interface plan")
            outputs.append(self._ai_doc(project, "ui", "UI UX Production Plan", idea, "ui/ui_ux_production_plan.md", mode))
            progress("Economy Agent: AI writing monetization plan")
            outputs.append(self._ai_doc(project, "monetization", "Monetization and Economy Plan", idea, "reports/monetization_economy_plan.md", mode))
        else:
            progress("Producer/Designer/Architect Agents: writing fast docs")
            outputs.append(write_text(project / "docs/producer_milestone_plan.md", self.fast_milestones(idea)))
            outputs.append(write_text(project / "docs/systems_architecture.md", self.fast_architecture()))
            outputs.append(write_text(project / "ui/ui_ux_production_plan.md", self.fast_ui_plan()))
            outputs.append(write_text(project / "reports/monetization_economy_plan.md", self.fast_economy()))
        progress("QA/Security/Performance/Publisher Agents: writing release checks")
        outputs.append(write_text(project / "reports/qa_test_plan.md", self.qa_plan()))
        outputs.append(write_text(project / "reports/security_review.md", self.security_plan()))
        outputs.append(write_text(project / "reports/performance_budget.md", self.performance_plan()))
        outputs.append(write_text(project / "docs/launch_checklist.md", self.launch_plan()))
        if not skip_review and mode == "full":
            progress("QA Agent: AI reviewing whole project. This may take a while")
            outputs.append(self._ai_doc(project, "qa", "Full QA Review", idea, "reports/full_ai_qa_review.md", mode))
        append_log(project / "logs" / "factory.log", f"Full dev team build mode={mode}: {idea}")
        return outputs

    def polish(self, project: Path, focus: str = "make the first 10 minutes playable") -> List[Path]:
        outputs = []
        outputs.append(write_text(project / "reports/polish_pass.md", self.polish_plan(focus)))
        progress("Gameplay Engineer: adding one polish ModuleScript via Ollama")
        context = read_project_context(project, max_chars=7000)
        prompt = f"""Write ONE complete Roblox Luau ModuleScript that improves this project.
Focus: {focus}
Project context:
{context}
Output code only. Include placement comment. Use server validation. Keep it under 250 lines."""
        code = self.ai.complete("gameplay", prompt, system="Senior Roblox gameplay engineer. Output code only.").replace("```lua", "").replace("```", "").strip()
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        outputs.append(write_text(project / "RobloxStudio/ServerScriptService/Systems" / ("Polish_" + stamp + ".lua"), code))
        append_log(project / "logs" / "factory.log", f"Polish pass: {focus}")
        return outputs

    def qa_only(self, project: Path) -> List[Path]:
        return [write_text(project / "reports/qa_test_plan.md", self.qa_plan()), write_text(project / "reports/security_review.md", self.security_plan()), write_text(project / "reports/performance_budget.md", self.performance_plan())]

    def fast_milestones(self, idea: str) -> str:
        return f"""# Executive Producer Milestone Plan

Game: {idea}

## Milestone 1: Playable Core
- Spawn zone, data, currencies, quest NPC, shop, one egg, one enemy loop.
- Goal: player earns Coins/DNA and spends them within 5 minutes.

## Milestone 2: Progression
- Jungle and Volcano zones, zone unlocks, boss rewards, rare egg.

## Milestone 3: Polish
- UI, sounds, VFX, tutorial arrows, quest completion popups, balancing pass.

## Milestone 4: Launch
- Thumbnails, icon, badges, gamepasses, private test, bug fixes, release notes.
"""

    def fast_architecture(self) -> str:
        return """# Systems Architecture

## Server authority
All currency, rewards, hatching, purchases, and quest progress must run on the server.

## Data flow
Player joins -> DataService loads -> leaderstats mirror data -> systems modify cache -> DataService saves.

## Core modules
- DataService
- QuestService
- ShopService
- BossService
- GameConfig

## Remote rules
- Rate limit purchases, hatches, reward claims, and boss rewards.
- Never trust client-sent reward amounts.
"""

    def fast_ui_plan(self) -> str:
        return """# UI/UX Production Plan

## Required screens
- Main HUD: Coins, DNA, Gems, Level, XP bar.
- Quest panel, Shop panel, Egg hatch reveal, Boss panel.

## First pass
Use simple TextButtons and Frames first. Polish later with gradients, icons, sounds, and tweens.
"""

    def fast_economy(self) -> str:
        return """# Economy and Monetization Plan

## Currencies
- Coins: common soft currency.
- DNA: progression currency.
- Gems: premium/rare reward currency.

## Early pricing
- Starter Egg: 100 Coins
- Jungle Unlock: 1,000 Coins
- Volcano Unlock: 10,000 Coins + 500 DNA

## Gamepasses
Extra pet slot, cosmetic trails, faster hatch animation, VIP daily chest.
"""

    def qa_plan(self) -> str:
        return """# QA Test Plan

## Smoke tests
- New player joins and gets leaderstats.
- Data loads without errors.
- Shop purchase fails if broke and succeeds if affordable.
- Quest progress increments and rewards once complete.

## Exploit tests
- Spam BuyItem RemoteFunction.
- Send invalid item IDs and nil values.
- Try to award yourself Gems from client.

## Release blockers
- DataStore error without retry.
- Remote trusting client reward values.
- Infinite loops without task.wait.
"""

    def security_plan(self) -> str:
        return """# Security Review

## Must-have protections
- Server validates purchases, rewards, zone unlocks, quest progress.
- Rate-limit RemoteFunctions by UserId.
- Never accept client-sent currency amounts.
- Wrap DataStore calls in pcall and retry.
"""

    def performance_plan(self) -> str:
        return """# Performance Budget

## Server
- Avoid while true loops without task.wait.
- Keep NPC AI simple for prototype.
- Store player data in tables, not thousands of Instances.

## World
- Use StreamingEnabled for big maps.
- Use CollectionService tags for interactables and zones.
"""

    def launch_plan(self) -> str:
        return """# Roblox Launch Checklist

- 15-minute new player test.
- 1-hour progression test.
- Data save/load rejoin test.
- Private server test with 3+ players.
- Mobile UI check.
- Exploit sanity check on all remotes.
- Game icon and 3 thumbnails.
"""

    def placement_plan(self) -> str:
        return """# Roblox Studio Placement Plan

1. Spawn zone with safe walls, tutorial arrows, quest NPC, egg machine, and shop pad.
2. Jungle zone with fossil nodes, raptor enemies, and unlock gate.
3. Volcano zone with hazards, boss arena, and rare egg pedestal.
4. Lab zone with mutation machine, DNA converter, and prestige portal.
5. Zone trigger parts in Workspace/Zones named Spawn, Jungle, Volcano, Lab.
"""

    def polish_plan(self, focus: str) -> str:
        return f"""# Polish Pass

Focus: {focus}

## Priority fixes
1. Make first 10 minutes obvious.
2. Add sounds, particles, popups, progress bars.
3. Remove dead buttons and placeholder loops.
4. Verify all rewards are server-owned.
"""
