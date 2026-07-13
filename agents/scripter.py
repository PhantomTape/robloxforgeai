from pathlib import Path
from core.file_writer import write_text, safe_name
from core.ai_provider import AIProvider
from core.context import read_project_context

LEADERSTATS = r"""
-- Place in ServerScriptService
local Players = game:GetService("Players")
Players.PlayerAdded:Connect(function(player)
    local leaderstats = Instance.new("Folder")
    leaderstats.Name = "leaderstats"
    leaderstats.Parent = player
    local Coins = Instance.new("IntValue")
    Coins.Name = "Coins"
    Coins.Value = 0
    Coins.Parent = leaderstats
    local DNA = Instance.new("IntValue")
    DNA.Name = "DNA"
    DNA.Value = 0
    DNA.Parent = leaderstats
    local Level = Instance.new("IntValue")
    Level.Name = "Level"
    Level.Value = 1
    Level.Parent = leaderstats
end)
"""
DATASTORE = r"""
-- Place in ServerScriptService/Data
local Players = game:GetService("Players")
local DataStoreService = game:GetService("DataStoreService")
local store = DataStoreService:GetDataStore("PlayerData_v2")
local function saveData(player)
    local stats = player:FindFirstChild("leaderstats")
    if not stats then return end
    local data = {Coins = stats.Coins.Value, DNA = stats.DNA.Value, Level = stats.Level.Value}
    for attempt = 1, 3 do
        local ok = pcall(function() store:SetAsync("Player_" .. player.UserId, data) end)
        if ok then return true end
        task.wait(1 + attempt)
    end
end
local function loadData(player)
    local ok, data = pcall(function() return store:GetAsync("Player_" .. player.UserId) end)
    if type(data) ~= "table" then data = {Coins = 0, DNA = 0, Level = 1} end
    local stats = player:WaitForChild("leaderstats", 10)
    if stats then
        stats.Coins.Value = data.Coins or 0
        stats.DNA.Value = data.DNA or 0
        stats.Level.Value = data.Level or 1
    end
end
Players.PlayerAdded:Connect(loadData)
Players.PlayerRemoving:Connect(saveData)
game:BindToClose(function() for _, p in ipairs(Players:GetPlayers()) do saveData(p) end end)
"""
PET_HATCHING = r"""
-- Place in ServerScriptService/Systems
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local HatchPet = ReplicatedStorage:FindFirstChild("HatchPet") or Instance.new("RemoteFunction")
HatchPet.Name = "HatchPet"
HatchPet.Parent = ReplicatedStorage
local PETS = {{Name="Tiny Compy",Rarity="Common",Chance=5000},{Name="Jungle Raptor",Rarity="Rare",Chance=3000},{Name="Amber Trike",Rarity="Epic",Chance=1500},{Name="Crystal Rex",Rarity="Legendary",Chance=450},{Name="Galaxy Spino",Rarity="Mythic",Chance=50}}
local EGG_COST = 100
local lastHatch = {}
local function rollPet()
    local total = 0
    for _, pet in ipairs(PETS) do total += pet.Chance end
    local roll,current = math.random(1,total),0
    for _, pet in ipairs(PETS) do current += pet.Chance; if roll <= current then return table.clone(pet) end end
    return table.clone(PETS[1])
end
HatchPet.OnServerInvoke = function(player)
    local now = os.clock()
    if lastHatch[player.UserId] and now - lastHatch[player.UserId] < 1.5 then return false,"Slow down" end
    lastHatch[player.UserId] = now
    local stats = player:FindFirstChild("leaderstats")
    local coins = stats and stats:FindFirstChild("Coins")
    if not coins or coins.Value < EGG_COST then return false,"Not enough coins" end
    coins.Value -= EGG_COST
    return true, rollPet()
end
"""
QUEST_SYSTEM = r"""
-- Place in ServerScriptService/Systems
local Players = game:GetService("Players")
local QUESTS = {CollectDNA={Target=100, RewardCoins=250, RewardDNA=25}, DefeatRaptors={Target=10, RewardCoins=500, RewardDNA=60}}
Players.PlayerAdded:Connect(function(player)
    local folder = Instance.new("Folder")
    folder.Name = "QuestProgress"
    folder.Parent = player
    for id in pairs(QUESTS) do local v=Instance.new("IntValue"); v.Name=id; v.Parent=folder end
end)
_G.AddQuestProgress = function(player, questId, amount)
    local quest=QUESTS[questId]; if not quest then return false,"Unknown quest" end
    local folder=player:FindFirstChild("QuestProgress"); local stats=player:FindFirstChild("leaderstats")
    if not folder or not stats then return false,"Missing data" end
    local progress=folder:FindFirstChild(questId); if not progress then return false,"Missing progress" end
    progress.Value = math.clamp(progress.Value + amount, 0, quest.Target)
    if progress.Value >= quest.Target then
        stats.Coins.Value += quest.RewardCoins
        if stats:FindFirstChild("DNA") then stats.DNA.Value += quest.RewardDNA end
        progress.Value = 0
        return true,"Quest complete"
    end
    return true,"Progress added"
end
"""
class ScripterAgent:
    name='Scripter Agent'
    def run(self, project: Path, request: str) -> Path:
        key=request.lower()
        if 'pet' in key or 'hatch' in key: return write_text(project/'scripts'/'pet_hatching.server.lua', PET_HATCHING)
        if 'data' in key or 'save' in key: return write_text(project/'scripts'/'datastore.server.lua', DATASTORE)
        if 'quest' in key: return write_text(project/'scripts'/'quest_system.server.lua', QUEST_SYSTEM)
        if 'leader' in key or 'currency' in key or 'coin' in key: return write_text(project/'scripts'/'leaderstats.server.lua', LEADERSTATS)
        prompt=f"""Write a complete Roblox Luau script for this request: {request}

Project context:
{read_project_context(project)}

Rules: output code only, include placement comment, server-side validate currency/rewards/remotes, avoid client trust."""
        code=AIProvider().complete('lua', prompt, system='You are a senior Roblox Luau engineer. Output code only.').replace('```lua','').replace('```','').strip()
        return write_text(project/'scripts'/(safe_name(request[:70]).lower()+'.server.lua'), code)
    def starter_pack(self, project: Path) -> list[Path]:
        return [write_text(project/'scripts'/'leaderstats.server.lua', LEADERSTATS), write_text(project/'scripts'/'datastore.server.lua', DATASTORE), write_text(project/'scripts'/'pet_hatching.server.lua', PET_HATCHING), write_text(project/'scripts'/'quest_system.server.lua', QUEST_SYSTEM)]
