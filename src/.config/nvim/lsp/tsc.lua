local function supports_lsp(bin)
  if vim.fn.executable(bin) ~= 1 then
    return false
  end
  local result = vim.system({ bin, "--version" }, { text = true }):wait()
  local version = vim.version.parse(result.stdout or "")
  return result.code == 0 and version ~= nil and version.major >= 7
end

return {
  cmd = function(dispatchers, config)
    local project_tsc = vim.fs.joinpath(config.root_dir, "node_modules/.bin/tsc")
    local tsc = supports_lsp(project_tsc) and project_tsc or "tsc"
    return vim.lsp.rpc.start({ tsc, "--lsp", "--stdio" }, dispatchers, { cwd = config.root_dir })
  end,
  filetypes = { "javascript", "javascriptreact", "typescript", "typescriptreact" },
  root_markers = {
    { "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "bun.lock", "bun.lockb" },
    { "tsconfig.json", "package.json" },
  },
  workspace_required = true,
}
