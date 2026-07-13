-- Simple owner-only admin command template. Place in ServerScriptService.
local Players = game:GetService("Players")
local OWNER_USER_ID = 0 -- change this

Players.PlayerAdded:Connect(function(player)
    player.Chatted:Connect(function(msg)
        if player.UserId ~= OWNER_USER_ID then return end
        local args = string.split(msg, " ")
        if args[1] == "!coins" and args[2] then
            local amount = tonumber(args[2]) or 0
            local stats = player:FindFirstChild("leaderstats")
            if stats then stats.Coins.Value += amount end
        end
    end)
end)
