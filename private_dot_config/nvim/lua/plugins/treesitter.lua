return {
  "nvim-treesitter/nvim-treesitter",
  branch = "main",
  -- Bootstrap installs the lockfile first, then explicitly loads this plugin.
  -- Normal editor startup still loads Tree-sitter eagerly.
  lazy = vim.g.dotfiles_bootstrap and true or false,
  build = function()
    require("nvim-treesitter").update():wait(300000)
  end,
  config = function()
    local ts = require("nvim-treesitter")
    local site = vim.fn.stdpath("data") .. "/site"
    ts.setup({ install_dir = site })
    local installing = {}
    local function attach(buf, lang)
      if not vim.api.nvim_buf_is_valid(buf) then return false end
      local ok = pcall(vim.treesitter.start, buf, lang)
      -- Keep the existing R indentation behavior.
      if ok and vim.bo[buf].filetype ~= "r" and vim.treesitter.query.get(lang, "indents") then
        vim.bo[buf].indentexpr = "v:lua.require'nvim-treesitter'.indentexpr()"
      end
      return ok
    end
    vim.api.nvim_create_autocmd("FileType", {
      group = vim.api.nvim_create_augroup("DotfilesTreesitter", { clear = true }),
      callback = function(event)
        local lang = vim.treesitter.language.get_lang(vim.bo[event.buf].filetype)
        if not lang or not require("nvim-treesitter.parsers")[lang] then return end
        if attach(event.buf, lang) or vim.g.dotfiles_bootstrap then return end
        -- Preserve automatic parser installation when opening a new language.
        if not installing[lang] then
          installing[lang] = {}
          ts.install({ lang }):await(function(err)
            vim.schedule(function()
              local buffers = installing[lang]
              installing[lang] = nil
              if not err then
                -- Refresh runtime lookup after creating a previously absent parser directory.
                vim.opt.runtimepath:remove(site)
                vim.opt.runtimepath:prepend(site)
                for _, buf in ipairs(buffers or {}) do attach(buf, lang) end
              end
            end)
          end)
        end
        table.insert(installing[lang], event.buf)
      end,
    })
  end,
}
