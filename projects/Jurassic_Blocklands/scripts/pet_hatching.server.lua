-- Server-side pet hatching skeleton. Place in ServerScriptService.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Players = game:GetService("Players")

local HatchPet = ReplicatedStorage:FindFirstChild("HatchPet") or Instance.new("RemoteFunction")
HatchPet.Name = "HatchPet"
HatchPet.Parent = ReplicatedStorage

local PETS = {
    {Name = "Tiny Dino", Chance = 60},
    {Name = "Raptor", Chance = 30},
    {Name = "Crystal Rex", Chance = 9},
    {Name = "Galaxy Dragon", Chance = 1},
}

local function rollPet()
    local roll = math.random(1, 100)
    local total = 0
    for _, pet in ipairs(PETS) do
        total += pet.Chance
        if roll <= total then
            return pet.Name
        end
    end
    return PETS[1].Name
end

HatchPet.OnServerInvoke = function(player)
    local stats = player:FindFirstChild("leaderstats")
    if not stats or not stats:FindFirstChild("Coins") then
        return false, "Missing stats"
    end
    if stats.Coins.Value < 100 then
        return false, "Not enough coins"
    end

    stats.Coins.Value -= 100
    local pet = rollPet()
    -- TODO: Save pet into player inventory DataStore.
    return true, pet
end
