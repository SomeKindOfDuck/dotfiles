-- Run against an isolated home, or after bootstrap has restored the committed lock.
local function check()
  assert(vim.v.errmsg == "", vim.v.errmsg)
  if not vim.g.dotfiles_bootstrap then
    assert(package.loaded["nvim-treesitter"], "Tree-sitter did not load during normal startup")
  end
  local plugins = require("lazy.core.config").plugins
  require("lazy").load({ plugins = vim.tbl_keys(plugins) })
  assert(vim.g.colors_name == "tokyonight-moon", "theme changed")
  local normal = vim.api.nvim_get_hl(0, { name = "Normal" })
  assert(normal.bg == nil and normal.fg == 0xc8d3f5, "transparent Moon palette changed")
  local samples = {
    python = { "def example(x):", "    return x + 1" },
    r = { "example <- function(x) {", "  x + 1", "}" },
    lua = { "local function example(x)", "  return x + 1", "end" },
    vim = { "let example = 1" },
  }
  for lang, lines in pairs(samples) do
    local buf = vim.api.nvim_create_buf(true, false)
    vim.api.nvim_set_current_buf(buf)
    vim.api.nvim_buf_set_lines(buf, 0, -1, false, lines)
    vim.bo[buf].filetype = lang
    local parser = vim.treesitter.get_parser(buf, lang)
    assert(parser:parse()[1], "parse failed: " .. lang)
    assert(vim.treesitter.highlighter.active[buf], "highlight missing: " .. lang)
    assert(vim.treesitter.query.get(lang, "highlights"), "highlight query missing: " .. lang)
    local indent = vim.bo[buf].indentexpr
    if lang == "r" then
      assert(not indent:find("nvim%-treesitter"), "R indentation was unexpectedly enabled")
    elseif lang ~= "vim" then
      assert(indent:find("nvim%-treesitter"), "treesitter indentation missing: " .. lang)
    end
  end
  vim.cmd("doautocmd VimEnter")
  assert(vim.wait(20000, function() return vim.fn["coc#rpc#ready"]() == 1 end, 100), "CoC did not start")
  assert(vim.fn.maparg("gd", "n") ~= "", "definition key missing")
  assert(vim.fn.maparg("<C-n>", "i") ~= "", "completion key missing")
  assert(vim.v.errmsg == "", vim.v.errmsg)
  print("PASS: plugin startup, palette, parsers/highlighting/indentation, CoC and key mappings")
end
local ok, err = xpcall(check, debug.traceback)
if not ok then io.stderr:write(err .. "\n"); vim.cmd("cquit 1") end
vim.cmd("qa!")
