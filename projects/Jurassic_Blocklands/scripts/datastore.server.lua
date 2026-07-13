-- Place in ServerScriptService
local Players = game:GetService("Players")
local DataStoreService = game:GetService("DataStoreService")
local store = DataStoreService:GetDataStore("PlayerData_v1")

local function loadData(player)
    local ok, data = pcall(function()
        return store:GetAsync(player.UserId)
    end)
    if ok and data then
        return data
    end
    return {Coins = 0, Level = 1}
end

local function saveData(player)
    local stats = player:FindFirstChild("leaderstats")
    if not stats then return end
    local data = {
        Coins = stats.Coins.Value,
        Level = stats.Level.Value,
    }
    pcall(function()
        store:SetAsync(player.UserId, data)
    end)
end

Players.PlayerAdded:Connect(function(player)
    local data = loadData(player)
    task.wait(1)
    local stats = player:FindFirstChild("leaderstats")
    if stats then
        stats.Coins.Value = data.Coins or 0
        stats.Level.Value = data.Level or 1
    end
end)

Players.PlayerRemoving:Connect(saveData)

game:BindToClose(function()
    for _, player in ipairs(Players:GetPlayers()) do
        saveData(player)
    end
end)
