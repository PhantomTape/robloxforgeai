-- Place in ServerScriptService
local Players = game:GetService("Players")

local QUEST = {
    Id = "starter_collect_100",
    Target = 100,
    RewardCoins = 250,
}

Players.PlayerAdded:Connect(function(player)
    local questProgress = Instance.new("IntValue")
    questProgress.Name = "QuestProgress_" .. QUEST.Id
    questProgress.Value = 0
    questProgress.Parent = player
end)

local function addQuestProgress(player, amount)
    local progress = player:FindFirstChild("QuestProgress_" .. QUEST.Id)
    local stats = player:FindFirstChild("leaderstats")
    if not progress or not stats then return end

    progress.Value = math.clamp(progress.Value + amount, 0, QUEST.Target)
    if progress.Value >= QUEST.Target then
        stats.Coins.Value += QUEST.RewardCoins
        progress.Value = 0
    end
end

_G.AddQuestProgress = addQuestProgress
