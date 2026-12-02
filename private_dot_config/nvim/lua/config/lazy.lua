local lazypath = vim.fn.stdpath("data") .. "/lazy/lazy.nvim"

if not vim.loop.fs_stat(lazypath) then
  vim.fn.system({
    "git",
    "clone",
    "--filter=blob:none",
    "https://github.com/folke/lazy.nvim.git",
    "--branch=stable",
    lazypath,
  })
  assert(vim.v.shell_error == 0, "Failed to clone lazy.nvim")
  local lockpath = vim.fn.stdpath("config") .. "/lazy-lock.json"
  local lock = vim.json.decode(table.concat(vim.fn.readfile(lockpath), "\n"))
  vim.fn.system({ "git", "-C", lazypath, "checkout", lock["lazy.nvim"].commit })
  assert(vim.v.shell_error == 0, "Failed to restore lazy.nvim from lockfile")
end

vim.opt.rtp:prepend(lazypath)

require('lazy').setup({
  defaults = { lazy = true },
  install = { missing = not vim.g.dotfiles_bootstrap },
  spec = {
    { import = "plugins" },
  }
})
