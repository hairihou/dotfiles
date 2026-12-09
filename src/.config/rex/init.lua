rex.mode("pane", { exclusive = true })
rex.bind("alt+r", "client.mode.enter", { name = "pane" })

for _, direction in ipairs({ "left", "down", "up", "right" }) do
  rex.bind("pane/" .. direction, "pane.resize", { direction = direction })
  rex.bind("pane/shift+" .. direction, "pane.resize", { direction = direction, amount = 15 })
end
rex.bind("pane/=", "pane.balance")
