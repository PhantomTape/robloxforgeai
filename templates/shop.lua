-- Shop template. Place in ServerScriptService.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local BuyItem = ReplicatedStorage:FindFirstChild("BuyItem") or Instance.new("RemoteFunction")
BuyItem.Name = "BuyItem"
BuyItem.Parent = ReplicatedStorage

local ITEMS = {
    SpeedBoost = {Price = 250},
    DoubleJump = {Price = 500},
}

BuyItem.OnServerInvoke = function(player, itemName)
    local item = ITEMS[itemName]
    if not item then return false, "Invalid item" end
    local stats = player:FindFirstChild("leaderstats")
    if not stats or stats.Coins.Value < item.Price then return false, "Not enough coins" end
    stats.Coins.Value -= item.Price
    return true, "Purchased " .. itemName
end
