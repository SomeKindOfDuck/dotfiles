-- Invoked after chezmoi apply. Never update the committed plugin versions.
local function setup()
  assert(vim.v.errmsg == "", "Neovim startup error: " .. vim.v.errmsg)
  local lockpath = vim.fn.stdpath("config") .. "/lazy-lock.json"
  local expected = vim.json.decode(table.concat(vim.fn.readfile(lockpath), "\n"))
  local lazy = require("lazy")
  local function check_tasks()
    for name, plugin in pairs(require("lazy.core.config").plugins) do
      for _, task in ipairs(plugin._.tasks or {}) do
        assert(not task:has_errors(), name .. ": " .. (task:output() or "task failed"))
      end
    end
  end
  -- The default install ignores the lockfile, which would build today's API first.
  lazy.install({ lockfile = true, wait = true, show = false })
  check_tasks()
  lazy.restore({ wait = true, show = false })
  check_tasks()
  lazy.build({ plugins = { "coc.nvim", "telescope-fzf-native.nvim" }, wait = true, show = false })
  check_tasks()
  lazy.load({ plugins = { "nvim-treesitter" } })
  local ts = require("nvim-treesitter")
  ts.install({ "python", "r", "lua", "vim" }):wait(300000)
  ts.update():wait(300000)
  local site = vim.fn.stdpath("data") .. "/site"
  for _, name in ipairs({ "python", "r", "lua", "vim" }) do
    if not vim.uv.fs_stat(site .. "/queries/" .. name .. "/highlights.scm") then
      ts.install({ name }, { force = true }):wait(300000)
    end
  end
  vim.opt.runtimepath:remove(site)
  vim.opt.runtimepath:prepend(site)
  for _, name in ipairs({ "python", "r", "lua", "vim" }) do
    assert(vim.treesitter.language.add(name, { path = site .. "/parser/" .. name .. ".so" }), "Missing parser: " .. name)
    assert(vim.treesitter.query.get(name, "highlights"), "Missing highlight query: " .. name)
  end
  local lock = vim.json.decode(table.concat(vim.fn.readfile(vim.fn.stdpath("config") .. "/lazy-lock.json"), "\n"))
  assert(vim.deep_equal(lock, expected), "Plugin installation changed the lockfile")
  for name, entry in pairs(expected) do
    local path = vim.fn.stdpath("data") .. "/lazy/" .. name
    local head = vim.fn.system({ "git", "-C", path, "rev-parse", "HEAD" }):gsub("%s+$", "")
    assert(vim.v.shell_error == 0 and head == entry.commit, "Plugin lock mismatch: " .. name)
  end
end
local ok, err = xpcall(setup, debug.traceback)
if not ok then
  io.stderr:write(err .. "\n")
  vim.cmd("cquit 1")
end
vim.cmd("qa!")
