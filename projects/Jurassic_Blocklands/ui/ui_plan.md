# UI Design Plan

## Style
Galaxy purple, clean Roblox-friendly buttons, readable text, mobile-first scaling.

## Screens
- Main HUD: currency, level, quest tracker
- Shop UI: buy buttons, price labels, owned state
- Pet UI: inventory, equip, delete, lock
- Quest UI: task list, rewards, claim button
- Teleport UI: zones, locked/unlocked state
- Update popup: new features and event timers

## UX Rules
- Big buttons for mobile
- Never hide important info behind tiny icons
- Add confirmation for deleting pets/items
- Use short messages: Roblox players have hummingbird attention spans

## Implementation Notes
Place LocalScripts in StarterGui. RemoteEvents should live in ReplicatedStorage.
