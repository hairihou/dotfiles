local function find_parent_split(node, block_id)
  local split = node and node.split
  if not split then
    return nil
  end
  for _, side in ipairs({ "before", "after" }) do
    if split[side].block_id == block_id then
      return split, side
    end
    local found, found_side = find_parent_split(split[side], block_id)
    if found then
      return found, found_side
    end
  end
end

local function collect_blocks(node, blocks)
  if node.block_id then
    table.insert(blocks, node.block_id)
  elseif node.split then
    collect_blocks(node.split.before, blocks)
    collect_blocks(node.split.after, blocks)
  end
  return blocks
end

rex.action({
  name = "pane_rotate",
  title = "Rotate Pane Split",
  run = function(ctx)
    local view = rex.session.view({})
    for _, window in ipairs(view.windows) do
      for _, layer in ipairs(window.layers) do
        local split, side = find_parent_split(layer.layout, ctx.block_id)
        if split then
          local sibling = split[side == "before" and "after" or "before"]
          if not sibling.block_id then
            return nil
          end
          return rex.session.move_block({
            block_id = ctx.block_id,
            anchor_block_id = sibling.block_id,
            direction = split.direction == "horizontal" and "vertical" or "horizontal",
            side = side,
            ratio = split.ratio,
          })
        end
      end
    end
  end,
})

rex.action({
  name = "pane_swap",
  title = "Swap Pane with Neighbor",
  args = { offset = "integer" },
  run = function(ctx, args)
    local view = rex.session.view({})
    for _, window in ipairs(view.windows) do
      for _, layer in ipairs(window.layers) do
        local blocks = layer.layout and collect_blocks(layer.layout, {}) or {}
        for index, block_id in ipairs(blocks) do
          if block_id == ctx.block_id then
            if #blocks < 2 then
              return nil
            end
            return rex.session.swap_blocks({
              block_id = block_id,
              other_block_id = blocks[(index - 1 + args.offset) % #blocks + 1],
            })
          end
        end
      end
    end
  end,
})

rex.action({
  name = "pane_send_prefix",
  title = "Send Prefix to Pane",
  run = function(ctx)
    rex.call("client.perform", { client_id = ctx.client_id, action = "client.mode.exit" })
    return rex.block.call("com.superlogical.terminal", "write", { block_id = ctx.block_id, data = "\2" })
  end,
})

rex.mode("pane", { exclusive = true })
rex.bind("ctrl+b", "client.mode.enter", { name = "pane" })
rex.bind("pane/ctrl+b", "pane_send_prefix")

rex.bind("pane/space", "pane_rotate")
rex.bind("pane/shift+[", "pane_swap", { offset = -1 })
rex.bind("pane/shift+]", "pane_swap", { offset = 1 })
rex.bind("pane/z", "pane.zoom")

for _, direction in ipairs({ "left", "down", "up", "right" }) do
  rex.bind("pane/" .. direction, "pane.resize", { direction = direction })
  rex.bind("pane/shift+" .. direction, "pane.resize", { direction = direction, amount = 15 })
end
rex.bind("pane/=", "pane.balance")
